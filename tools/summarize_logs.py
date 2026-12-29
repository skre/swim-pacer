#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Stefan Kremer
# SPDX-License-Identifier: GPL-3.0-or-later
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from plot_swim_log import (  # noqa: E402
    bandpass_fft,
    detect_strokes,
    detect_turns,
    load_log,
    lowpass_1pole,
    resolve_mode,
)


def summarize_file(
    csv_path: Path,
    axis: str,
    cli_mode: str,
    fc_hz: float,
    bp_low: float,
    bp_high: float,
    hyst_dps: float,
    turn_dps: float,
    turn_min_s: float,
    detect_turns_ow: bool,
) -> dict[str, object]:
    df, tag = load_log(csv_path)
    mode = resolve_mode(cli_mode, tag)

    t_s = df["t_s"].to_numpy(dtype=float)
    dt = float(np.median(np.diff(t_s))) if len(t_s) > 1 else 0.02
    duration_s = float(t_s[-1] - t_s[0]) if len(t_s) > 1 else 0.0

    g_raw = df[axis].to_numpy(dtype=float)
    if mode == "openwater":
        g_filt = bandpass_fft(g_raw, dt, low_hz=bp_low, high_hz=bp_high)
    else:
        g_filt = lowpass_1pole(g_raw, dt, fc_hz)

    gyro_norm = np.sqrt(df["gx"] ** 2 + df["gy"] ** 2 + df["gz"] ** 2).to_numpy(dtype=float)
    gyro_norm_filt = lowpass_1pole(gyro_norm, dt, 1.5)

    if mode == "pool" or detect_turns_ow:
        turns = detect_turns(t_s, gyro_norm_filt, thresh_dps=turn_dps, min_pause_s=turn_min_s)
    else:
        turns = []

    strokes = detect_strokes(t_s, g_filt, turns, hysteresis_dps=hyst_dps)

    pause_s = sum(max(0.0, e - s) for s, e in turns)
    active_s = max(duration_s - pause_s, 0.0) if mode == "pool" else duration_s
    spm_total = (len(strokes) / duration_s * 60.0) if duration_s > 0 else 0.0
    spm_active = (len(strokes) / active_s * 60.0) if active_s > 0 else 0.0

    return {
        "file": csv_path.name,
        "tag": tag or "-",
        "mode": mode,
        "duration_s": duration_s,
        "strokes": len(strokes),
        "turns": len(turns),
        "spm_active": spm_active,
        "spm_total": spm_total,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Summarize all M5StickS3 CSV logs in a table.")
    parser.add_argument("log_dir", nargs="?", type=Path, default=Path("notes-private"), help="Directory with CSV files")
    parser.add_argument("--axis", choices=["gx", "gy", "gz"], default="gx", help="Gyro axis (default: gx)")
    parser.add_argument("--mode", choices=["auto", "pool", "openwater"], default="auto", help="Filter mode")
    parser.add_argument("--fc", type=float, default=2.5, help="Pool low-pass cutoff in Hz")
    parser.add_argument("--bp-low", type=float, default=0.4, help="Open-water bandpass low Hz")
    parser.add_argument("--bp-high", type=float, default=2.5, help="Open-water bandpass high Hz")
    parser.add_argument("--hyst", type=float, default=20.0, help="Zero-crossing hysteresis in deg/s")
    parser.add_argument("--turn-dps", type=float, default=15.0, help="Gyro norm threshold for wall/pause")
    parser.add_argument("--turn-min-s", type=float, default=2.0, help="Minimum pause duration in seconds")
    parser.add_argument("--detect-turns-ow", action="store_true", help="Also detect pauses in openwater mode")
    args = parser.parse_args()

    csv_files = sorted(args.log_dir.glob("*.csv"))
    if not csv_files:
        print(f"No .csv files found in {args.log_dir}")
        return

    rows = [
        summarize_file(
            path,
            axis=args.axis,
            cli_mode=args.mode,
            fc_hz=args.fc,
            bp_low=args.bp_low,
            bp_high=args.bp_high,
            hyst_dps=args.hyst,
            turn_dps=args.turn_dps,
            turn_min_s=args.turn_min_s,
            detect_turns_ow=args.detect_turns_ow,
        )
        for path in csv_files
    ]

    header = f"{'File':<24} {'Tag':<6} {'Mode':<9} {'Dur(s)':>7} {'Strokes':>7} {'Turns':>5} {'SPM(act)':>8} {'SPM(tot)':>8}"
    print(header)
    print("-" * len(header))
    for r in rows:
        print(
            f"{str(r['file']):<24} {str(r['tag']):<6} {str(r['mode']):<9} "
            f"{float(r['duration_s']):>7.1f} {int(r['strokes']):>7d} {int(r['turns']):>5d} "
            f"{float(r['spm_active']):>8.1f} {float(r['spm_total']):>8.1f}"
        )


if __name__ == "__main__":
    main()
