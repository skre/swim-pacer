# SPDX-FileCopyrightText: 2026 Stefan Kremer
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""The shell draft: whole parts, nothing collides, walls where water stands outside."""
import math
import unittest

import paths  # noqa: F401
from build123d import Cylinder, GeomType, Pos

import button_sample as B
import dummies as D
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

    def test_cover_has_no_hook(self):
        """A printed hook would break between its layers; screws hold both ends."""
        self.assertAlmostEqual(self.cover.bounding_box().max.Z, S.SPLIT, 3)

    def test_both_shells_lie_flat_for_printing(self):
        """Front shell on its seal face, cover on its back: large flat areas, seal face smooth from the plate."""
        for part, z, least in ((self.front, S.SPLIT, 1000), (self.cover, 0, 1500)):
            self.assertAlmostEqual(part.bounding_box().min.Z, z, 3)
            on_plate = [f.area for f in part.faces() if f.geom_type == GeomType.PLANE and abs(f.bounding_box().max.Z - z) < 1e-4]
            self.assertGreater(sum(on_plate), least)

    def test_floor_over_the_coil(self):
        x, y = S.COIL_AT
        floor = Pos(x, y, 0) * Cylinder(S.COIL_ROOM_D / 2, 1.5, align=B.UP)
        self.assertAlmostEqual(volume(self.cover & floor), floor.volume, 2)
        self.assertFalse(self.cover.is_inside((x, y, 1.55)))
        coil = self.inside["coil"].bounding_box()
        self.assertGreaterEqual(coil.min.Z - 1.5, P.STACK["free gap to the cover"] - 1e-6)     # may bend inwards

    def test_screw_heads_stay_below_the_rounded_rim(self):
        for (x, y), d, head in [(s, P.SCREW_HEAD_D, 1.3) for s in P.SCREWS] + [(s, 4.5, 1.6) for s in P.PLASTIC_SCREWS]:
            room = Pos(x, y, S.HEAD_DEPTH) * Cylinder(d / 2, 3, align=B.DOWN)
            self.assertLess(volume(self.cover & room), 1e-3)
            around = Pos(x, y, S.HEAD_DEPTH - head) * (Cylinder(d / 2 + 0.8, head, align=B.UP) - Cylinder(d / 2 + 0.11, head, align=B.UP))
            self.assertAlmostEqual(volume(self.cover & around), around.volume, 1, (x, y))

    def test_plastic_screws_have_thread_and_wall(self):
        tip = S.HEAD_DEPTH + S.PLASTIC_SCREW_L
        for x, y in P.PLASTIC_SCREWS:
            hole = Pos(x, y, S.SPLIT) * Cylinder(S.PLASTIC_PILOT_D / 2 - 0.01, tip + 0.4 - S.SPLIT, align=B.UP)
            self.assertLess(volume(self.front & hole), 1e-3)
            hole = Pos(x, y, S.SPLIT + 0.5) * Cylinder(S.PLASTIC_PILOT_D / 2, S.PLASTIC_DEPTH - 0.5, align=B.UP)
            skin = D.pebble(P.LARGE).faces()
            self.assertGreaterEqual(min(f.distance_to(hole) for f in skin), 1.6 - 1e-3, (x, y))
        self.assertGreaterEqual(tip - S.SPLIT, 3 * 2.5)

    def test_ring_is_squeezed_and_has_room(self):
        ring = 2.0
        self.assertTrue(0.20 <= 1 - S.RING_GROOVE_DEPTH / ring <= 0.30)
        self.assertLessEqual(math.pi * ring ** 2 / 4, 0.9 * P.GROOVE_W * S.RING_GROOVE_DEPTH)
        # A ring of 47 mm lies against the inner wall, where the water pushes it
        r = S.g.CORNER_R + P.CLEARANCE + P.INNER_LAND
        wall = 2 * (S.g.BOARD_W + S.g.BOARD_H - 4 * S.g.CORNER_R) + 2 * math.pi * r
        self.assertTrue(0 <= wall / (math.pi * 47) - 1 <= 0.03)

    def test_board_screws_do_not_break_through(self):
        for name, at in S.g.HOLES.items():
            x, y = P.to_device(*at)
            above = Pos(x, y, S.PILOT_TOP[name] + 0.05) * Cylinder(S.PILOT_D / 2, 0.9, align=B.UP)
            self.assertAlmostEqual(volume(self.front & above), above.volume, 2, name)

    def test_cover_screws_have_room_for_metal_threads(self):
        self.assertGreaterEqual(S.INSERT_WALL, 1.6)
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
        face = S._around_board(inner + P.GROOVE_W + 0.7, S.SPLIT, S.SPLIT + 0.5) - S._around_board(P.CLEARANCE, 0, 9)
        self.assertAlmostEqual(volume(self.front & face), face.volume, 2)
        land = S._around_board(inner, S.FLOOR, S.SPLIT) - S._around_board(P.CLEARANCE, 0, 9)
        self.assertAlmostEqual(volume(self.cover & land), land.volume, 2)
        floor = S._around_board(inner + P.GROOVE_W, S.SPLIT - S.RING_GROOVE_DEPTH - 1.6, S.SPLIT - S.RING_GROOVE_DEPTH) - S._around_board(inner, 0, 9)
        self.assertAlmostEqual(volume(self.cover & floor), floor.volume, 2)


if __name__ == "__main__":
    unittest.main()
