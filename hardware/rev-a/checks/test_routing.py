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

from kicad_env import pcbnew, load_board
import routing as R

HERE = pathlib.Path(__file__).resolve().parent
PROJECT = HERE.parent
sys.path.insert(0, str(PROJECT / "scripts"))
import geometry as G  # noqa: E402

BOARD = PROJECT / "swim-pacer-rev-a.kicad_pcb"
B = load_board(BOARD)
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


def area_poly(points):
    """SHAPE_POLY_SET from board-local points."""
    p = pcbnew.SHAPE_POLY_SET()
    p.NewOutline()
    for x, y in points:
        p.Append(pcbnew.FromMM(x + G.ORIGIN[0]), pcbnew.FromMM(y + G.ORIGIN[1]))
    return p


def rect_poly(x0, y0, x1, y1):
    return area_poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])


def inter_area(a, b):
    """Area (mm^2) of the intersection of two polygon sets."""
    p = pcbnew.SHAPE_POLY_SET(a)
    p.BooleanIntersection(b)
    return mm(mm(p.Area())) if p.OutlineCount() else 0.0


def copper_items(layers=CU):
    """(net, layer, polygon, kind, item) of every track, via and pad copper on the given layers."""
    out = []
    for t in B.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T:
            for ly in layers:
                out.append((R.short(t.GetNetname()), ly, poly_of(t, ly), "via", t))
        elif t.GetLayer() in layers:
            out.append((R.short(t.GetNetname()), t.GetLayer(), poly_of(t, t.GetLayer()), "track", t))
    for f in B.GetFootprints():
        for p in f.Pads():
            for ly in layers:
                if p.IsOnLayer(ly) and p.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH:
                    out.append((R.short(p.GetNetname()), ly, poly_of(p, ly), "pad", p))
    return out


def fills(layers=CU):
    """(net, layer, filled polygon) of every pour on the given layers."""
    return [(R.short(z.GetNetname()), ly, z.GetFilledPolysList(ly))
            for z in B.Zones() if not z.GetIsRuleArea() for ly in z.GetLayerSet().CuStack() if ly in layers]


def board_outline():
    p = pcbnew.SHAPE_POLY_SET()
    B.GetBoardPolygonOutlines(p, True)
    return p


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
        # refill a copy (with its project and rules) in a temp folder, so the shared
        # board B keeps its committed fills (see kicad_env.load_board)
        with tempfile.TemporaryDirectory() as tmp:
            for suffix in (".kicad_pcb", ".kicad_pro", ".kicad_dru"):
                shutil.copy(BOARD.with_suffix(suffix), tmp)
            board = load_board(pathlib.Path(tmp) / BOARD.name)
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

    def test_crystal_clear(self):
        # review I2: no foreign copper (tracks, vias, non-GND pours) on any layer within
        # 0.5 mm (projected) of the XL1/XL2 tracks and vias, Y1's pads and C22/C23's XL pads
        xl = pcbnew.SHAPE_POLY_SET()
        for n, ly, poly, kind, item in copper_items():
            if n in ("XL1", "XL2") and (kind != "pad" or item.GetParentFootprint().GetReference() in ("Y1", "C22", "C23")):
                xl.BooleanAdd(poly)
        xl.Inflate(pcbnew.FromMM(G.XTAL_CLEAR - 0.001), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, pcbnew.FromMM(0.01))
        for n, ly, poly, kind, item in copper_items():
            if kind != "pad" and n not in ("XL1", "XL2", "GND"):
                self.assertFalse(overlap(xl, poly), f"{n} {kind} at {local(item.GetPosition())} near the crystal")
        for n, ly, poly in fills():
            if n not in ("XL1", "XL2", "GND"):
                self.assertFalse(overlap(xl, poly), f"{n} pour on {B.GetLayerName(ly)} near the crystal")

    def test_crystal_gnd_on_in2(self):
        # review I2: GND under the crystal on In2 as well as In1
        gnd = pcbnew.SHAPE_POLY_SET()
        for n, ly, poly in fills((pcbnew.In2_Cu,)):
            if n == "GND":
                gnd.BooleanAdd(poly)
        for ref in ("Y1", "C22", "C23"):
            for p in B.FindFootprintByReference(ref).Pads():
                if R.short(p.GetNetname()) in ("XL1", "XL2"):
                    pp = poly_of(p, pcbnew.B_Cu)
                    self.assertGreater(inter_area(pp, gnd), 0.9 * mm(mm(pp.Area())), f"{ref}.{p.GetNumber()}")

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
        # review M3: In2 lies 0.1 mm under the B parts; no foreign track there either
        for t in B.GetTracks():
            if t.Type() != pcbnew.PCB_VIA_T and t.GetLayer() == pcbnew.In2_Cu and t.GetNetname() not in own:
                self.assertFalse(overlap(poly_of(t, pcbnew.In2_Cu), cy), f"{t.GetNetname()} on In2 under U2")

    def test_qi_ac_away_from_sensitive(self):
        # ruling 5: AC nodes >= 5 mm from Y1's traces, U2 and VBAT_SENSE (review M9: tracks,
        # vias, pads and pours of both sides, projected; U2 by its courtyard)
        items = copper_items()
        ac = [i for i in items if i[0] in ("QI_AC1", "QI_AC2", "QI_COIL")]
        far = [i for i in items if i[0] in ("XL1", "XL2", "VBAT_SENSE")]
        far += [(n, ly, poly, "fill", None) for n, ly, poly in fills() if n in ("XL1", "XL2", "VBAT_SENSE")]
        far.append(("U2", pcbnew.B_Cu, B.FindFootprintByReference("U2").GetCourtyard(pcbnew.B_CrtYd), "courtyard", None))
        ac_all = pcbnew.SHAPE_POLY_SET()
        for i in ac:
            ac_all.BooleanAdd(i[2])
        ac_all.Inflate(pcbnew.FromMM(5.0), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, pcbnew.FromMM(0.01))
        for n, ly, poly, kind, _ in far:
            self.assertFalse(overlap(ac_all, poly), f"Qi AC copper within 5 mm of {n} ({kind})")


