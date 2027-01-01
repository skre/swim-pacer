#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Stefan Kremer
# SPDX-License-Identifier: GPL-3.0-or-later
"""Write webapp/demo/swim-pacer-demo.json: made-up, labelled recordings to try the web app with.

    .venv/bin/python tools/make_webapp_demo.py

Everything is computed here; no real swim log goes into the file. It has the format of a backup
("Alles sichern"), so opening it in the app adds the recordings with their labels and dates.
"""
from __future__ import annotations

import json
import tempfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from make_webapp_fixtures import HEADER, ROOT, expected

OUT = ROOT / "webapp" / "demo" / "swim-pacer-demo.json"
HZ = 50
GLIDE_S = 1.6
TARGET = {"spm": 36, "tolerance": 2}
# Head roll, head pitch (deg/s) and how much the head turns to breathe, per stroke
STYLES = {"kraul": (125, 45, 0.35), "ruecken": (70, 20, 0.0), "brust": (45, 120, 0.0)}


@dataclass
class Swim:
    seconds: float
    spm: float
    kind: str = "kraul"


@dataclass
class Demo:
    name: str
    date: str
    parts: list[Swim | float]  # a number is a rest in seconds
    note: str
    tag: str = "25m"
    labelled: bool = True


def laps(times: list[float], rates: list[float], rest: float = 8) -> list[Swim | float]:
    parts: list[Swim | float] = [4.0]
    for seconds, spm in zip(times, rates):
        parts += [Swim(seconds, spm), rest]
    return parts


DEMOS = [
    Demo("Demo 1 Einschwimmen", "2026-12-08T17:30:00.000Z",
         [4.0, Swim(27, 33), 9.0, Swim(31, 30, "ruecken"), 10.0, Swim(33, 27, "brust"), 9.0, Swim(26, 34), 5.0],
         "Verschiedene Lagen, locker geschwommen."),
    Demo("Demo 2 Zu schnell los", "2026-12-12T09:00:00.000Z",
         laps([24, 24.5, 25, 26, 27, 28], [35, 36.5, 38, 40, 41.5, 43]),
         "Die Zugfrequenz steigt, die Bahnen werden trotzdem langsamer."),
    Demo("Demo 3 Besser eingeteilt", "2026-12-19T09:15:00.000Z",
         laps([25, 25, 25.5, 25.5, 26, 26], [35.5, 36, 36.5, 37.5, 38, 39]),
         "Gegen Ende noch etwas zu hektisch."),
    Demo("Demo 4 Gleichmäßig", "2026-12-28T17:45:00.000Z",
         laps([24.5, 24.5, 24.5, 25, 24.5, 24.5], [35.5, 36, 36, 35.5, 36, 36]),
         "Frequenz über alle Bahnen gehalten."),
    Demo("Demo 5 Sprints", "2026-12-28T18:05:00.000Z",
         laps([19, 19.5, 20], [42, 43, 44], rest=14), "Drei schnelle Bahnen mit langer Pause."),
    Demo("Demo 6 Freiwasser", "2026-12-23T11:00:00.000Z", [Swim(110, 34)],
         "Mit Wellen; ohne Bahnen gibt es keine Strecke.", tag="ow"),
    Demo("Demo 7 Zum Ausprobieren", "2026-12-29T17:30:00.000Z",
         [4.0, Swim(25, 36), 8.0, Swim(25, 36), Swim(25.5, 37), 8.0, Swim(32, 27, "brust"), 5.0],
         "Noch nicht beschriftet. Der zweite Schwimmabschnitt sind zwei Bahnen ohne Pause: "
         "mit „Hier trennen“ teilen. Die letzte Bahn ist Brust.", labelled=False),
]


