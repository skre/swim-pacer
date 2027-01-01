# SPDX-FileCopyrightText: 2026 Stefan Kremer
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Board, seal and screws fit inside the outline (budgets in params.py)."""
import math
import unittest

import paths  # noqa: F401
import button_sample as B
import geometry as g
import outline as O
import params as P


class OutlineStudy(unittest.TestCase):
    def test_board_numbers_come_from_geometry(self):
        self.assertEqual(P.to_device(g.BOARD_W / 2, g.BOARD_H / 2), (0, 0))
        for name, ref in (("LEFT", "SW1"), ("MID", "SW2"), ("RIGHT", "SW3")):
            self.assertEqual(P.BUTTONS[name], P.to_device(*g.PLACEMENT[ref][:2]))

    def test_board_gap_known_points(self):
        self.assertAlmostEqual(O.board_gap(25, 0), 3)
        self.assertAlmostEqual(O.board_gap(0, -20), 5)
        self.assertAlmostEqual(O.board_gap(16 + 3 * 3, 9 + 4 * 3), 15 - 6)   # corner arc
        self.assertLess(O.board_gap(0, 0), 0)

    def test_thickness_covers_the_stack(self):
        self.assertAlmostEqual(P.STACK["board face to outer surface"], -B.POCKET_FLOOR, places=6)
        self.assertGreaterEqual(P.THICKNESS, sum(P.STACK.values()))
        self.assertLess(P.THICKNESS - sum(P.STACK.values()), 0.1)

    def test_seal_fits_all_round(self):
        self.assertGreaterEqual(O.min_gap(P.LARGE), P.SEAL_BUDGET)

    def test_screws_fit(self):
        self.assertEqual(len(P.SCREWS), 6)
        for s in P.SCREWS:
            with self.subTest(s):
                self.assertGreaterEqual(O.board_gap(*s), 0.5 + 1.2 + 2.5 + 1.6 + 2.2 / 2)
                self.assertGreaterEqual(O.screw_room(P.LARGE, *s), 4.0 / 2 + 1.6)
        self.assertEqual(len(P.PLASTIC_SCREWS), 2)
        for s in P.PLASTIC_SCREWS:
            with self.subTest(s):
                self.assertGreaterEqual(O.board_gap(*s), 0.5 + 1.2 + 2.5 + 1.6 + 2.7 / 2 - 1e-6)
                self.assertGreaterEqual(O.screw_room(P.LARGE, *s), 4.7 / 2 + 1.6)

    def test_walls_suit_a_printer_with_a_04_nozzle(self):
        self.assertGreaterEqual(P.OUTER_LAND, 1.6)
        self.assertGreaterEqual(P.WALL, 1.6)
        self.assertGreaterEqual(P.INNER_LAND, 1.2)      # beside the ring only, dry on both sides

    def test_antenna_end_is_closed_without_metal(self):
        self.assertTrue(all(x < P.to_device(4.15, 0)[0] for x, _ in P.PLASTIC_SCREWS))

    def test_screws_clear_of_antenna_and_eyelet(self):
        for x, y in P.SCREWS:
            with self.subTest((x, y)):
                self.assertGreaterEqual(x - 1.9, P.to_device(4.15, 0)[0])
                self.assertGreaterEqual(math.dist((x, y), P.EYELET), 2.0 + 1.5 + 1.6)

    def test_screw_pattern_is_symmetric_top_to_bottom(self):
        self.assertEqual(set(P.SCREWS), {(x, -y) for x, y in P.SCREWS})

    def test_outline_limits(self):
        self.assertLessEqual(2 * P.LARGE.a, 67)
        self.assertLessEqual(2 * P.LARGE.b, 52)
        self.assertLessEqual(P.LARGE.n, 3.2)

    def test_eyelet_outside_seal_inside_outline(self):
        self.assertGreaterEqual(O.board_gap(*P.EYELET), 0.5 + 1.2 + 2.5 + 1.6 + 1.5)
        self.assertGreaterEqual(O.screw_room(P.LARGE, *P.EYELET), 1.5 + 1.6)


if __name__ == "__main__":
    unittest.main()