def _block():
    return area_poly(G.QI_BLOCK)


class QiBlock(unittest.TestCase):
    """Review I1: the Qi switching block (TI SLUSB62D 11.1)."""

    def test_in2_and_back_hold_only_qi_copper(self):
        # In2 and B are the layers on the Qi side of the In1 plane: inside the block only
        # U3's nets, GND, and the pads of the parts there; the V3V0 pad of R7 (QI_PG pull-up)
        # may escape (<= 1.0 mm inside the block)
        blk = _block()
        escape = {}
        for n, ly, poly, kind, item in copper_items((pcbnew.In2_Cu, pcbnew.B_Cu)):
            if kind == "pad" or n in G.QI_NETS:
                continue
            a = inter_area(poly, blk)
            if a <= 0:
                continue
            if kind == "track" and n == "V3V0":
                escape[n] = escape.get(n, 0.0) + a / mm(item.GetWidth())
                continue
            self.fail(f"{n} {kind} on {B.GetLayerName(ly)} at {local(item.GetPosition())} in the Qi block")
        for n, L in escape.items():
            self.assertLessEqual(L, 1.0, f"{n} escape {L:.2f} mm inside the Qi block")
        for n, ly, poly in fills((pcbnew.In2_Cu, pcbnew.B_Cu)):
            if n != "GND":
                self.assertEqual(0.0, inter_area(poly, blk), f"{n} pour on {B.GetLayerName(ly)} in the Qi block")

    def test_in2_gnd_under_switching_copper(self):
        gnd = pcbnew.SHAPE_POLY_SET()
        for n, ly, poly in fills((pcbnew.In2_Cu,)):
            if n == "GND":
                gnd.BooleanAdd(poly)
        sw = pcbnew.SHAPE_POLY_SET()
        for n, ly, poly, kind, item in copper_items((pcbnew.B_Cu,)):
            if n in G.QI_SWITCHING and kind != "via":
                sw.BooleanAdd(poly)
        total = mm(mm(sw.Area()))
        self.assertGreater(inter_area(sw, gnd), 0.9 * total, "In2 GND under the AC/BOOT/COMM/CLAMP copper")

    def test_block_covers_switching_copper(self):
        # the block is the switching copper (In2/B) plus 1 mm, cut by the board edge
        out = pcbnew.SHAPE_POLY_SET()
        for n, ly, poly, kind, item in copper_items((pcbnew.In2_Cu, pcbnew.B_Cu)):
            if n in G.QI_SWITCHING:
                g = pcbnew.SHAPE_POLY_SET(poly)
                g.Inflate(pcbnew.FromMM(0.95), pcbnew.CORNER_STRATEGY_CHAMFER_ALL_CORNERS, pcbnew.FromMM(0.01))
                out.BooleanAdd(g)
        out.BooleanIntersection(board_outline())
        out.BooleanSubtract(_block())
        self.assertLess(mm(mm(out.Area())) if out.OutlineCount() else 0.0, 0.01)

    def test_in2_track_keepout(self):
        z = next((z for z in B.Zones() if z.GetIsRuleArea() and z.GetZoneName() == "RT_QI_IN2"), None)
        self.assertIsNotNone(z, "rule area RT_QI_IN2")
        self.assertTrue(z.GetDoNotAllowTracks())
        self.assertEqual([pcbnew.In2_Cu], list(z.GetLayerSet().CuStack()))
        self.assertGreater(inter_area(z.Outline(), _block()), 0.99 * mm(mm(_block().Area())))

    def test_qi_pg_leaves_by_the_shortest_path(self):
        # QI_PG enters the block only at U3 pin 7 and leaves it at once (pin to the block's
        # left edge 3.4 mm, to R7 on the way): <= 5.0 mm on In2/B inside, no via inside
        blk, L = _block(), 0.0
        for n, ly, poly, kind, item in copper_items((pcbnew.In2_Cu, pcbnew.B_Cu)):
            if n == "QI_PG" and kind == "track":
                L += inter_area(poly, blk) / mm(item.GetWidth())
            if n == "QI_PG" and kind == "via":
                self.assertEqual(0.0, inter_area(poly, blk), f"QI_PG via at {local(item.GetPosition())}")
        self.assertLessEqual(L, 5.0)

    def test_ntc_and_btn_right_far_from_switching(self):
        # >= 2 mm (projected) from AC/BOOT/COMM copper. Compared per side of the solid In1
        # plane (F vs F, In2/B vs In2/B; vias on both): copper on the other side is shielded
        groups = ((pcbnew.F_Cu,), (pcbnew.In2_Cu, pcbnew.B_Cu))
        for layers in groups:
            items = copper_items(layers)
            src = pcbnew.SHAPE_POLY_SET()
            for n, ly, poly, kind, item in items:
                if n in ("QI_AC1", "QI_AC2", "QI_BOOT1", "QI_BOOT2", "QI_COMM1", "QI_COMM2"):
                    src.BooleanAdd(poly)
            src.Inflate(pcbnew.FromMM(2.0 - 0.001), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, pcbnew.FromMM(0.01))
            for n, ly, poly, kind, item in items:
                if n in ("NTC", "BTN_RIGHT"):
                    self.assertFalse(overlap(src, poly),
                                     f"{n} {kind} on {B.GetLayerName(ly)} at {local(item.GetPosition())}")


