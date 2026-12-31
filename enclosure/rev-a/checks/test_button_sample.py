# SPDX-FileCopyrightText: 2026 Stefan Kremer
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Button sample: fits real switches and print tolerance, inserts have the intended web."""
import itertools
import unittest

import paths  # noqa: F401
from build123d import Box, GeomType, Pos

import button_sample as B
import dummies as D
import params as P


def hole_centres(part, diameter):
    """x of every round through-opening of this diameter, sorted."""
    return sorted({round(f.axis_of_rotation.position.X, 3) for f in part.faces()
                   if f.geom_type == GeomType.CYLINDER and abs(2 * f.radius - diameter) < 1e-6})


def web_at(part, x, y, step=0.005):
    """Material thickness along z at one spot."""
    b = part.bounding_box()
    n = int((b.max.Z - b.min.Z) / step) + 2
    return step * sum(part.is_inside((x, y, b.min.Z + step * (i + 0.5))) for i in range(n))


def cavity(a, b):
    """The closed space between the mould halves that holds the insert's centre."""
    box = a.bounding_box().add(b.bounding_box())
    c = box.center()
    void = Pos(c.X, c.Y, c.Z) * Box(box.size.X, box.size.Y, box.size.Z) - a - b
    inside = (6.0, 0, B.INSERT_TOP - 0.6)
    return next(s for s in void.solids() if s.is_inside(inside))


class ButtonSample(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inserts = {"tpu flat": B.insert_tpu(0.5, False), "tpu folded": B.insert_tpu(0.5, True),
                       "silicone": B.silicone_insert()}
        cls.top, cls.base, cls.mould = B.sample_top(), B.sample_base(), B.mould()

    def test_all_parts_valid(self):
        for name, p in [*self.inserts.items(), ("top", self.top), ("base", self.base),
                        ("mould a", self.mould[0]), ("mould b", self.mould[1])]:
            with self.subTest(name):
                self.assertTrue(p.is_valid)
                self.assertEqual(len(p.solids()), 1)

    def test_openings(self):
        self.assertEqual(hole_centres(self.top, 6.0), [-12.0, 0.0, 12.0])

    def test_spots_follow_the_board(self):
        mid = P.BUTTONS["MID"][0]
        for x, name in zip(B.SPOTS, ("LEFT", "MID", "RIGHT")):
            self.assertAlmostEqual(x, P.BUTTONS[name][0] - mid, places=6)

    def test_pockets_have_clearance(self):
        self.assertGreaterEqual(B.POCKET - 6.2, 0.4)         # body
        self.assertGreaterEqual(B.POCKET_LONG - 6.8, 0.4)    # over the terminals
        self.assertGreaterEqual(B.SEAT_CLEARANCE, 0.2)

    def test_inserts_fill_the_groove(self):
        for name, p in self.inserts.items():
            with self.subTest(name):
                s = p.bounding_box().size
                self.assertAlmostEqual(s.X, D.GROOVE[0] - 2 * B.SEAT_CLEARANCE, places=3)
                self.assertAlmostEqual(s.Y, D.GROOVE[1] - 2 * B.SEAT_CLEARANCE, places=3)

    def test_stem_gap(self):
        self.assertTrue(0.1 <= B.stem_gap() <= 0.3)
        for name, p in self.inserts.items():                 # measured: the pusher tip is there
            with self.subTest(name):
                self.assertAlmostEqual(p.bounding_box().min.Z, B.STEM_TOP + B.stem_gap(), places=3)

    def test_web_thickness(self):
        self.assertAlmostEqual(web_at(self.inserts["tpu flat"], -12.0, 2.0), 0.5, delta=0.02)
        self.assertAlmostEqual(web_at(self.inserts["silicone"], -12.0, 2.0), 1.0, delta=0.02)
        self.assertAlmostEqual(web_at(self.inserts["tpu folded"], -12.0, 2.0), 0.5, delta=0.05)  # fold bottom

    def test_bump_only_at_mid(self):
        for name, p in self.inserts.items():
            with self.subTest(name):
                self.assertTrue(p.is_inside((0, 0, B.INSERT_TOP + 0.4)))
                self.assertFalse(p.is_inside((-12, 0, B.INSERT_TOP + 0.05)))
                self.assertFalse(p.is_inside((12, 0, B.INSERT_TOP + 0.05)))

    def test_mould_makes_the_insert(self):
        c, ins = cavity(*self.mould), self.inserts["silicone"]
        self.assertAlmostEqual(c.volume, ins.volume, delta=1)
        self.assertLess((c - ins).volume, 1)

    def test_assembly_does_not_collide(self):
        for name, p in self.inserts.items():
            for (na, a), (nb, b) in itertools.combinations(
                    [("top", self.top), ("base", self.base), (name, p), ("switches", B.switches())], 2):
                with self.subTest(f"{na} / {nb}"):
                    common = a & b
                    self.assertLess(common.volume if common else 0, 0.01)

    def test_screw_bites_into_the_base(self):
        self.assertGreaterEqual(B.SCREW_L - B.TOP_T, 4.0)
        self.assertLessEqual(B.SCREW_L - B.TOP_T, B.BASE_T)


if __name__ == "__main__":
    unittest.main()
