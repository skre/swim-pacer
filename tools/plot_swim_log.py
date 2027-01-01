#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Stefan Kremer
# SPDX-License-Identifier: GPL-3.0-or-later
from __future__ import annotations

import argparse
import re
from io import StringIO
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def load_log(csv_path: Path) -> tuple[pd.DataFrame, str | None]:
    tag = None
    lines: list[str] = []
    with csv_path.open("r", encoding="utf-8", errors="replace") as f:
        for line in f:
            s = line.strip()
            if not s or s.startswith("--- "):
                continue
            if s.startswith("#"):
                m = re.search(r"tag=([A-Za-z0-9_-]+)", s)
                if m:
                    tag = m.group(1)
                continue
            lines.append(line)

    df = pd.read_csv(StringIO("".join(lines)))
    df["t_s"] = df["t_ms"] / 1000.0
    return df, tag


def lowpass_1pole(x: np.ndarray, dt: float, fc_hz: float) -> np.ndarray:
    rc = 1.0 / (2.0 * np.pi * fc_hz)
    alpha = dt / (rc + dt)
    y = np.empty_like(x, dtype=float)
    y[0] = x[0]
    for i in range(1, len(x)):
        y[i] = y[i - 1] + alpha * (x[i] - y[i - 1])
    return y


def bandpass_fft(x: np.ndarray, dt: float, low_hz: float = 0.4, high_hz: float = 2.5) -> np.ndarray:
    n = len(x)
    if n < 8:
        return x.astype(float)
    centered = x.astype(float) - np.mean(x)
    freqs = np.fft.rfftfreq(n, d=dt)
    spec = np.fft.rfft(centered)
    mask = (freqs >= low_hz) & (freqs <= high_hz)
    spec_filt = np.where(mask, spec, 0.0)
    return np.fft.irfft(spec_filt, n=n)


GYRO = ["gx", "gy", "gz"]


def roll_axes(
    gyro_filt: np.ndarray, moving: np.ndarray, dt: float, memory_s: float = 15.0, settle_s: float = 8.0
) -> np.ndarray:
    """The axis the head turns about most, per sample (n x 3), however the device is worn.

    Principal axis of the last seconds of movement, using past samples only, so that the device can
    do the same live. Samples count by their rate, not its square: short strong turns weigh less.
    The axis found after settle_s of movement is also used for the time before it, or the kicks after
    the first push-off would count as strokes. That is the one thing the device cannot do live.
    """
    keep = 1.0 - dt / memory_s
    cov = np.zeros((3, 3))
    axis = None
    axes = np.empty_like(gyro_filt, dtype=float)
    settled = int(np.searchsorted(np.cumsum(moving) * dt, settle_s))
    for i, rate in enumerate(gyro_filt):
        size = float(np.linalg.norm(rate))
        if moving[i] and size > 0:
            if axis is None:
                axis = rate / size
            cov = keep * cov + np.outer(rate, rate) / max(size, 20.0)
            turned = cov @ axis  # one step of the power method; keeps the sign of the axis
            length = float(np.linalg.norm(turned))
            if length > 0:
                axis = turned / length
        axes[i] = (1.0, 0.0, 0.0) if axis is None else axis
    axes[:settled] = axes[min(settled, len(axes) - 1)]
    return axes


def stroke_signal(
    gyro: np.ndarray,
    norm_filt: np.ndarray,
    dt: float,
    mode: str,
    axis: str = "auto",
    fc_hz: float = 2.5,
    bp_low: float = 0.4,
    bp_high: float = 2.5,
    moving_dps: float = 15.0,
) -> tuple[np.ndarray, np.ndarray]:
    """Filtered and raw head-roll rate about the chosen axis."""
    filt = np.column_stack([
        bandpass_fft(g, dt, low_hz=bp_low, high_hz=bp_high) if mode == "openwater" else lowpass_1pole(g, dt, fc_hz)
        for g in gyro.T
    ])
    if axis != "auto":
        return filt[:, GYRO.index(axis)], gyro[:, GYRO.index(axis)]
    axes = roll_axes(filt, norm_filt >= moving_dps, dt)
    return (filt * axes).sum(axis=1), (gyro * axes).sum(axis=1)


def detect_turns(
    t_s: np.ndarray,
    gyro_norm: np.ndarray,
    thresh_dps: float = 15.0,
    min_pause_s: float = 2.0,
) -> list[tuple[float, float]]:
    quiet = gyro_norm < thresh_dps
    segments: list[tuple[float, float]] = []
    start = None
    for i, is_q in enumerate(quiet):
        if is_q and start is None:
            start = t_s[i]
        elif not is_q and start is not None:
            if (t_s[i - 1] - start) >= min_pause_s:
                segments.append((start, t_s[i - 1]))
            start = None
    if start is not None and (t_s[-1] - start) >= min_pause_s:
        segments.append((start, t_s[-1]))
    return segments


def in_any_segment(t: float, segs: list[tuple[float, float]], pad_s: float = 0.2) -> bool:
    return any((s - pad_s) <= t <= (e + pad_s) for s, e in segs)


def detect_strokes(
    t_s: np.ndarray,
    g_filt: np.ndarray,
    turns: list[tuple[float, float]],
    hysteresis_dps: float = 20.0,
    refractory_s: float = 0.45,
) -> list[float]:
    strokes: list[float] = []
    state = 0  # -1 = negative lobe, +1 = positive lobe
    last_t = -1e9

    for t, val in zip(t_s, g_filt):
        if in_any_segment(t, turns):
            state = 0
            continue

        if val > hysteresis_dps:
            if state == -1 and (t - last_t) >= refractory_s:
                strokes.append(t)
                last_t = t
            state = 1
        elif val < -hysteresis_dps:
            state = -1

    return strokes