class U3Output(unittest.TestCase):
    def test_out_caps_close(self):
        # review I3 (TI SLUSB62D 11.1, bypass close to OUT): copper path from U3 OUT (pin 4)
        # to C16 <= 3 mm and to C15 <= 6 mm; >= 0.4 mm wide except the neck at the pin
        out = R.pad_of(B, "U3", "4")
        for ref, limit in (("C16", 3.0), ("C15", 6.0)):
            cap = next(p for p in B.FindFootprintByReference(ref).Pads() if R.short(p.GetNetname()) == "VQI_5V")
            r = R.path_detail(B, "VQI_5V", out, cap)
            self.assertIsNotNone(r, ref)
            self.assertLessEqual(r[0], limit, ref)
            neck = 0.0
            for a, b, L, w in r[1]:
                if w is not None and w < 0.4 - 1e-4:
                    neck += L
                    self.assertGreaterEqual(w, 0.24 - 1e-4, ref)
            self.assertLessEqual(neck, R.NECK_MAX_LEN, f"{ref}: neck {neck:.2f} mm")


# (capacitor, IC, limit mm): track path from the cap's supply pad to the nearest IC pad of
# that net (ruling 12, review M5). 3.0 mm unless stated: C17 5.5 mm because U4's IN
# ball A2 is enclosed by the other balls and must leave by a via, and the B side next to
# the balls is taken by the VBAT/NTC/CHG_STAT escapes, so it runs via - In2 - via (5.1 mm); C15 is U3's bulk
# capacitor (U3Output). C28/C30 (J1, the panel's supply pins) are placed by Task 6 next
# to J1 under the panel and are not IC decoupling of a part on this board.
DECOUPLING = [("C16", "U3", 3.0), ("C15", "U3", 6.0), ("C17", "U4", 5.5), ("C18", "U4", 3.0),
              ("C19", "U5", 3.0), ("C20", "U5", 3.0), ("C21", "U1", 3.0), ("C24", "U1", 3.0),
              ("C25", "U7", 3.0), ("C26", "U2", 3.0), ("C27", "U2", 3.0), ("C29", "U8", 3.0)]


