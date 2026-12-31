# SPDX-FileCopyrightText: 2026 Stefan Kremer
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""The two wear dummies: size, orientation, features by touch, no sharp edges."""
import unittest

import paths  # noqa: F401
from build123d import Box, fillet

import dummies as D
import outline as O
import params as P
import solids as S


def polygon_area(pts):
    return abs(sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]))) / 2


class HelperSelfTest(unittest.TestCase):
    def test_sharp_edge_finder(self):
        self.assertEqual(len(S.sharp_convex_edges(Box(10, 10, 10))), 12)
        b = Box(10, 10, 10)
        self.assertEqual(S.sharp_convex_edges(fillet(b.edges(), 1)), [])
        notched = Box(10, 10, 10) - Box(4, 4, 20)
        self.assertEqual(len(S.sharp_convex_edges(notched)), 12 + 8)     # 4 inner corners are concave


class Dummies(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parts = {name: (o, D.dummy(o)) for name, o in (("large", P.LARGE), ("small", P.SMALL))}

    def each(self):
        return self.parts.values()

    def test_solid_and_size(self):
        for o, d in self.each():
            s = d.bounding_box().size
            self.assertTrue(d.is_valid)
            self.assertEqual(len(d.solids()), 1)
            self.assertAlmostEqual(s.X, 2 * o.a, delta=0.1)
            self.assertAlmostEqual(s.Y, 2 * o.b, delta=0.1)
            self.assertAlmostEqual(s.Z, P.THICKNESS, delta=0.01)

    def test_back_is_flat(self):
        for o, d in self.each():
            self.assertGreater(S.back_face_area(d), 0.6 * polygon_area(O.points(o)))

    def test_not_mirrored(self):
        my = P.BUTTONS["MID"][1]
        for o, d in self.each():
            ex = D.eyelet_x(o)
            self.assertGreater(ex, 0)
            self.assertFalse(d.is_inside((ex, 0, 8)))
            self.assertTrue(d.is_inside((-ex, 0, 8)))
            self.assertLess(my, 0)
            self.assertFalse(d.is_inside((8, my, P.THICKNESS - 0.5)))
            self.assertTrue(d.is_inside((8, -my, P.THICKNESS - 0.5)))

    def test_eyelet_keeps_its_wall(self):
        for o, _ in self.each():
            self.assertGreaterEqual(O.screw_room(o, D.eyelet_x(o), 0), P.EYELET_D / 2 + P.EYELET_WALL - 1e-6)

    def test_bump_only_at_mid(self):
        z = P.THICKNESS - D.GROOVE[2] + 0.3
        for _, d in self.each():
            self.assertTrue(d.is_inside((*P.BUTTONS["MID"], z)))
            for k in ("LEFT", "RIGHT"):
                self.assertFalse(d.is_inside((*P.BUTTONS[k], z)))

    def test_bump_below_surface(self):
        self.assertLessEqual(D.BUMP[1], D.GROOVE[2] - 0.4)

    def test_no_sharp_outside_edges(self):
        for _, d in self.each():
            self.assertEqual(S.sharp_convex_edges(d, max_deg=30), [])


if __name__ == "__main__":
    unittest.main()
