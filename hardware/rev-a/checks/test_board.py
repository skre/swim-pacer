# SPDX-FileCopyrightText: 2026 Stefan Kremer
# SPDX-License-Identifier: CERN-OHL-S-2.0
import unittest, pathlib
from kicad_env import pcbnew, load_board  # quiet import: SWIG deprecation warning, wxApp assert
B = load_board(pathlib.Path(__file__).parent.parent / "swim-pacer-rev-a.kicad_pcb")
mm = pcbnew.ToMM
def fp(ref): return B.FindFootprintByReference(ref)
def pos(ref): p = fp(ref).GetPosition(); return mm(p.x), mm(p.y)
def front(ref): return fp(ref).GetLayer() == pcbnew.F_Cu
def area(name): return next(z for z in B.Zones() if z.GetIsRuleArea() and z.GetZoneName() == name)

class Board(unittest.TestCase):
    def test_outline(self):
        # bbox of the Edge.Cuts shapes; BOARD.GetBoardEdgesBoundingBox() segfaults now and
        # then in KiCad 10 when other test modules ran first in the same process
        xs, ys = [], []
        for d in B.GetDrawings():
            if d.GetLayer() == pcbnew.Edge_Cuts:
                b = d.GetBoundingBox()
                xs += [b.GetLeft(), b.GetRight()]; ys += [b.GetTop(), b.GetBottom()]
        self.assertAlmostEqual(44.0, mm(max(xs) - min(xs)), delta=0.2)
        self.assertAlmostEqual(30.0, mm(max(ys) - min(ys)), delta=0.2)
        self.assertAlmostEqual(0.8, mm(B.GetDesignSettings().GetBoardThickness()), delta=0.01)
        self.assertIn(B.GetCopperLayerCount(), (2, 4))
    def test_sides(self):
        for ref in ("U1", "J1", "SW1", "SW2", "SW3", "D1"):
            self.assertTrue(front(ref), ref)
        for ref in ("U2", "U3", "U4", "U5", "U6", "U7", "J2", "J3", "J4", "J5", "J6", "J7"):
            self.assertFalse(front(ref), ref)
    def test_button_row(self):
        (x1, y1), (x2, y2), (x3, y3) = pos("SW1"), pos("SW2"), pos("SW3")
        self.assertAlmostEqual(12.0, x2 - x1, delta=0.5)   # LEFT, MID, RIGHT left to right
        self.assertAlmostEqual(12.0, x3 - x2, delta=0.5)
        self.assertAlmostEqual(y1, y2, delta=0.1); self.assertAlmostEqual(y2, y3, delta=0.1)
        self.assertGreater(y2, pos("J1")[1], "button row sits below the display connector")
    def test_mounting_holes(self):
        holes = [f for f in B.GetFootprints() if f.GetReference().startswith("H")]
        self.assertGreaterEqual(len(holes), 3)
    def test_keepouts_exist(self):
        self.assertTrue(area("ANT_KEEPOUT").GetDoNotAllowTracks())
        self.assertTrue(area("ANT_KEEPOUT").GetDoNotAllowZoneFills())
        self.assertIsNotNone(area("BATTERY_AREA"))
    def test_wire_pads_are_coarse(self):
        for ref in ("J4", "J5", "J6", "J7"):
            for pad in fp(ref).Pads():
                w, h = sorted((mm(pad.GetSize().x), mm(pad.GetSize().y)))
                self.assertGreaterEqual(w, 2.0, ref); self.assertGreaterEqual(h, 3.0, ref)
    def test_imu_away_from_motor_pads(self):
        (ax, ay), (bx, by) = pos("U2"), pos("J5")
        self.assertGreaterEqual(((ax - bx) ** 2 + (ay - by) ** 2) ** 0.5, 10.0)
    def test_imu_axis_marked(self):
        texts = [d.GetText() for d in B.GetDrawings() if hasattr(d, "GetText")]
        self.assertIn("+X", texts)


class Routed(unittest.TestCase):
    """Task 7 (brief's three tests, adapted to the 4-layer rulings 2 and 4)."""

    def test_no_copper_in_antenna_keepout(self):
        # Raytac MDBT50Q spec p.11: no copper of any kind in the antenna band on any layer
        ko = area("ANT_KEEPOUT").Outline()
        def hits(poly):
            p = pcbnew.SHAPE_POLY_SET(poly)
            p.BooleanIntersection(ko)
            return p.OutlineCount() > 0 and p.Area() > 0
        for t in B.GetTracks():
            for ly in t.GetLayerSet().CuStack():
                poly = pcbnew.SHAPE_POLY_SET()
                t.TransformShapeToPolygon(poly, ly, 0, pcbnew.FromMM(0.005), pcbnew.ERROR_INSIDE)
                self.assertFalse(hits(poly), f"{t.GetClass()} {t.GetNetname()} at {mm(t.GetPosition().x)}")
        for z in B.Zones():
            if z.GetIsRuleArea():
                continue
            for ly in z.GetLayerSet().CuStack():
                self.assertFalse(hits(z.GetFilledPolysList(ly)), f"zone {z.GetZoneName()} on {B.GetLayerName(ly)}")
        for f in B.GetFootprints():
            if f.GetReference() == "U1":
                continue
            for p in f.Pads():
                if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                    continue
                poly = pcbnew.SHAPE_POLY_SET()
                p.TransformShapeToPolygon(poly, p.GetPrincipalLayer(), 0, pcbnew.FromMM(0.005), pcbnew.ERROR_INSIDE)
                self.assertFalse(hits(poly), f"{f.GetReference()} pad {p.GetNumber()}")

    def test_power_track_widths(self):
        # >= 0.4 mm on the power and Qi nets, except neck-downs into fine-pitch pads
        # (routing.NECK_PARTS): <= 1.0 mm per pad, >= 0.2 mm or the pad's width
        import routing
        bad = routing.width_violations(B, routing.WIDE_NETS, 0.4)
        self.assertEqual([], bad)

    def test_everything_connected(self):
        B.BuildConnectivity()
        self.assertEqual(0, B.GetConnectivity().GetUnconnectedCount(True))