def resolve_mode(cli_mode: str, tag: str | None) -> str:
    if cli_mode != "auto":
        return cli_mode
    if tag and tag.lower() in {"ow", "openwater", "open_water"}:
        return "openwater"
    return "pool"


def main() -> None:
    parser = argparse.ArgumentParser(description="Plot M5StickS3 swim IMU log, strokes, and turns.")
    parser.add_argument("csv_file", type=Path, help="Path to exported swim_XXX.csv")
    parser.add_argument("--axis", choices=["auto", *GYRO], default="auto", help="Gyro axis for stroke detection (auto: strongest turning)")
    parser.add_argument("--mode", choices=["auto", "pool", "openwater"], default="auto", help="Filter & turn mode")
    parser.add_argument("--fc", type=float, default=2.5, help="Pool low-pass cutoff in Hz (default: 2.5)")
    parser.add_argument("--bp-low", type=float, default=0.4, help="Open-water bandpass low Hz (default: 0.4)")
    parser.add_argument("--bp-high", type=float, default=2.5, help="Open-water bandpass high Hz (default: 2.5)")
    parser.add_argument("--hyst", type=float, default=20.0, help="Zero-crossing hysteresis in deg/s (default: 20.0)")
    parser.add_argument("--turn-dps", type=float, default=15.0, help="Gyro norm threshold for wall/pause")
    parser.add_argument("--turn-min-s", type=float, default=2.0, help="Minimum pause duration in seconds")
    parser.add_argument("--detect-turns-ow", action="store_true", help="Also detect quiet pauses in openwater mode")
    parser.add_argument("--save", type=Path, default=None, help="Optional output PNG path")
    args = parser.parse_args()

    df, tag = load_log(args.csv_file)
    mode = resolve_mode(args.mode, tag)

    t_s = df["t_s"].to_numpy(dtype=float)
    dt = float(np.median(np.diff(t_s))) if len(t_s) > 1 else 0.02

    gyro = df[GYRO].to_numpy(dtype=float)
    gyro_norm_filt = lowpass_1pole(np.linalg.norm(gyro, axis=1), dt, 1.5)
    g_filt, g_raw = stroke_signal(gyro, gyro_norm_filt, dt, mode, args.axis, args.fc, args.bp_low, args.bp_high)
    if mode == "openwater":
        filter_label = f"{args.axis} bandpass ({args.bp_low}-{args.bp_high} Hz)"
    else:
        filter_label = f"{args.axis} low-pass ({args.fc} Hz)"

    if mode == "pool" or args.detect_turns_ow:
        turns = detect_turns(t_s, gyro_norm_filt, thresh_dps=args.turn_dps, min_pause_s=args.turn_min_s)
    else:
        turns = []

    strokes = detect_strokes(t_s, g_filt, turns, hysteresis_dps=args.hyst)

    duration_s = (t_s[-1] - t_s[0]) if len(t_s) > 1 else 0.0
    spm_est = (len(strokes) / duration_s * 60.0) if duration_s > 0 else 0.0
    print(
        f"File: {args.csv_file.name} | mode={mode} (tag={tag or '-'}) | axis={args.axis} | "
        f"duration={duration_s:.1f}s | strokes={len(strokes)} | turns={len(turns)} | avg SPM~{spm_est:.1f}"
    )

    fig, (ax1, ax2) = plt.subplots(2, 1, sharex=True, figsize=(12, 6.5))
    title = f"Swim Log: {args.csv_file.name} [{mode}, {args.axis}]"
    fig.suptitle(title)

    ax1.plot(t_s, g_raw, color="lightgray", linewidth=0.8, label=f"{args.axis} raw (deg/s)")
    ax1.plot(t_s, g_filt, color="tab:blue", linewidth=1.6, label=filter_label)
    for idx, ts in enumerate(strokes):
        ax1.axvline(ts, color="tab:green", linestyle="--", alpha=0.65, label="Stroke" if idx == 0 else None)
    for idx, (s, e) in enumerate(turns):
        ax1.axvspan(s, e, color="tab:orange", alpha=0.22, label="Wall / Pause" if idx == 0 else None)
    ax1.set_ylabel(f"Gyro {args.axis} (deg/s)")
    ax1.grid(True, alpha=0.3)
    ax1.legend(loc="upper right")

    ax2.plot(t_s, gyro_norm_filt, color="tab:purple", linewidth=1.4, label="||gyro|| smoothed (deg/s)")
    if mode == "pool" or args.detect_turns_ow:
        ax2.axhline(args.turn_dps, color="tab:red", linestyle=":", label=f"Turn threshold ({args.turn_dps} deg/s)")
    for s, e in turns:
        ax2.axvspan(s, e, color="tab:orange", alpha=0.22)
    ax2.set_xlabel("Time (s)")
    ax2.set_ylabel("Gyro Norm (deg/s)")
    ax2.grid(True, alpha=0.3)
    ax2.legend(loc="upper right")

    plt.tight_layout()
    if args.save:
        args.save.parent.mkdir(parents=True, exist_ok=True)
        plt.savefig(args.save, dpi=150)
        print(f"Saved plot to {args.save}")
    else:
        plt.show()


if __name__ == "__main__":
    main()
