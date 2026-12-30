# SPDX-FileCopyrightText: 2026 Stefan Kremer
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Task 7 routing checks (controller rulings 1-17 of the Task 7 dispatch).

Run from hardware/rev-a with KiCad's Python:
    $KIPY -W error -m unittest discover -s checks -p "test_*.py" -v
"""
import json
import math
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

from kicad_env import pcbnew
import routing as R

HERE = pathlib.Path(__file__).resolve().parent
PROJECT = HERE.parent
sys.path.insert(0, str(PROJECT / "scripts"))
import geometry as G  # noqa: E402

BOARD = PROJECT / "swim-pacer-rev-a.kicad_pcb"
B = pcbnew.LoadBoard(str(BOARD))
KCLI = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
mm = pcbnew.ToMM
CU = (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu)
VIAS = [t for t in B.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]
# Thermal-pad via exception (ruling 5): none used; U3's exposed pad reaches GND through
# its own corner tabs and vias just outside the package (README, "Routing").
THERMAL_VIA_PADS = set()


def local(p):
    return mm(p.x) - G.ORIGIN[0], mm(p.y) - G.ORIGIN[1]


def area(name):
    return next(z for z in B.Zones() if z.GetIsRuleArea() and z.GetZoneName() == name)


def poly_of(item, layer, grow=0):
    p = pcbnew.SHAPE_POLY_SET()
    item.TransformShapeToPolygon(p, layer, pcbnew.FromMM(grow), pcbnew.FromMM(0.002), pcbnew.ERROR_INSIDE)
    return p


def overlap(a, b):
    p = pcbnew.SHAPE_POLY_SET(a)
    p.BooleanIntersection(b)
    return p.OutlineCount() > 0 and p.Area() > 0


def smd_pads():
    for f in B.GetFootprints():
        for p in f.Pads():
            if p.GetAttribute() in (pcbnew.PAD_ATTRIB_SMD, pcbnew.PAD_ATTRIB_CONN):
                yield f, p


class Vias(unittest.TestCase):
    def test_through_tented_sizes(self):
        ds = B.GetDesignSettings()
        self.assertTrue(ds.m_TentViasFront and ds.m_TentViasBack, "board setup: tent vias")
        self.assertTrue(VIAS)
        for v in VIAS:
            self.assertEqual(pcbnew.VIATYPE_THROUGH, v.GetViaType())
            for mode in (v.GetFrontTentingMode(), v.GetBackTentingMode()):
                self.assertIn(mode, (pcbnew.TENTING_MODE_TENTED, pcbnew.TENTING_MODE_FROM_BOARD))
            size = (round(mm(v.GetWidth(pcbnew.F_Cu)), 3), round(mm(v.GetDrillValue()), 3))
            self.assertIn(size, ((0.45, 0.3), (0.6, 0.3)), f"{v.GetNetname()} at {local(v.GetPosition())}")

    def test_no_via_in_smd_pad(self):
        pads = list(smd_pads())
        for v in VIAS:
            c = local(v.GetPosition())
            for f, p in pads:
                if (f.GetReference(), p.GetNumber()) in THERMAL_VIA_PADS:
                    continue
                ly = p.GetPrincipalLayer()
                if overlap(poly_of(v, ly), poly_of(p, ly)):
                    self.fail(f"via {v.GetNetname()} at {c} in {f.GetReference()} pad {p.GetNumber()}")

    def test_nothing_in_flex_finger_zone(self):
        z = area("J1_FLEX").Outline()
        for v in VIAS:
            self.assertFalse(overlap(poly_of(v, pcbnew.F_Cu), z), f"via at {local(v.GetPosition())}")
        for f, p in smd_pads():
            if p.IsOnLayer(pcbnew.F_Cu):
                self.assertFalse(overlap(poly_of(p, pcbnew.F_Cu), z), f.GetReference())

    def test_stitching_vias_at_module_corners(self):
        # Raytac p.12: GND vias around the module's four corners (VIA_SPOTS), and along the band
        gnd = [local(v.GetPosition()) for v in VIAS if v.GetNetname() == "GND"]
        for x, y, r in G.VIA_SPOTS:
            self.assertTrue(any(math.dist((x, y), c) < 0.05 for c in gnd), f"no GND via at ({x}, {y})")
        band = [c for c in gnd if G.ANT_KEEPOUT[2] < c[0] < G.ANT_KEEPOUT[2] + 1.5]
        self.assertGreaterEqual(len(band), 4, "GND vias along the antenna band edge")


class Planes(unittest.TestCase):
    def test_in1_only_gnd(self):
        for t in B.GetTracks():
            if t.Type() != pcbnew.PCB_VIA_T:
                self.assertFalse(t.GetLayer() == pcbnew.In1_Cu and t.GetNetname() != "GND", t.GetNetname())
        for z in B.Zones():
            if not z.GetIsRuleArea() and z.IsOnLayer(pcbnew.In1_Cu):
                self.assertEqual("GND", z.GetNetname())

    def test_gnd_plane_one_piece(self):
        zs = [z for z in B.Zones() if not z.GetIsRuleArea() and z.IsOnLayer(pcbnew.In1_Cu)]
        self.assertEqual(1, len(zs))
        fill = zs[0].GetFilledPolysList(pcbnew.In1_Cu)
        self.assertEqual(1, fill.OutlineCount(), "In1.Cu GND is one connected polygon")
        # covers the board except the antenna band, holes and via antipads
        board_area = 44.0 * 30.0 - (4 - math.pi) * 6.0 ** 2 - G.ANT_KEEPOUT[2] * 30.0
        self.assertGreater(mm(mm(fill.Area())), 0.85 * board_area)

    def test_zone_fills_current(self):
        zones = [z for z in B.Zones() if not z.GetIsRuleArea()]
        before = {(z.GetZoneName(), l): round(mm(mm(z.GetFilledPolysList(l).Area())), 3)
                  for z in zones for l in z.GetLayerSet().CuStack()}
        board = pcbnew.LoadBoard(str(BOARD))
        zs = [z for z in board.Zones() if not z.GetIsRuleArea()]
        pcbnew.ZONE_FILLER(board).Fill(zs)
        after = {(z.GetZoneName(), l): round(mm(mm(z.GetFilledPolysList(l).Area())), 3)
                 for z in zs for l in z.GetLayerSet().CuStack()}
        self.assertEqual(before, after)


class CriticalNets(unittest.TestCase):
    def test_qspi(self):
        # ruling 8: <= 15 mm, spread <= 5 mm, <= 2 vias per line, pull-up stubs <= 3 mm
        lines = {"QSPI_CS": ("41", "1"), "QSPI_CLK": ("42", "6"), "QSPI_IO0": ("43", "5"),
                 "QSPI_IO1": ("45", "2"), "QSPI_IO2": ("46", "3"), "QSPI_IO3": ("47", "7")}
        lengths = {}
        for net, (a, b) in lines.items():
            L = R.path_length(B, net, R.pad_of(B, "U1", a), R.pad_of(B, "U7", b))
            self.assertIsNotNone(L, net)
            self.assertLessEqual(L, 15.0, net)
            self.assertLessEqual(len(R.vias_of(B, net)), 2, net)
            self.assertLessEqual(R.net_length(B, net) - L, 3.0, f"{net} stub")
            lengths[net] = L
        self.assertLessEqual(max(lengths.values()) - min(lengths.values()), 5.0, lengths)

    def test_crystal(self):
        # ruling 6: XL1/XL2 short and equal within 1 mm
        l1 = R.path_length(B, "XL1", R.pad_of(B, "U1", "17"), R.pad_of(B, "Y1", "1"))
        l2 = R.path_length(B, "XL2", R.pad_of(B, "U1", "18"), R.pad_of(B, "Y1", "2"))
        self.assertIsNotNone(l1); self.assertIsNotNone(l2)
        self.assertLessEqual(abs(l1 - l2), 1.0, (l1, l2))
        self.assertLessEqual(max(l1, l2), 8.0, (l1, l2))

    def test_v3v0_width(self):
        # ruling 4: V3V0 distribution >= 0.25 mm, fan-outs (<= 1 mm into a pad) >= 0.15 mm
        bad = R.width_violations(B, ("V3V0",), R.V3V0_MIN, neck_parts=None, neck_min=R.FANOUT_MIN)
        self.assertEqual([], bad)

    def test_imu_free_underneath(self):
        # ruling 7 (BMI270 handling/soldering notes): nothing foreign under the package
        u2 = B.FindFootprintByReference("U2")
        cy = u2.GetCourtyard(pcbnew.B_CrtYd)
        own = {p.GetNetname() for p in u2.Pads()}
        for v in VIAS:
            self.assertFalse(overlap(poly_of(v, pcbnew.B_Cu), cy), f"via {v.GetNetname()} under U2")
        for t in B.GetTracks():
            if t.Type() != pcbnew.PCB_VIA_T and t.GetLayer() == pcbnew.B_Cu and t.GetNetname() not in own:
                self.assertFalse(overlap(poly_of(t, pcbnew.B_Cu), cy), f"{t.GetNetname()} under U2")

    def test_qi_ac_away_from_sensitive(self):
        # ruling 5: AC nodes >= 5 mm from Y1's traces, U2 and VBAT_SENSE
        ac = [t for t in R.tracks_of(B, ("QI_AC1", "QI_AC2", "QI_COIL"))]
        far = R.tracks_of(B, ("XL1", "XL2", "VBAT_SENSE"))
        for a in ac:
            for b in far:
                pa, pb = poly_of(a, a.GetLayer()), poly_of(b, b.GetLayer(), 5.0)
                self.assertFalse(overlap(pa, pb), f"{a.GetNetname()} near {b.GetNetname()}")
        u2 = local(B.FindFootprintByReference("U2").GetPosition())
        for a in ac:
            for p in (local(a.GetStart()), local(a.GetEnd())):
                self.assertGreaterEqual(math.dist(p, u2), 5.0)


class Limits(unittest.TestCase):
    def test_min_width_and_rules(self):
        for t in B.GetTracks():
            if t.Type() == pcbnew.PCB_VIA_T:
                self.assertGreaterEqual(mm(t.GetWidth(pcbnew.F_Cu)) + 1e-6, G.RULES["min_via_diameter"])
                self.assertGreaterEqual(mm(t.GetDrillValue()) + 1e-6, G.RULES["min_drill"])
            else:
                self.assertGreaterEqual(mm(t.GetWidth()) + 1e-6, G.RULES["min_track"], t.GetNetname())
        pro = json.loads((PROJECT / "swim-pacer-rev-a.kicad_pro").read_text())
        rules = pro["board"]["design_settings"]["rules"]
        self.assertGreaterEqual(rules["min_clearance"], G.RULES["min_clearance"])
        self.assertGreaterEqual(rules["min_track_width"], G.RULES["min_track"])


class Reproducible(unittest.TestCase):
    def test_route_script_regenerates_board(self):
        # strip the copy to the build_board.py state, run route_board.py, compare geometry
        # (every board load in its own process, see routing.py)
        d = pathlib.Path(tempfile.mkdtemp())
        for ext in (".kicad_pcb", ".kicad_pro", ".kicad_dru"):
            shutil.copy(BOARD.with_suffix(ext), d / BOARD.with_suffix(ext).name)
        copy = d / BOARD.name
        helper = [sys.executable, str(HERE / "routing.py")]
        res = subprocess.run(helper + ["strip", str(copy)], capture_output=True, text=True)
        self.assertEqual(0, res.returncode, res.stderr)
        res = subprocess.run([sys.executable, str(PROJECT / "scripts" / "route_board.py"), str(copy)],
                             capture_output=True, text=True)
        self.assertEqual(0, res.returncode, res.stdout + res.stderr)
        geo = []
        for path in (BOARD, copy):
            res = subprocess.run(helper + ["geometry", str(path)], capture_output=True, text=True)
            self.assertEqual(0, res.returncode, res.stderr)
            geo.append(json.loads(res.stdout.strip().splitlines()[-1]))
        self.assertEqual(geo[0], geo[1])


if __name__ == "__main__":
    unittest.main()
