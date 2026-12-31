# SPDX-FileCopyrightText: 2026 Stefan Kremer
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""The committed print files are the current model: closed, in millimetres, nothing missing."""
import unittest

import paths
from build123d import CenterOf, import_step

import export as E


def difference(a, b) -> float:
    """Volume that only one of the two solids has."""
    common = a & b
    return a.volume + b.volume - 2 * sum(s.volume for s in common.solids())


class Exports(unittest.TestCase):
    def test_exports_reimport(self):
        for stem, build in E.PARTS.items():
            with self.subTest(stem):
                part = build()
                step = import_step(paths.OUT / f"{stem}.step")
                self.assertTrue(step.is_valid)
                self.assertLess(abs(difference(step, part)), 1.0)      # mm3: no stale file
                vol, open_edges, size_x, centre = E.stl_facts(paths.OUT / f"{stem}.stl")
                for got, want in zip(centre, part.center(CenterOf.MASS)):
                    self.assertAlmostEqual(got, want, delta=0.04)      # mirrored would be 0.12 off
                self.assertEqual(open_edges, 0)
                self.assertAlmostEqual(vol / part.volume, 1, delta=0.01)
                self.assertAlmostEqual(size_x, part.bounding_box().size.X, delta=0.1)

    def test_out_holds_only_known_files(self):
        known = {f"{s}.{x}" for s in E.PARTS for x in ("step", "stl")} | {"overview.png"}
        self.assertEqual({p.name for p in paths.OUT.iterdir()}, known)

    def test_step_unit_is_mm(self):
        for stem in E.PARTS:
            with self.subTest(stem):
                self.assertIn("SI_UNIT(.MILLI.,.METRE.)", (paths.OUT / f"{stem}.step").read_text())


if __name__ == "__main__":
    unittest.main()
