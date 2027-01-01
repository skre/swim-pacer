# SPDX-FileCopyrightText: 2026 Stefan Kremer
# SPDX-License-Identifier: GPL-3.0-or-later
"""The pacer core against the Python detection, and its cues on made-up swims.

    .venv/bin/python -m unittest discover -s firmware/pacer-core/tests
"""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

import numpy as np

CORE = Path(__file__).resolve().parents[1]
FIXTURES = CORE.parents[1] / "webapp" / "tests" / "fixtures"
BUILD = tempfile.TemporaryDirectory()
REPLAY = Path(BUILD.name) / "replay"


def setUpModule():
    for name in ("replay", "plan"):
        subprocess.run(["c++", "-std=c++11", "-Wall", "-Wextra", "-Werror", "-Wdouble-promotion",
                        "-fsanitize=address,undefined", "-I", CORE / "src", CORE / "src" / "pacer.cpp",
                        CORE / "src" / "program.cpp", CORE / "tests" / f"{name}.cpp", "-o", REPLAY.with_name(name)], check=True)


def tearDownModule():
    BUILD.cleanup()


def replay(path, mode="pool", target=0):
    """Events by name; each is (time in s, value, ...). Withdrawn strokes are already taken out."""
    text = subprocess.run([REPLAY, path, mode, str(target)], check=True, capture_output=True, text=True).stdout
    events = {k: [] for k in ("stroke", "wall", "length", "cue", "total")}
    for line in text.splitlines():
        name, *values = line.split()
        if name == "withdraw":
            del events["stroke"][-int(values[1]):]
        elif name == "total":
            events["total"] = [int(v) for v in values]
        elif name == "cue":
            events["cue"].append((int(values[0]) / 1000, float(values[1]), values[2]))
        else:
            events[name].append((int(values[0]) / 1000, *(float(v) for v in values[1:])))
    return events


def made_up(phases, target=0, mode="pool", start_ms=0, axis=(1, 0, 0)):
    """A swim of (seconds, strokes per minute) phases; the roll angle runs on without jumps."""
    phase, rows, n = 0.0, [], 0
    for seconds, spm in phases:
        for _ in range(round(seconds * 50)):
            phase += 2 * np.pi * spm / 60 / 50
            gx, gy, gz = np.array(axis) * (-150 * np.sin(phase) if spm else 0.0)
            rows.append(f"{(start_ms + n * 20) % 2**32},0,0,1,{gx:.3f},{gy:.3f},{gz:.3f},30")
            n += 1
    with tempfile.NamedTemporaryFile("w", suffix=".csv") as f:
        f.write("\n".join(rows) + "\n")
        f.flush()
        return replay(f.name, mode, target)


class SameAsPython(unittest.TestCase):
    def test_pool(self):
        for name in ("swim_001_25m", "swim_002_50m", "time_gap", "no_motion", "lengthwise", "askew"):
            with self.subTest(name):
                want = json.loads((FIXTURES / f"{name}.json").read_text())
                got = replay(FIXTURES / f"{name}.csv")
                np.testing.assert_allclose([s[0] for s in got["stroke"]], want["strokes"], atol=0.021)
                np.testing.assert_allclose([w[1] / 1000 for w in got["wall"]], [t[0] for t in want["turns"]], atol=0.021)
                self.assertEqual(len(want["strokes"]), got["total"][0])

    def test_open_water(self):
        # Live filtering needs some seconds to settle and shifts the strokes a little.
        want = [s for s in json.loads((FIXTURES / "swim_003_ow.json").read_text())["strokes"] if s > 6]
        got = [s[0] for s in replay(FIXTURES / "swim_003_ow.csv", "openwater")["stroke"] if s[0] > 6]
        self.assertAlmostEqual(len(want), len(got), delta=1)
        np.testing.assert_allclose(np.diff(got), 1 / 0.65, atol=0.15)

    def test_swell_alone_is_no_stroke(self):
        self.assertEqual([], [s for s in made_up([(60, 12)], mode="openwater")["stroke"] if s[0] > 6])


class Mounting(unittest.TestCase):
    AXES = {"crosswise": (1, 0, 0), "lengthwise": (0, 1, 0), "upside down": (0, -1, 0), "askew": (0.6, -0.5, 0.62)}

    def test_any_way_round(self):
        for mode in ("pool", "openwater"):
            for name, axis in self.AXES.items():
                with self.subTest(f"{name}, {mode}"):
                    got = made_up([(3, 0), (30, 40)], target=30, mode=mode, axis=axis)
                    self.assertAlmostEqual(20, got["total"][0], delta=1)
                    self.assertTrue(got["cue"])

    def test_turning_the_head_up_does_not_take_over(self):
        # 1.5 s of strong pitching, as in a flip turn, between two stretches of swimming
        rows = []
        for i in range(61 * 50 + 25):
            t = i / 50
            roll = 150 * np.sin(2 * np.pi * 40 / 60 * t)
            pitch = 400 if 30 <= t < 31.5 else 0
            rows.append(f"{i * 20},0,0,1,{roll:.2f},{pitch},0,30")
        with tempfile.NamedTemporaryFile("w", suffix=".csv") as f:
            f.write("\n".join(rows) + "\n")
            f.flush()
            after = [s for s in replay(f.name)["stroke"] if s[0] > 35]
        self.assertAlmostEqual(17.5, len(after), delta=1)


