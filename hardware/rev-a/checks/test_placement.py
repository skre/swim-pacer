# SPDX-FileCopyrightText: 2026 Stefan Kremer
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Task 6 placement checks beyond the brief's test_board.py.

Run from hardware/rev-a with KiCad's Python:
    $KIPY -W error -m unittest discover -s checks -p "test_*.py" -v
"""
import json
import math
import pathlib
import subprocess
import sys
import unittest
import warnings

with warnings.catch_warnings():  # KiCad 10 warns that the SWIG API is deprecated
    warnings.simplefilter("ignore", DeprecationWarning)
    import pcbnew

import netlist

HERE = pathlib.Path(__file__).resolve().parent
PROJECT = HERE.parent
sys.path.insert(0, str(PROJECT / "scripts"))
import geometry as G  # noqa: E402

B = pcbnew.LoadBoard(str(PROJECT / "swim-pacer-rev-a.kicad_pcb"))
KCLI = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
mm = pcbnew.ToMM


def fp(ref):
    return B.FindFootprintByReference(ref)


def local(p):
    return mm(p.x) - G.ORIGIN[0], mm(p.y) - G.ORIGIN[1]


def pad(ref, num):
    return local(next(p for p in fp(ref).Pads() if p.GetNumber() == num).GetPosition())


def courtyard(ref):
    f = fp(ref)
    return f.GetCourtyard(pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd)


def box(ref):
    b = courtyard(ref).BBox()
    return (*local(pcbnew.VECTOR2I(b.GetLeft(), b.GetTop())), *local(pcbnew.VECTOR2I(b.GetRight(), b.GetBottom())))


def area(name):
    return next(z for z in B.Zones() if z.GetIsRuleArea() and z.GetZoneName() == name)


def intersects(poly, zone):
    p = pcbnew.SHAPE_POLY_SET(poly)
    p.BooleanIntersection(zone.Outline())
    return p.OutlineCount() > 0


def rect_hit(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def circle_hits_box(c, r, b):
    x = min(max(c[0], b[0]), b[2])
    y = min(max(c[1], b[1]), b[3])
    return math.hypot(x - c[0], y - c[1]) < r


def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def centre(ref):
    return local(fp(ref).GetPosition())


PARTS = sorted(f.GetReference() for f in B.GetFootprints() if not f.IsBoardOnly())
BACK = [r for r in PARTS if fp(r).IsFlipped()]

# Maximum component heights (mm) of every back-side part. From parts.md ("Height"
# lines, datasheet pages cited there) where it gives one; 0402/0603 passives by
# package: 0603 MLCC 0.80 +0.15/-0.20 per parts.md (C33/C34, Samsung), 0402 MLCC
# 0.50 +-0.05 and 0402 thick-film resistor 0.35 +-0.05 (EIA 0402 class).
HEIGHT = {
    "U2": 0.87, "U3": 1.0, "U4": 0.5, "U5": 0.4, "U6": 0.6, "U7": 0.80, "U8": 0.5,
    "Y1": 0.6, "D2": 0.50, "D4": 0.90, "Q1": 0.50, "Q2": 0.50, "Q3": 0.50,
    "J2": 2.95, "J3": 0.0, "J4": 0.0, "J5": 0.0, "J6": 0.0, "J7": 0.0,
    "TP1": 0.0, "TP2": 0.0, "TP3": 0.0, "TP4": 0.0, "TP5": 0.0,
}
PKG_HEIGHT = {"C_0603_1608Metric": 0.95, "C_0402_1005Metric": 0.55, "R_0402_1005Metric": 0.40}


def height(ref):
    if ref in HEIGHT:
        return HEIGHT[ref]
    return PKG_HEIGHT[str(fp(ref).GetFPID().GetLibItemName())]


class Flags(unittest.TestCase):
    def test_flags_match_schematic(self):
        for ref in netlist.components():
            a, f = netlist.attributes(ref), fp(ref)
            self.assertEqual("dnp" in a, f.IsDNP(), ref)
            self.assertEqual("exclude_from_bom" in a, f.IsExcludedFromBOM(), ref)
            self.assertEqual("exclude_from_pos_files" in a, f.IsExcludedFromPosFiles(), ref)

    def test_required_flags(self):
        dnp = {r for r in PARTS if fp(r).IsDNP()}
        self.assertEqual({"C3", "C5", "R3", "R5"}, dnp)
        for ref in ["J3", "J4", "J5", "J6", "J7", "TP1", "TP2", "TP3", "TP4", "TP5"] + list(G.HOLES):
            self.assertTrue(fp(ref).IsExcludedFromBOM(), ref)
            self.assertTrue(fp(ref).IsExcludedFromPosFiles(), ref)


class Parity(unittest.TestCase):
    def test_same_parts(self):
        self.assertEqual(netlist.components(), set(PARTS))
        board_only = {f.GetReference() for f in B.GetFootprints() if f.IsBoardOnly()}
        self.assertEqual(set(G.HOLES), board_only, "only the mounting holes are board-only")

    def test_same_footprints(self):
        for ref in PARTS:
            lib = fp(ref).GetFPID()
            self.assertEqual(netlist.fields(ref)["Footprint"],
                             f"{lib.GetLibNickname()}:{lib.GetLibItemName()}", ref)

    def test_same_pad_nets(self):
        for ref in PARTS:
            for p in fp(ref).Pads():
                if not p.GetNumber():
                    continue          # paste-only apertures
                want = netlist.net_of(ref, p.GetNumber())
                got = netlist.normalise(p.GetNetname()) or None
                self.assertEqual(want, got, f"{ref} pad {p.GetNumber()}")


class Setup(unittest.TestCase):
    def test_layers_and_thickness(self):
        self.assertEqual(2, B.GetCopperLayerCount())
        self.assertAlmostEqual(0.8, mm(B.GetDesignSettings().GetBoardThickness()), delta=0.001)

    def test_netclasses_in_project(self):
        pro = json.loads((PROJECT / "swim-pacer-rev-a.kicad_pro").read_text())
        pats = {p["pattern"]: p["netclass"] for p in pro["net_settings"]["netclass_patterns"]}
        for net, cls in (("/power/VBAT", "Power"), ("/power/VQI_5V", "Power"), ("/mcu/V3V0", "Power"),
                         ("GND", "Power"), ("/feedback/MOTOR_N", "Power"), ("/power/QI_AC1", "QiAC"),
                         ("/power/QI_AC2", "QiAC"), ("/power/QI_COIL", "QiAC")):
            import fnmatch
            hits = {c for p, c in pats.items() if fnmatch.fnmatchcase(net, p)}
            self.assertEqual({cls}, hits, net)
        widths = {c["name"]: c["track_width"] for c in pro["net_settings"]["classes"]}
        self.assertGreaterEqual(widths["Power"], 0.3)
        self.assertGreaterEqual(widths["QiAC"], 0.4)
        rules = pro["board"]["design_settings"]["rules"]
        self.assertGreaterEqual(rules["min_track_width"], 0.10)     # JLCPCB 2-layer minimum
        self.assertGreaterEqual(rules["min_clearance"], 0.10)
        self.assertGreaterEqual(rules["min_copper_edge_clearance"], 0.20)


class Front(unittest.TestCase):
    def test_j1_orientation(self):
        f = fp("J1")
        self.assertFalse(f.IsFlipped())
        self.assertAlmostEqual(0.0, f.GetOrientationDegrees() % 360, delta=0.01)
        self.assertGreater(pad("J1", "1")[0], pad("J1", "30")[0], "pad 1 at the higher X")
        mp = [local(p.GetPosition()) for p in f.Pads() if p.GetNumber() == "MP"]
        self.assertEqual(2, len(mp))
        self.assertTrue(all(y > pad("J1", "1")[1] for _, y in mp), "fixing pads (opening) at the higher Y")

    def test_button_order_and_clearance(self):
        xs = [centre(r)[0] for r in ("SW1", "SW2", "SW3")]
        self.assertEqual(xs, sorted(xs))
        for ref, net in (("SW1", "BTN_LEFT"), ("SW2", "BTN_MID"), ("SW3", "BTN_RIGHT")):
            self.assertEqual(net, netlist.net_of(ref, "1"))
            b = box(ref)
            self.assertFalse(rect_hit(b, G.PANEL), f"{ref} courtyard under the panel")
            for h, c in G.HOLES.items():
                self.assertFalse(circle_hits_box(c, G.HOLE_HEAD_KEEPOUT_R, b), f"{ref} vs {h}")
            self.assertLess(b[2], G.ANT_KEEPOUT[0], f"{ref} in the antenna keep-out")

    def test_panel_clear_of_antenna_and_holes(self):
        self.assertLess(G.PANEL[2], G.ANT_KEEPOUT[0])
        for h, c in G.HOLES.items():
            self.assertFalse(circle_hits_box(c, G.HOLE_HEAD_KEEPOUT_R, G.PANEL), h)
        u1 = box("U1")
        self.assertLessEqual(G.PANEL[2], u1[0] + 0.5, "panel does not cover U1's body")

    def test_fit_model(self):
        res = subprocess.run([sys.executable, str(HERE / "fit_model.py")], capture_output=True, text=True)
        self.assertEqual(0, res.returncode, res.stdout + res.stderr)
        self.assertNotIn("FAIL", res.stdout)


class Antenna(unittest.TestCase):
    def test_u1_at_edge_antenna_outward(self):
        f = fp("U1")
        self.assertFalse(f.IsFlipped())
        # the footprint's own antenna keep-out zone marks the antenna end
        zones = [z for z in f.Zones()]
        self.assertTrue(zones)
        zx = mm(zones[0].GetBoundingBox().GetCenter().x) - G.ORIGIN[0]
        self.assertGreater(zx, centre("U1")[0], "antenna end points to +X")
        self.assertLessEqual(G.BOARD_W - G.U1_END_X, 0.5, "module end at the board edge")

    def test_keepout_geometry(self):
        z = area("ANT_KEEPOUT")
        self.assertTrue(z.IsOnLayer(pcbnew.F_Cu) and z.IsOnLayer(pcbnew.B_Cu))
        for get in (z.GetDoNotAllowTracks, z.GetDoNotAllowVias, z.GetDoNotAllowPads, z.GetDoNotAllowZoneFills):
            self.assertTrue(get())
        bb = z.GetBoundingBox()
        x0 = mm(bb.GetLeft()) - G.ORIGIN[0]
        self.assertLessEqual(x0, G.U1_END_X - 3.8 + 1e-6, "Raytac: 3.8 mm from the module end")
        self.assertLessEqual(mm(bb.GetTop()) - G.ORIGIN[1], 0)
        self.assertGreaterEqual(mm(bb.GetBottom()) - G.ORIGIN[1], G.BOARD_H, "full board width")

    def test_nothing_else_under_the_antenna(self):
        z = area("ANT_KEEPOUT")
        for ref in PARTS:
            if ref != "U1":
                self.assertFalse(intersects(courtyard(ref), z), ref)
        self.assertFalse(intersects(area("BATTERY_AREA").Outline(), z))


class Back(unittest.TestCase):
    def test_sides(self):
        front = {"U1", "J1", "SW1", "SW2", "SW3", "D1", "R23"}
        self.assertEqual(front, {r for r in PARTS if not fp(r).IsFlipped()})

    def test_battery_area(self):
        ba = area("BATTERY_AREA")
        self.assertTrue(ba.IsOnLayer(pcbnew.B_Cu))
        bb = ba.GetBoundingBox()
        self.assertEqual(sorted((27.0, 22.0)), sorted((round(mm(bb.GetWidth()), 2), round(mm(bb.GetHeight()), 2))))
        for ref in ("J2", "J3", "J4", "J5", "J6", "J7"):
            self.assertFalse(intersects(courtyard(ref), ba), f"{ref} (connector) in the battery area")
        for h, c in G.HOLES.items():
            self.assertFalse(circle_hits_box(c, G.BOSS_R, G.BATTERY_AREA), f"boss {h}")

    def test_back_heights(self):
        for ref in BACK:
            if ref == "J2":
                continue
            self.assertLessEqual(height(ref), 1.0, ref)

    def test_bosses_free(self):
        for ref in BACK:
            for h, c in G.HOLES.items():
                self.assertFalse(circle_hits_box(c, G.BOSS_R, box(ref)), f"{ref} on boss {h}")

    def test_wire_pads_at_edge_wires_outward(self):
        for ref in ("J4", "J5", "J6", "J7"):
            b = box(ref)
            gaps = {"left": b[0], "top": b[1], "right": G.BOARD_W - b[2], "bottom": G.BOARD_H - b[3]}
            edge, gap = min(gaps.items(), key=lambda kv: kv[1])
            self.assertLess(gap, 0.5, f"{ref} at the {edge} edge")
            for p in fp(ref).Pads():
                s = p.GetBoundingBox()
                w, h = mm(s.GetWidth()), mm(s.GetHeight())
                along_x = w > h
                self.assertEqual(edge in ("left", "right"), along_x, f"{ref}: pad's long side runs to the edge")

    def test_groups(self):
        self.assertLess(dist(centre("J4"), centre("U3")), 9.0)
        for ref in ("J2", "J7", "U5"):   # J7 sits left of J2's plug path: 14 mm from U4
            self.assertLess(dist(centre(ref), centre("U4")), 15.0, ref)
        for ref in ("J5", "J6"):
            self.assertGreaterEqual(dist(centre(ref), centre("U2")), 10.0, ref)
            self.assertGreaterEqual(G.ANT_KEEPOUT[0] - box(ref)[2], 10.0, f"{ref} near the antenna")
        for ref in ("C1", "C2", "C3", "C4", "C5"):          # tuning capacitors between J4 and U3
            self.assertLess(min(dist(centre(ref), centre("J4")), dist(centre(ref), pad("U3", "2"))), 6.5, ref)
        for ref in ("C6", "C7", "C8", "C9", "C10", "C11", "C12", "C13", "C14", "C15", "C16"):
            self.assertLess(dist(centre(ref), centre("U3")), 6.0, ref)
        for ref in ("Y1", "C22", "C23"):
            self.assertLess(dist(centre(ref), pad("U1", "17")), 3.5, ref)
        # Qi AC nodes away from the antenna, the crystal and the IMU
        ac = [pad(r, n) for r, n in (("U3", "2"), ("U3", "19"), ("J4", "1"), ("J4", "2"))]
        for p in ac:
            self.assertGreater(G.ANT_KEEPOUT[0] - p[0], 20.0)
            self.assertGreater(dist(p, centre("Y1")), 15.0)
            self.assertGreater(dist(p, centre("U2")), 10.0)

    def test_imu_axis(self):
        sys.path.insert(0, str(PROJECT / "scripts"))
        import build_board
        c, ex, _ = build_board.imu_axes(B)
        self.assertGreater(abs(ex[0]), 0.99, "+X along the long edge")
        self.assertLess(dist(c, (G.BOARD_W / 2, G.BOARD_H / 2)), 5.0, "near the board centre")
        t = [d for d in B.GetDrawings() if hasattr(d, "GetText") and d.GetText() == "+X"]
        self.assertEqual(1, len(t))
        self.assertTrue(t[0].IsOnLayer(pcbnew.B_SilkS))
        tp = local(t[0].GetPosition())
        self.assertGreater((tp[0] - c[0]) * ex[0] + (tp[1] - c[1]) * ex[1], 0, "+X label on the +X side")
        self.assertLess(dist(tp, c), 7.0)


class Holes(unittest.TestCase):
    def test_holes(self):
        self.assertGreaterEqual(len(G.HOLES), 3)
        for ref, c in G.HOLES.items():
            f = fp(ref)
            self.assertTrue(f.IsBoardOnly() and f.IsExcludedFromBOM() and f.IsExcludedFromPosFiles(), ref)
            (p,) = list(f.Pads())
            self.assertEqual(pcbnew.PAD_ATTRIB_NPTH, p.GetAttribute())
            self.assertAlmostEqual(2.2, mm(p.GetDrillSize().x), delta=0.01)
            self.assertAlmostEqual(0, dist(local(p.GetPosition()), c), delta=0.01)
            for name, ly in ((f"{ref}_HEAD", pcbnew.F_Cu), (f"{ref}_HEAD", pcbnew.B_Cu)):
                z = area(name)
                self.assertTrue(z.IsOnLayer(ly) and z.GetDoNotAllowTracks() and z.GetDoNotAllowZoneFills())


class Silkscreen(unittest.TestCase):
    def test_marking_and_labels(self):
        texts = {(d.GetText(), d.GetLayer()) for d in B.GetDrawings() if hasattr(d, "GetText")}
        F, Bk = pcbnew.F_SilkS, pcbnew.B_SilkS
        for s in ("SWIM PACER", "Rev A  2026-12-30", "CERN-OHL-S-2.0"):
            self.assertIn((s, F), texts)
        for s in ("VBAT", "+", "-", "COIL", "MOTOR", "PIEZO", "NTC", "+X"):
            self.assertIn((s, Bk), texts)


class Drc(unittest.TestCase):
    def test_only_unconnected_items(self):
        out = PROJECT / "build" / "drc-placement.json"
        out.parent.mkdir(exist_ok=True)
        res = subprocess.run([KCLI, "pcb", "drc", "--severity-all", "--schematic-parity", "--format", "json",
                              "-o", str(out), str(PROJECT / "swim-pacer-rev-a.kicad_pcb")],
                             capture_output=True, text=True)
        self.assertEqual(0, res.returncode, res.stderr)
        rep = json.loads(out.read_text())
        self.assertEqual([], [(v["type"], v["description"]) for v in rep["violations"]])
        self.assertEqual([], rep["schematic_parity"])
        self.assertTrue(all(v["type"] == "unconnected_items" for v in rep["unconnected_items"]))


if __name__ == "__main__":
    unittest.main()
