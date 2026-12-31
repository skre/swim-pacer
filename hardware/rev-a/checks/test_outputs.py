# SPDX-FileCopyrightText: 2026 Stefan Kremer
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Fabrication outputs in out/ (Task 8), written by scripts/export_fab.py.

Checks the files the board house gets (Gerbers, drill, zip, BOM, CPL), the
files for the person ordering (positions.csv, placement-check.md,
panel-tabs.svg, renders) and a sanity pass over the Gerbers themselves.
"""
import csv
import pathlib
import re
import sys
import unittest
import zipfile

import netlist
from kicad_env import pcbnew, load_board

PROJECT = pathlib.Path(__file__).parent.parent
OUT = PROJECT / "out"
sys.path.insert(0, str(PROJECT / "scripts"))
import geometry as G  # noqa: E402

B = load_board(PROJECT / "swim-pacer-rev-a.kicad_pcb")
mm = pcbnew.ToMM

# not assembled: Tag-Connect pads, wire pads, test points, DNP spares
NOT_ASSEMBLED = {"J3", "J4", "J5", "J6", "J7", "TP1", "TP2", "TP3", "TP4", "TP5",
                 "C3", "C5", "R3", "R5"}
GERBER_SUFFIXES = ("F_Cu.gtl", "In1_Cu.g1", "In2_Cu.g2", "B_Cu.gbl", "F_Mask.gts", "B_Mask.gbs",
                   "F_Paste.gtp", "B_Paste.gbp", "F_Silkscreen.gto", "B_Silkscreen.gbo",
                   "Edge_Cuts.gm1")
ORIENTATION_CRITICAL = ("D1", "D2", "D4", "Q1", "Q2", "Q3", "U1", "U2", "U3", "U4", "U5", "U6",
                        "U7", "U8", "Y1", "J1", "J2", "SW1", "SW2", "SW3")


# degrees added to KiCad's rotation in the CPL, as confirmed in JLCPCB's placement preview
CPL_CORRECTION = {"U2": 180, "U3": -90, "U4": 90, "U5": 180, "U6": 90, "U7": 90, "U8": 90}


def split_refs(cell):
    return [r for r in cell.replace(" ", "").split(",") if r]


def fitted():
    """Netlist references that the assembler places."""
    return {r for r in netlist.components()
            if not netlist.attributes(r) & {"dnp", "exclude_from_bom", "exclude_from_pos_files"}}


def rows(name):
    with (OUT / name).open(newline="") as f:
        return list(csv.DictReader(f))


def upload_files():
    return sorted([p for p in (OUT / "gerbers").iterdir() if p.is_file()]
                  + [p for p in (OUT / "drill").iterdir() if p.is_file()])


def coords(path):
    """(x, y) in mm of every coordinate word in a Gerber file (format 4.6, mm)."""
    pts = []
    for m in re.finditer(r"(?m)^X(-?\d+)Y(-?\d+)", path.read_text()):   # not the %FSLAX46Y46*% line
        pts.append((int(m.group(1)) / 1e6, int(m.group(2)) / 1e6))
    return pts


def gerber(suffix):
    return next(p for p in (OUT / "gerbers").iterdir() if p.name.endswith(suffix))


def regions(path):
    """Bounding boxes (x0, y0, x1, y1) in mm of every G36/G37 region of a Gerber file."""
    boxes = []
    for block in re.findall(r"(?s)G36\*(.*?)G37\*", path.read_text()):
        xs, ys = zip(*[(int(a) / 1e6, int(b) / 1e6) for a, b in re.findall(r"(?m)^X(-?\d+)Y(-?\d+)", block)])
        boxes.append((min(xs), min(ys), max(xs), max(ys)))
    return boxes


def components(path):
    """References named by %TO.C,<ref>*% object attributes in a Gerber file."""
    return set(re.findall(r"%TO\.C,([^*]+)\*%", path.read_text()))


def side(ref):
    return "front" if B.FindFootprintByReference(ref).GetLayer() == pcbnew.F_Cu else "back"


def first_pad(fp):
    pads = {p.GetNumber(): p for p in fp.Pads() if p.GetNumber()}
    return pads.get("1") or pads["A1"]


def norm_angle(a):
    return round(float(a)) % 360


class Outputs(unittest.TestCase):
    def test_gerbers_and_drill(self):
        names = {p.name for p in (OUT / "gerbers").iterdir()}
        for suffix in GERBER_SUFFIXES:
            self.assertTrue(any(n.endswith(suffix) for n in names), suffix)
        self.assertEqual(len(GERBER_SUFFIXES), len(names), sorted(names))
        drills = {p.name for p in (OUT / "drill").iterdir()}
        self.assertEqual({"swim-pacer-rev-a-PTH.drl", "swim-pacer-rev-a-NPTH.drl"}, drills)

    def test_no_job_file(self):
        # the job file would claim KiCad's default stack-up and finish "None" (ruling 2)
        self.assertEqual([], list(OUT.rglob("*.gbrjob")))

    def test_zip_is_the_upload_set(self):
        with zipfile.ZipFile(OUT / "swim-pacer-rev-a-gerbers.zip") as z:
            inside = {i.filename: z.read(i) for i in z.infolist()}
        on_disk = {p.name: p.read_bytes() for p in upload_files()}
        self.assertEqual(sorted(on_disk), sorted(inside))
        for name, data in on_disk.items():
            self.assertEqual(data, inside[name], name)

    def test_outputs_have_no_timestamps(self):
        # reproducible: export_fab.py drops the creation-date lines
        for p in upload_files():
            self.assertNotRegex(p.read_text(), r"CreationDate|date \d{4}-", p.name)

    def test_positions_cover_bom(self):
        placed = {r["Ref"] for r in rows("positions.csv")}
        for row in rows("bom.csv"):
            for ref in split_refs(row["Reference"]):
                self.assertIn(ref, placed, ref)

    def test_renders(self):
        for name in ("board-front.png", "board-back.png"):
            self.assertGreater((OUT / name).stat().st_size, 10_000)


class Assembly(unittest.TestCase):
    def test_bom_matches_netlist(self):
        refs = [r for row in rows("bom.csv") for r in split_refs(row["Reference"])]
        self.assertEqual(len(refs), len(set(refs)))
        self.assertEqual(fitted(), set(refs))
        self.assertEqual(78, len(refs))

    def test_jlcpcb_bom(self):
        bom = rows("bom-jlcpcb.csv")
        self.assertEqual(["Comment", "Designator", "Footprint", "JLCPCB Part #"], list(bom[0].keys()))
        refs = [r for row in bom for r in split_refs(row["Designator"])]
        self.assertEqual(len(refs), len(set(refs)))
        self.assertEqual(fitted(), set(refs))
        self.assertFalse(NOT_ASSEMBLED & set(refs))
        for row in bom:
            self.assertRegex(row["JLCPCB Part #"], r"^C\d+$", row["Designator"])
            self.assertTrue(row["Comment"] and row["Footprint"], row)
            for ref in split_refs(row["Designator"]):
                self.assertEqual(netlist.fields(ref).get("LCSC"), row["JLCPCB Part #"], ref)

    def test_jlcpcb_cpl(self):
        cpl = rows("cpl-jlcpcb.csv")
        self.assertEqual(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"], list(cpl[0].keys()))
        refs = [r["Designator"] for r in cpl]
        self.assertEqual(len(refs), len(set(refs)))
        self.assertEqual(fitted(), set(refs))
        self.assertFalse(NOT_ASSEMBLED & set(refs))
        pos = {r["Ref"]: r for r in rows("positions.csv")}
        for r in cpl:
            ref = r["Designator"]
            fp = B.FindFootprintByReference(ref)
            want = "Top" if fp.GetLayer() == pcbnew.F_Cu else "Bottom"
            self.assertEqual(want, r["Layer"], ref)
            self.assertEqual(want.lower(), pos[ref]["Side"], ref)
            # plain numbers in mm, as KiCad's .pos with renamed headers (JLCPCB KiCad article)
            self.assertRegex(r["Mid X"], r"^-?\d+\.\d{4}$", ref)
            self.assertRegex(r["Mid Y"], r"^-?\d+\.\d{4}$", ref)
            x, y = float(r["Mid X"]), float(r["Mid Y"])
            p = fp.GetPosition()
            self.assertAlmostEqual(mm(p.x), x, delta=0.001, msg=ref)
            self.assertAlmostEqual(-mm(p.y), y, delta=0.001, msg=ref)   # Y up, as the Gerbers
            self.assertEqual(norm_angle(fp.GetOrientationDegrees() + CPL_CORRECTION.get(ref, 0)),
                             norm_angle(r["Rotation"]), ref)

    def test_placement_check(self):
        text = (OUT / "placement-check.md").read_text()
        ox, oy = G.ORIGIN
        for ref in ORIENTATION_CRITICAL:
            m = re.search(rf"(?m)^\| {ref} \|(.*)\|$", text)
            self.assertTrue(m, ref)
            cells = [c.strip() for c in m.group(1).split("|")]
            fp = B.FindFootprintByReference(ref)
            pad = first_pad(fp)
            p, c = pad.GetPosition(), fp.GetPosition()
            px, py = mm(p.x) - ox, mm(p.y) - oy
            self.assertEqual(side(ref), cells[1], ref)
            self.assertEqual(norm_angle(fp.GetOrientationDegrees() + CPL_CORRECTION.get(ref, 0)),
                             norm_angle(cells[2]), ref)
            self.assertTrue(cells[4].startswith(pad.GetNumber() + " "), (ref, cells[4]))
            self.assertIn(netlist.normalise(pad.GetNetname()), cells[4], ref)
            self.assertEqual(f"({px:.2f}, {py:.2f})", cells[5], ref)
            dx, dy = px - (mm(c.x) - ox), py - (mm(c.y) - oy)
            if abs(dy) >= 0.05:
                self.assertIn("top" if dy < 0 else "bottom", cells[6], ref)
            if abs(dx) >= 0.05:
                self.assertIn("left" if dx < 0 else "right", cells[6], ref)
        self.assertNotIn("Before ordering", text)
        d4 = re.search(r"(?m)^\| D4 \|.*$", text).group(0)
        for net in ("GND", "V3V0", "PIEZO_DRV"):
            self.assertIn(net, d4)

    def test_paste(self):
        # review I-2: paste for every fitted part on its side, plus the DNP spares C3, C5, R3,
        # R5 on the back (kept on purpose, README); never on wire pads, test points or J3
        expect = {"front": set(), "back": {"C3", "C5", "R3", "R5"}}
        for ref in fitted():
            expect[side(ref)].add(ref)
        self.assertEqual(expect["front"], components(gerber("F_Paste.gtp")))
        self.assertEqual(expect["back"], components(gerber("B_Paste.gbp")))


class Panel(unittest.TestCase):
    def test_panel_drawing(self):
        svg = (OUT / "panel-tabs.svg").read_text()
        for edge, lo, hi in G.TAB_WINDOWS:
            self.assertIn(f"{lo:.1f}", svg, edge)
            self.assertIn(f"{hi:.1f}", svg, edge)
        self.assertIn("no tab", svg.lower())
        self.assertIn("ONLY by the two", svg)          # review I-4: joined only at the tabs
        self.assertNotRegex(svg, r"(?i)rails? only|on the TOP|on the LEFT")
        (t_lo, t_hi), (l_lo, l_hi) = [(lo, hi) for _, lo, hi in G.TAB_WINDOWS]
        x0, y0 = G.ORIGIN                              # Gerber coordinates (review M-1)
        self.assertIn(f"X {x0 + t_lo:.1f} to {x0 + t_hi:.1f} at Y {-y0:.1f}", svg)
        self.assertIn(f"Y {-y0 - l_lo:.1f} to {-y0 - l_hi:.1f}", svg)

    def test_readme_remark(self):
        text = (PROJECT / "README.md").read_text()
        remark = "\n".join(l[2:] for l in text.splitlines() if l.startswith("> "))
        self.assertIn("ONLY by two", remark)
        self.assertNotRegex(remark, r"(?i)rails?/frame only|only on the TOP")
        self.assertIn("116.9", remark)
        self.assertIn("-118.0", remark)


class GerberSanity(unittest.TestCase):
    def test_outline(self):
        xs, ys = zip(*coords(gerber("Edge_Cuts.gm1")))
        self.assertAlmostEqual(44.0, max(xs) - min(xs), delta=0.01)
        self.assertAlmostEqual(30.0, max(ys) - min(ys), delta=0.01)
        self.assertAlmostEqual(G.ORIGIN[0], min(xs), delta=0.01)   # absolute origin, as the board

    def test_drill_hits(self):
        hits = 0
        for p in (OUT / "drill").iterdir():
            hits += len(re.findall(r"(?m)^X-?[\d.]+Y-?[\d.]+$", p.read_text()))
        vias = sum(1 for t in B.GetTracks() if t.GetClass() == "PCB_VIA")
        holes = sum(1 for fp in B.GetFootprints() for pad in fp.Pads() if pad.HasHole())
        self.assertEqual(vias + holes, hits)

    def test_vias_tented(self):
        # Task 7: all vias covered by mask on both sides. KiCad writes mask openings as
        # regions; no via centre may lie inside any opening's bounding box.
        boxes = regions(gerber("F_Mask.gts")) + regions(gerber("B_Mask.gbs"))
        self.assertGreater(len(boxes), 300)
        for t in B.GetTracks():
            if t.GetClass() == "PCB_VIA":
                x, y = mm(t.GetPosition().x), -mm(t.GetPosition().y)
                inside = [b for b in boxes if b[0] < x < b[2] and b[1] < y < b[3]]
                self.assertEqual([], inside, (x, y))

    def test_dsbga_mask_openings(self):
        # U4/U8: 0.23 mm lands, 0.025 mm mask expansion per side -> about 0.28 mm openings
        boxes = regions(gerber("B_Mask.gbs"))
        for ref in ("U4", "U8"):
            for pad in B.FindFootprintByReference(ref).Pads():
                if not pad.GetNumber():
                    continue
                self.assertAlmostEqual(0.23, mm(pad.GetSize().x), delta=0.001)
                x, y = mm(pad.GetPosition().x), -mm(pad.GetPosition().y)
                hit = [b for b in boxes if abs((b[0] + b[2]) / 2 - x) < 0.01 and abs((b[1] + b[3]) / 2 - y) < 0.01]
                self.assertEqual(1, len(hit), (ref, pad.GetNumber()))
                w, h = hit[0][2] - hit[0][0], hit[0][3] - hit[0][1]
                self.assertTrue(0.27 <= w <= 0.29 and 0.27 <= h <= 0.29, (ref, pad.GetNumber(), w, h))

    def test_copper_layers(self):
        band = G.ORIGIN[0] + G.ANT_KEEPOUT[2]
        for suffix in ("F_Cu.gtl", "In1_Cu.g1", "In2_Cu.g2", "B_Cu.gbl"):
            xs = [x for x, _ in coords(gerber(suffix))]
            self.assertGreater(len(xs), 1000, suffix)
            self.assertGreaterEqual(min(xs), band - 1e-6, f"{suffix}: copper in the antenna band")


if __name__ == "__main__":
    unittest.main()