class Decoupling(unittest.TestCase):
    def test_cap_to_pin(self):
        for cap, ic, limit in DECOUPLING:
            for p in B.FindFootprintByReference(cap).Pads():
                n = R.short(p.GetNetname())
                if n == "GND":
                    continue
                ls = [R.path_length(B, n, p, q) for q in B.FindFootprintByReference(ic).Pads()
                      if R.short(q.GetNetname()) == n]
                ls = [l for l in ls if l is not None]
                self.assertTrue(ls, f"{cap}: no track path to {ic}")
                self.assertLessEqual(min(ls), limit, f"{cap} -> {ic}: {min(ls):.2f} mm")


class TestPoints(unittest.TestCase):
    def test_stubs_short(self):
        # review M2: the dead-end branch to each TP <= 10 mm (routing.stub_length). All TP nets are
        # DC rails or <= 400 kHz I2C, where a 10 mm stub (~60 ps) is electrically invisible
        for ref in ("TP1", "TP2", "TP3", "TP4", "TP5"):
            tp = next(iter(B.FindFootprintByReference(ref).Pads()))
            n = R.short(tp.GetNetname())
            L = R.stub_length(B, n, tp)
            self.assertIsNotNone(L, ref)
            self.assertLessEqual(L, 10.0, f"{ref} ({n}) stub {L:.1f} mm")


class In1Holes(unittest.TestCase):
    def test_no_long_slots(self):
        # review M1: a hole in the In1 GND fill is a closed void inside its outline (via
        # antipads, merged antipads). Its length is the longer side of its bounding box and
        # must be <= 2.5 mm, except around NPTH holes (mounting holes, J3 guide holes)
        z = next(z for z in B.Zones() if not z.GetIsRuleArea() and z.IsOnLayer(pcbnew.In1_Cu))
        fill = pcbnew.SHAPE_POLY_SET(z.GetFilledPolysList(pcbnew.In1_Cu))
        fill.Unfracture()
        npth = [p.GetPosition() for f in B.GetFootprints() for p in f.Pads()
                if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH]
        bad = []
        for i in range(fill.OutlineCount()):
            for j in range(fill.HoleCount(i)):
                h = fill.CHole(i, j)
                bb = h.BBox()
                if any(h.PointInside(c) for c in npth):
                    continue
                L = max(mm(bb.GetWidth()), mm(bb.GetHeight()))
                if L > 2.5:
                    bad.append((round(mm(bb.GetLeft()) - G.ORIGIN[0], 2), round(mm(bb.GetTop()) - G.ORIGIN[1], 2),
                                round(L, 2)))
        self.assertEqual([], bad)


