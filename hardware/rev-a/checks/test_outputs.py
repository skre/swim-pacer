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
            x, y = float(r["Mid X"].removesuffix("mm")), float(r["Mid Y"].removesuffix("mm"))
            self.assertTrue(r["Mid X"].endswith("mm") and r["Mid Y"].endswith("mm"), ref)
            p = fp.GetPosition()
            self.assertAlmostEqual(mm(p.x), x, delta=0.001, msg=ref)
            self.assertAlmostEqual(-mm(p.y), y, delta=0.001, msg=ref)   # Y up, as the Gerbers
            self.assertAlmostEqual(float(pos[ref]["Rot"]), float(r["Rotation"]), delta=0.001, msg=ref)

    def test_placement_check(self):
        text = (OUT / "placement-check.md").read_text()
        for ref in ORIENTATION_CRITICAL:
            self.assertRegex(text, rf"(?m)^\| {ref} \|", ref)


class Panel(unittest.TestCase):
    def test_panel_drawing(self):
        svg = (OUT / "panel-tabs.svg").read_text()
        for edge, lo, hi in G.TAB_WINDOWS:
            self.assertIn(f"{lo:.1f}", svg, edge)
            self.assertIn(f"{hi:.1f}", svg, edge)
        self.assertIn("no tab", svg.lower())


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
        # Task 7: all vias covered by mask on both sides, so no mask opening at a via
        mask = gerber("F_Mask.gts").read_text() + gerber("B_Mask.gbs").read_text()
        for t in B.GetTracks():
            if t.GetClass() == "PCB_VIA":
                p = t.GetPosition()
                key = f"X{round(mm(p.x) * 1e6)}Y{-round(mm(p.y) * 1e6)}D"
                self.assertNotIn(key, mask, key)

    def test_inner_layers(self):
        for suffix in ("In1_Cu.g1", "In2_Cu.g2"):
            self.assertGreater(len(coords(gerber(suffix))), 1000, suffix)
        band = G.ORIGIN[0] + G.ANT_KEEPOUT[2]
        xs = [x for x, _ in coords(gerber("In1_Cu.g1"))]
        self.assertGreaterEqual(min(xs), band - 1e-6, "In1 copper in the antenna band")


if __name__ == "__main__":
    unittest.main()
