#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Stefan Kremer
# SPDX-License-Identifier: GPL-3.0-or-later
"""Write the test data that keeps the web app's detection equal to plot_swim_log.py.

    .venv/bin/python tools/make_webapp_fixtures.py                      # synthetic, into webapp/tests/fixtures
    .venv/bin/python tools/make_webapp_fixtures.py --check-private DIR  # expected results for the real logs

The real logs stay in notes-private/; DIR must be a temporary folder.
Run it again after every change to the detection.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from plot_swim_log import GYRO, detect_strokes, detect_turns, load_log, lowpass_1pole, resolve_mode, stroke_signal

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "webapp" / "tests" / "fixtures"
HEADER = "t_ms,ax,ay,az,gx,gy,gz,temp_c"


def expected(csv_path: Path) -> dict[str, object]:
    df, tag = load_log(csv_path)
    mode = resolve_mode("auto", tag)
    t = df["t_s"].to_numpy(dtype=float)
    dt = float(np.median(np.diff(t))) if len(t) > 1 else 0.02
    gyro = df[GYRO].to_numpy(dtype=float)
    norm = lowpass_1pole(np.linalg.norm(gyro, axis=1), dt, 1.5)
    filtered, _ = stroke_signal(gyro, norm, dt, mode)
    turns = detect_turns(t, norm) if mode == "pool" else []
    return {
        "mode": mode,
        "strokes": [float(s) for s in detect_strokes(t, filtered, turns)],
        "turns": [[float(a), float(b)] for a, b in turns],
        "filtered_every_25th": [float(v) for v in filtered[::25]],
    }


def write_log(name: str, tag: str, t_ms: np.ndarray, roll: np.ndarray, rng: np.random.Generator,
              axis: tuple[float, float, float] = (1, 0.08, 0)) -> None:
    """A log with the head rolling about this axis of the stick."""
    n = len(t_ms)
    noise = rng.normal(0.0, 1.0, (6, n))
    lines = [f"# tag={tag}", HEADER]
    for i in range(n):
        lines.append(
            f"{int(t_ms[i])},{0.02 * noise[0, i]:.4f},{0.02 * noise[1, i]:.4f},{1 + 0.02 * noise[2, i]:.4f},"
            f"{axis[0] * roll[i] + noise[3, i]:.2f},{axis[1] * roll[i] + noise[4, i]:.2f},"
            f"{axis[2] * roll[i] + noise[5, i]:.2f},29.50"
        )
    (FIXTURES / name).write_text("\n".join(lines) + "\n", encoding="utf-8")


def swim(phases: list[tuple[float, float]]) -> np.ndarray:
    """Head-roll rate for (seconds, strokes per minute) phases at 50 Hz; 0 strokes per minute is rest."""
    parts = []
    for seconds, spm in phases:
        t = np.arange(round(seconds * 50)) / 50
        parts.append(150 * np.sin(2 * np.pi * spm / 60 * t) if spm else np.zeros(len(t)))
    return np.concatenate(parts)


def make_synthetic() -> list[Path]:
    FIXTURES.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(20261231)

    def grid(gx: np.ndarray) -> np.ndarray:
        return np.arange(len(gx)) * 20

    laps = swim([(3, 0), (20, 42), (5, 0), (20, 42), (5, 0), (20, 39), (5, 0), (20, 36), (4, 0)])
    write_log("swim_001_25m.csv", "25m", grid(laps), laps, rng)

    rest_end = swim([(24, 40), (8, 0)])
    write_log("swim_002_50m.csv", "50m", grid(rest_end), rest_end, rng)

    t = np.arange(60 * 50 + 7) / 50
    sea = 140 * np.sin(2 * np.pi * 0.65 * t) + 60 * np.sin(2 * np.pi * 0.2 * t)
    write_log("swim_003_ow.csv", "ow", grid(sea), sea, rng)

    gap = swim([(20, 42), (4, 0), (6, 42)])
    gap_ms = grid(gap)
    gap_ms[500:] += 300
    write_log("time_gap.csv", "25m", gap_ms, gap, rng)

    write_log("five_samples.csv", "ow", np.arange(5) * 20, np.array([0.0, 40, 80, 40, 0]), rng)

    still = np.zeros(500)
    write_log("no_motion.csv", "25m", grid(still), still, rng)

    # Worn lengthwise, and askew: same swim as swim_002
    write_log("lengthwise.csv", "50m", grid(rest_end), rest_end, rng, axis=(0, 1, 0))
    write_log("askew.csv", "50m", grid(rest_end), rest_end, rng, axis=(-0.5, 0.62, 0.6))
    return sorted(FIXTURES.glob("*.csv"))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check-private", type=Path, metavar="DIR")
    args = parser.parse_args()
    if args.check_private:
        out, logs = args.check_private, sorted((ROOT / "notes-private").glob("swim_*.csv"))
    else:
        out, logs = FIXTURES, make_synthetic()
    for log in logs:
        (out / f"{log.stem}.json").write_text(json.dumps(expected(log), indent=1) + "\n", encoding="utf-8")
        print(f"{log.name}: {out / (log.stem + '.json')}")


if __name__ == "__main__":
    main()