class TabWindows(unittest.TestCase):
    """Review I4 / round 2: break-off tab windows (geometry.TAB_WINDOWS), top and left edge."""

    def test_windows_recorded(self):
        # controller rulings: one window on the top edge, one on the left short edge
        self.assertEqual([("top", 16.9, 21.9), ("left", 18.0, 23.0)], G.TAB_WINDOWS)

    def test_windows_valid(self):
        h3x = G.HOLES["H3"][0]
        u1 = B.FindFootprintByReference("U1").GetCourtyard(pcbnew.F_CrtYd).BBox()
        u1_y = (mm(u1.GetTop()) - G.ORIGIN[1], mm(u1.GetBottom()) - G.ORIGIN[1])
        for edge, lo, hi in G.TAB_WINDOWS:
            self.assertAlmostEqual(G.TAB_W, hi - lo, places=3)
            if edge == "top":
                self.assertGreaterEqual(lo - G.TAB_MARGIN, G.CORNER_R, "outside the corner radius")
                self.assertLessEqual(hi + G.TAB_MARGIN, G.BOARD_W - G.CORNER_R)
                self.assertTrue(hi <= G.FLEX_X[0] + 1e-6 or lo >= G.FLEX_X[1] - 1e-6, "outside the flex fold")
                self.assertTrue(hi + G.TAB_MARGIN <= h3x - G.HOLE_HEAD_KEEPOUT_R or
                                lo - G.TAB_MARGIN >= h3x + G.HOLE_HEAD_KEEPOUT_R, "not at H3")
            else:
                self.assertEqual("left", edge)
                self.assertGreaterEqual(lo - G.TAB_MARGIN, G.CORNER_R)
                self.assertLessEqual(hi + G.TAB_MARGIN, G.BOARD_H - G.CORNER_R, "above the corner arc")
                self.assertTrue(lo - G.TAB_MARGIN >= u1_y[1] or hi + G.TAB_MARGIN <= u1_y[0],
                                "not beside U1's overhang")
                self.assertLessEqual(G.TAB_COURTYARD, G.ANT_KEEPOUT[2], "inside the antenna band")

    def test_windows_clear(self):
        for edge, lo, hi in G.TAB_WINDOWS:
            cy = rect_poly(*G.tab_rect(edge, lo, hi, G.TAB_COURTYARD))
            for f in B.GetFootprints():
                c = f.GetCourtyard(pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd)
                self.assertFalse(overlap(c, cy), f"{f.GetReference()} courtyard at tab {edge} {lo}-{hi}")
            vz = rect_poly(*G.tab_rect(edge, lo, hi, G.TAB_VIA))
            tz = rect_poly(*G.tab_rect(edge, lo, hi, G.TAB_TRACK))
            for t in B.GetTracks():
                if t.Type() == pcbnew.PCB_VIA_T:
                    self.assertFalse(overlap(poly_of(t, pcbnew.F_Cu), vz), f"via at {local(t.GetPosition())}")
                else:
                    self.assertFalse(overlap(poly_of(t, t.GetLayer()), tz), f"{t.GetNetname()} track at tab")
            # review N1: no pour fill within TAB_FILL of the edge, on any copper layer
            fz = rect_poly(*G.tab_rect(edge, lo, hi, G.TAB_FILL))
            for net, ly, poly in fills():
                self.assertEqual(0.0, round(inter_area(poly, fz), 4),
                                 f"{net} fill on {B.GetLayerName(ly)} at tab {edge} {lo}-{hi}")

    def test_windows_drawn(self):
        # each window is drawn on Cmts.User as a rectangle at its edge
        segs = [d for d in B.GetDrawings() if d.GetLayer() == pcbnew.Cmts_User and d.GetClass() == "PCB_SHAPE"
                and d.GetShape() == pcbnew.SHAPE_T_SEGMENT]
        pts = {(round(mm(q.x) - G.ORIGIN[0], 3), round(mm(q.y) - G.ORIGIN[1], 3))
               for d in segs for q in (d.GetStart(), d.GetEnd())}
        for edge, lo, hi in G.TAB_WINDOWS:
            if edge == "top":
                want = {(lo, 0.0), (hi, 0.0), (lo, G.TAB_COURTYARD), (hi, G.TAB_COURTYARD)}
            else:
                want = {(0.0, lo), (0.0, hi), (G.TAB_COURTYARD, lo), (G.TAB_COURTYARD, hi)}
            self.assertLessEqual({(round(x, 3), round(y, 3)) for x, y in want}, pts, f"{edge} window drawn")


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