def signal(demo: Demo, rng: np.random.Generator) -> np.ndarray:
    """Rows of ax, ay, az, gx, gy, gz at 50 Hz."""
    blocks = []
    for part in demo.parts:
        seconds = part.seconds if isinstance(part, Swim) else part
        n = round(seconds * HZ)
        t = np.arange(n) / HZ
        out = np.zeros((6, n))
        if isinstance(part, Swim):
            roll, pitch, breath = STYLES[part.kind]
            glide = 0 if demo.tag == "ow" else GLIDE_S
            # No two strokes take equally long, and the rate wanders a little.
            wander = 1 + 0.02 * np.sin(2 * np.pi * t / 9 + rng.uniform(0, 6))
            phase = np.cumsum(part.spm / 60 * wander * (t >= glide)) / HZ
            strength = np.clip((t - glide) / 0.8, 0, 1) * np.clip((seconds - t) / 0.4, 0, 1)
            cycle = phase.astype(int)
            strength = strength * rng.normal(1, 0.06, cycle.max() + 1)[cycle]
            wave = 2 * np.pi * phase
            breathing = 1 + breath * ((cycle % 2) == 0) * (np.sin(wave) > 0)
            kicks = 60 * np.sin(2 * np.pi * 2.1 * t) * (t < glide)
            out[3] = roll * strength * breathing * (np.sin(wave) + 0.18 * np.sin(2 * wave + 0.7))
            out[4] = pitch * strength * np.sin(wave * (1 if part.kind == "brust" else 2) + 0.4) + kicks
            out[5] = 30 * strength * np.sin(wave + 1.1)
            out[0] = 0.22 * strength * np.sin(wave * 2)
            out[1] = 0.30 * strength * -np.cos(wave)
            out[3:] += rng.normal(0, 7, (3, n))
            out[:3] += rng.normal(0, 0.05, (3, n))
        blocks.append(out)
    rows = np.concatenate(blocks, axis=1)
    n = rows.shape[1]
    rows[2] += np.sqrt(np.clip(1 - rows[0] ** 2 - rows[1] ** 2, 0.2, 1))
    if demo.tag == "ow":
        t = np.arange(n) / HZ
        rows[3] += 45 * np.sin(2 * np.pi * 0.21 * t)
        rows[4] += 25 * np.sin(2 * np.pi * 0.17 * t + 1)
    rows[:3] += rng.normal(0, 0.01, (3, n))
    rows[3:] += rng.normal(0, 1.5, (3, n))
    return rows


def to_csv(demo: Demo, rows: np.ndarray) -> str:
    n = rows.shape[1]
    temp = 27.5 + 3.5 * np.exp(-np.arange(n) / HZ / 60)  # the device cools down to the water
    lines = [f"# tag={demo.tag}", HEADER]
    lines += [f"{i * 1000 // HZ},{a:.3f},{b:.3f},{c:.3f},{x:.1f},{y:.1f},{z:.1f},{temp[i]:.1f}"
              for i, (a, b, c, x, y, z) in enumerate(rows.T)]
    return "\n".join(lines) + "\n"


def labels(demo: Demo, raw: str) -> dict[str, object]:
    """Sections as the app proposes them, with the swimming style the demo knows."""
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "demo.csv"
        path.write_text(raw, encoding="utf-8")
        turns = expected(path)["turns"]
    end = (len(raw.splitlines()) - 3) / HZ
    pool = None if demo.tag == "ow" else int(demo.tag[:-1])
    spans, at = [], 0.0
    for a, b in [*turns, [end, end]]:
        spans += [(x, y, rest) for x, y, rest in ((at, a, False), (a, b, True)) if y - x > 1e-3]
        at = b
    swims = [p for p in demo.parts if isinstance(p, Swim)]
    found = sum(not rest for *_, rest in spans)
    if demo.labelled and found != len(swims):
        raise SystemExit(f"{demo.name}: {found} swims detected, {len(swims)} expected")
    sections = []
    for i, (a, b, rest) in enumerate(spans, 1):
        kind = "pause" if rest else swims.pop(0).kind if demo.labelled else "schwimmen"
        sections.append({"id": f"s{i}", "start": a, "end": b, "kind": kind, "lengths": int(not rest and pool is not None),
                         "note": "", "source": "corrected" if demo.labelled and not rest else "proposed"})
    return {"version": 1, "poolLength": pool, "sections": sections, "addedStrokes": [], "removedStrokes": [], "note": demo.note}


def main() -> None:
    recordings = []
    for number, demo in enumerate(DEMOS, 1):
        raw = to_csv(demo, signal(demo, np.random.default_rng(number)))
        recordings.append({"name": f"{demo.name}.csv", "raw": raw, "date": demo.date, "dateEstimated": False,
                           "transferId": f"demo-{demo.date[:10]}", "labels": labels(demo, raw)})
    backup = {"format": "swim-pacer-backup", "version": 1, "recordings": recordings,
              "settings": {"target": TARGET, "tracks": [], "lastStick": None}}
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(backup, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{OUT}: {len(recordings)} recordings, {OUT.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
