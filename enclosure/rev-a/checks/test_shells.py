# SPDX-FileCopyrightText: 2026 Stefan Kremer
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""The shell draft: whole parts, nothing collides, walls where water stands outside."""
import unittest

import paths  # noqa: F401
from build123d import Cylinder, Pos

import button_sample as B
import params as P
import shells as S


def volume(shape) -> float:
    return shape.volume if shape is not None else 0.0


class Shells(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.front, cls.cover, cls.inside = S.front_shell(), S.back_cover(), S.stand_ins()

    def test_each_is_one_valid_solid(self):
        for p in (self.front, self.cover):
            self.assertTrue(p.is_valid)
            self.assertEqual(len(p.solids()), 1)

    def test_together_as_large_as_the_dummy(self):
        a, b = self.front.bounding_box(), self.cover.bounding_box()
        self.assertAlmostEqual(b.min.Z, 0, 3)
        self.assertAlmostEqual(a.max.Z, P.THICKNESS, 3)
        self.assertAlmostEqual(a.size.X, 2 * P.LARGE.a, 1)

    def test_nothing_collides(self):
        self.assertLess(volume(self.front & self.cover), 1e-3)
        for name, part in self.inside.items():
            for shell in (self.front, self.cover):
                self.assertLess(volume(shell & part), 1e-3, name)
        names = list(self.inside)
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                self.assertLess(volume(self.inside[a] & self.inside[b]), 1e-3, (a, b))

    def test_cover_goes_in_from_the_right(self):
        """Shifted by 0.8 mm the tongue passes the mouth of its slot."""
        tongue = self.cover & S._block(-32, -8, -26, 8, S.SPLIT, 9)
        for dz in (0, -0.5, -1, -1.5):
            self.assertLess(volume(self.front & (Pos(0.8, 0, dz) * tongue)), 1e-3, dz)
        self.assertGreater(volume(self.front & (Pos(0, 0, -0.5) * tongue)), 0.1)    # holds when in place

    def test_board_screws_do_not_break_through(self):
        for name, at in S.g.HOLES.items():
            x, y = P.to_device(*at)
            above = Pos(x, y, S.PILOT_TOP[name] + 0.05) * Cylinder(S.PILOT_D / 2, 0.9, align=B.UP)
            self.assertAlmostEqual(volume(self.front & above), above.volume, 2, name)

    def test_cover_screws_have_room_for_metal_threads(self):
        sunk, hole, length = S.INSERT_SUNK, S.INSERT_HOLE_D, S.INSERT_L
        for x, y in P.SCREWS:
            seat = Pos(x, y, S.SPLIT + sunk)
            self.assertLess(volume(self.front & (seat * Cylinder(hole / 2 - 0.01, length, align=B.UP))), 1e-3)
            wall = seat * (Cylinder(hole / 2 + S.INSERT_WALL - 0.02, length, align=B.UP) - Cylinder(hole / 2 + 0.01, length, align=B.UP))
            self.assertAlmostEqual(volume(self.front & wall), wall.volume, 2, (x, y))
        # The screw takes at least 1.5 times its diameter of thread and does not reach the bottom
        tip = S.HEAD_DEPTH + S.COVER_SCREW_L
        self.assertGreaterEqual(min(tip, S.SPLIT + sunk + length) - (S.SPLIT + sunk), 3.0)
        self.assertGreater(S.SPLIT + S.SCREW_DEPTH, tip + 0.5)

    def test_seal_faces_are_whole(self):
        inner = P.CLEARANCE + P.INNER_LAND
        face = S._around_board(inner + P.GROOVE_W + P.OUTER_LAND, S.SPLIT, S.SPLIT + 0.5) - S._around_board(P.CLEARANCE, 0, 9)
        self.assertAlmostEqual(volume(self.front & face), face.volume, 2)
        land = S._around_board(inner, S.FLOOR, S.SPLIT) - S._around_board(P.CLEARANCE, 0, 9)
        self.assertAlmostEqual(volume(self.cover & land), land.volume, 2)
        floor = S._around_board(inner + P.GROOVE_W, 1.0, S.SPLIT - S.RING_GROOVE_DEPTH) - S._around_board(inner, 0, 9)
        self.assertAlmostEqual(volume(self.cover & floor), floor.volume, 2)


if __name__ == "__main__":
    unittest.main()