class Rate(unittest.TestCase):
    def test_follows_the_swimmer(self):
        for spm in (20, 30, 45, 60):
            with self.subTest(spm):
                self.assertAlmostEqual(spm, made_up([(30, spm)])["stroke"][-1][1], delta=1)

    def test_rest_is_not_averaged_in(self):
        after = [s for s in made_up([(20, 40), (20, 0), (20, 40)])["stroke"] if s[0] > 40]
        self.assertEqual(0, after[0][1])                      # unknown until enough strokes are in
        self.assertAlmostEqual(40, after[-1][1], delta=1)


class Cues(unittest.TestCase):
    def test_silent_on_target(self):
        for spm in (29, 30, 31):
            with self.subTest(spm):
                self.assertEqual([], made_up([(60, spm)], target=30)["cue"])

    def test_cue_when_too_fast_then_a_break(self):
        cues = [c[0] for c in made_up([(60, 40)], target=30)["cue"]]
        self.assertGreater(cues[0], 4)
        self.assertLess(cues[0], 15)
        self.assertGreaterEqual(len(cues), 3)
        self.assertGreaterEqual(min(np.diff(cues)), 10)

    def test_says_which_way(self):
        self.assertEqual({"fast"}, {c[2] for c in made_up([(60, 40)], target=30)["cue"]})
        slow = made_up([(60, 24)], target=30)["cue"]
        self.assertEqual({"slow"}, {c[2] for c in slow})
        self.assertGreaterEqual(min(np.diff([c[0] for c in slow])), 10)

    def test_slowing_down_stops_the_cues(self):
        cues = [c[0] for c in made_up([(30, 40), (60, 28)], target=30)["cue"]]
        self.assertTrue(cues)
        self.assertLess(cues[-1], 36)

    def test_silent_at_the_wall(self):
        self.assertFalse([c for c in made_up([(20, 40), (20, 0), (20, 40)], target=30)["cue"] if 21 < c[0] < 42])

    def test_no_target_no_cue(self):
        self.assertEqual([], made_up([(60, 60)], target=0)["cue"])

    def test_cue_in_open_water(self):
        self.assertTrue(made_up([(60, 40)], target=30, mode="openwater")["cue"])

    def test_clock_overflow(self):
        # The millisecond clock starts again at 0 after 49.7 days.
        early = made_up([(30, 40), (5, 0), (30, 40)], target=30)
        late = made_up([(30, 40), (5, 0), (30, 40)], target=30, start_ms=2**32 - 20_000)
        self.assertEqual(early["total"], late["total"])
        self.assertEqual(len(early["cue"]), len(late["cue"]))


def plan(text, until_s, presses=(), start_ms=0):
    """Runs a plan: its text as read back, then (time in s, what, ...) for every tick and change of phase."""
    run = subprocess.run([REPLAY.with_name("plan"), text, str(until_s * 1000), str(start_ms),
                          *(str(round(p * 1000)) for p in presses)], capture_output=True, text=True)
    if run.returncode:
        return None, []
    first, *rest = run.stdout.splitlines()
    return first, [(int(a) / 1000, *b) for a, *b in (line.split() for line in rest)]


class Plan(unittest.TestCase):
    def test_ticks_for_each_arm_without_drift(self):
        _, got = plan("29:M:0", 600)
        ticks = [e[0] for e in got if e[1] == "tick"]
        self.assertEqual(580, len(ticks))
        np.testing.assert_allclose(ticks, np.arange(580) * 30 / 29, atol=0.0011)

    def test_phases_change_by_time(self):
        _, got = plan("26:M:300;32:D:600;24:M:60", 1000)
        self.assertEqual([(0, "phase", "0", "26", "M"), (300, "phase", "1", "32", "D"), (900, "phase", "2", "24", "M"),
                          (960, "end")], [e for e in got if e[1] != "tick"])
        ticks = [e[0] for e in got if e[1] == "tick"]
        self.assertFalse([t for t in ticks if 300 <= t < 900 or t >= 960])
        self.assertIn(900, ticks)

    def test_phases_change_by_button(self):
        _, got = plan("26:M:0;32:D:600;24:R:0", 100, presses=(20, 50, 70, 80))
        self.assertEqual([0, 20, 50, 70], [e[0] for e in got if e[1] != "tick"])
        self.assertEqual("end", got[-1][1])

    def test_clock_overflow(self):
        self.assertEqual(plan("26:M:20;32:D:5", 60), plan("26:M:20;32:D:5", 60, start_ms=2**32 - 10_000))

    def test_read_back(self):
        for text in ("26:M:300;32:D:0", "60:R:0", ";".join(["15:M:36000"] * 12)):
            self.assertEqual(text, plan(text, 1)[0])

    def test_refuses_nonsense(self):
        for text in ("", "26", "26:M", "26:X:3", "14:M:3", "61:M:3", "26:M:3;", ";26:M:3", "26:M:-3", "26:M:3x", "26:M:36001",
                     " 26:M:3", "26:M:99999999999999999999", ";".join(["26:M:3"] * 13)):
            with self.subTest(text):
                self.assertEqual((None, []), plan(text, 1))


class Lengths(unittest.TestCase):
    def test_counts_a_length_at_each_rest(self):
        got = made_up([(5, 0), (20, 42), (5, 0), (20, 42), (5, 0)])
        self.assertEqual(2, got["total"][1])
        for _, strokes, ms in got["length"]:
            self.assertAlmostEqual(14, strokes, delta=1)
            self.assertAlmostEqual(20, ms / 1000, delta=1)

    def test_waiting_is_no_length(self):
        self.assertEqual(0, made_up([(5, 0), (3, 42), (5, 0), (5, 0)])["total"][1])


if __name__ == "__main__":
    unittest.main()
