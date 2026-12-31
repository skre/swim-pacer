# SPDX-FileCopyrightText: 2026 Stefan Kremer
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Fabrication and assembly outputs for JLCPCB (Task 8).

    $KIPY scripts/export_fab.py          (from hardware/rev-a; refuses while a board
                                          or sheet lock file exists)

Regenerates from the committed board and schematic, into out/:
  gerbers/*.g*                 11 Gerber layers (4 copper, mask, paste, silk, Edge.Cuts)
  drill/*-PTH.drl, *-NPTH.drl  Excellon drill files, plated and non-plated separate
  swim-pacer-rev-a-gerbers.zip exactly the files in gerbers/ and drill/ (the upload)
  bom.csv                      KiCad BOM, fitted parts only (Task 5 procedure)
  positions.csv                KiCad position file, CSV, mm, both sides
  bom-jlcpcb.csv, cpl-jlcpcb.csv   the same data with JLCPCB's column names
  placement-check.md           pin 1 / cathode of every orientation-critical part
  panel-tabs.svg               outline with the two tab windows, for the order
  board-front.png, board-back.png  3D renders

Gerber and drill settings follow JLCPCB "How to Generate Gerber and Drill Files
From KiCad 9" (https://jlcpcb.com/help/article/how-to-generate-gerber-and-drill-files-in-kicad-9,
read 2026-12-31): Protel extensions, format 4.6 mm, X2 with netlist attributes,
zone check, Excellon mm decimal, alternate oval mode, absolute origin, PTH and
NPTH in separate files. No Gerber job file: KiCad's job file would state the
board's default stack-up (three equal dielectrics, 1 oz inner) and finish
"None"; stack-up and ENIG are chosen on the order form (README).

Creation-date lines are removed from the Gerber and drill files and the zip
carries fixed timestamps, so two runs give the same bytes.
"""
from __future__ import annotations

import csv
import os
import pathlib
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile

HERE = pathlib.Path(__file__).resolve().parent
PROJECT = HERE.parent
OUT = PROJECT / "out"
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(PROJECT / "checks"))
import geometry as G  # noqa: E402
import draw_views as DV  # noqa: E402
import netlist  # noqa: E402
from kicad_env import pcbnew, load_board  # noqa: E402

KCLI = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
PCB = PROJECT / "swim-pacer-rev-a.kicad_pcb"
SCH = PROJECT / "swim-pacer-rev-a.kicad_sch"
NAME = "swim-pacer-rev-a"
GERBER_LAYERS = ("F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,"
                 "F.Mask,B.Mask,Edge.Cuts")
MODEL_DIR = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/3dmodels"
ORIENTATION_CRITICAL = ("D1", "D2", "D4", "Q1", "Q2", "Q3", "U1", "U2", "U3", "U4", "U5", "U6",
                        "U7", "U8", "Y1", "J1", "J2", "SW1", "SW2", "SW3")
DATE_LINE = re.compile(r"^(%TF\.CreationDate,.*|G04 Created by KiCad .* date .*"
                       r"|; DRILL file .* date .*|; #@! TF\.CreationDate,.*)\n", re.M)


def kcli(*args):
    res = subprocess.run([KCLI, *map(str, args)], capture_output=True, text=True)
    if res.returncode != 0:
        raise SystemExit(f"kicad-cli {args[0]} {args[1]} failed:\n{res.stderr or res.stdout}")


def guard():
    locks = [p.name for p in PROJECT.glob("*.lck") if p.name.endswith((".kicad_pcb.lck", ".kicad_sch.lck"))]
    if locks:
        raise SystemExit(f"refusing: lock files present ({', '.join(locks)}); close the board/sheets in KiCad")


def strip_dates(path):
    text = path.read_text()
    path.write_text(DATE_LINE.sub("", text))


def fab_files():
    for d in ("gerbers", "drill"):
        shutil.rmtree(OUT / d, ignore_errors=True)
        (OUT / d).mkdir(parents=True)
    kcli("pcb", "export", "gerbers", "-o", OUT / "gerbers", "--layers", GERBER_LAYERS,
         "--precision", "6", "--check-zones", PCB)
    for job in (OUT / "gerbers").glob("*.gbrjob"):
        job.unlink()
    kcli("pcb", "export", "drill", "-o", f"{OUT / 'drill'}/", "--format", "excellon",
         "--drill-origin", "absolute", "--excellon-units", "mm", "--excellon-zeros-format", "decimal",
         "--excellon-oval-format", "alternate", "--excellon-separate-th", PCB)
    files = sorted(list((OUT / "gerbers").iterdir()) + list((OUT / "drill").iterdir()))
    for p in files:
        strip_dates(p)
    with zipfile.ZipFile(OUT / f"{NAME}-gerbers.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for p in files:
            info = zipfile.ZipInfo(p.name, date_time=(2026, 12, 31, 0, 0, 0))
            info.external_attr = 0o644 << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, p.read_bytes())


def bom_and_positions():
    # Task 5 procedure (README "Checks")
    kcli("sch", "export", "bom", "--fields", "Reference,Value,Footprint,LCSC,${QUANTITY}",
         "--labels", "Reference,Value,Footprint,LCSC,Qty", "--group-by", "Value,Footprint,LCSC",
         "--exclude-dnp", "--ref-range-delimiter", "", "-o", OUT / "bom.csv", SCH)
    kcli("pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "both",
         "--exclude-dnp", "-o", OUT / "positions.csv", PCB)
    with (OUT / "bom.csv").open(newline="") as f:
        bom = list(csv.DictReader(f))
    with (OUT / "bom-jlcpcb.csv").open("w", newline="") as f:
        w = csv.writer(f, quoting=csv.QUOTE_ALL, lineterminator="\n")
        w.writerow(["Comment", "Designator", "Footprint", "JLCPCB Part #"])
        for r in bom:
            w.writerow([r["Value"], r["Reference"], r["Footprint"].split(":")[-1], r["LCSC"]])
    with (OUT / "positions.csv").open(newline="") as f:
        pos = list(csv.DictReader(f))
    with (OUT / "cpl-jlcpcb.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for r in pos:
            w.writerow([r["Ref"], f"{float(r['PosX']):.4f}mm", f"{float(r['PosY']):.4f}mm",
                        "Top" if r["Side"] == "top" else "Bottom", f"{float(r['Rot']):g}"])
    return {r["Ref"]: r for r in pos}


def pin_names():
    """(ref, pad number) -> schematic pin name, from the netlist's libparts."""
    netlist.components()                       # exports build/netlist.xml
    root = ET.parse(netlist.NETLIST).getroot()
    lib = {}
    for lp in root.iter("libpart"):
        lib[(lp.get("lib"), lp.get("part"))] = {p.get("num"): p.get("name") for p in lp.iter("pin")}
    names = {}
    for comp in root.iter("comp"):
        src = comp.find("libsource")
        for num, name in lib.get((src.get("lib"), src.get("part")), {}).items():
            names[(comp.get("ref"), num)] = name
    return names


def where(dx, dy, mirror=False):
    """Plain words for an offset from the part centre (board-local, y down, front view)."""
    if mirror:
        dx = -dx
    h = "" if abs(dx) < 0.05 else ("left" if dx < 0 else "right")
    v = "" if abs(dy) < 0.05 else ("top" if dy < 0 else "bottom")
    if not h and not v:
        return "centre"
    return "-".join(s for s in (v, h) if s)


def first_pad(fp):
    nums = {p.GetNumber(): p for p in fp.Pads() if p.GetNumber()}
    for n in ("1", "A1"):
        if n in nums:
            return nums[n]
    raise SystemExit(f"{fp.GetReference()}: no pad 1 / A1")


def model_missing(fp):
    models = [m.m_Filename for m in fp.Models()]
    if not models:
        return "no model assigned"
    for m in models:
        path = m.replace("${KICAD10_3DMODEL_DIR}", os.environ.get("KICAD10_3DMODEL_DIR", MODEL_DIR))
        if not pathlib.Path(path).exists():
            return f"model file not installed ({pathlib.Path(m).name})"
    return ""


def placement_check(pos):
    board = load_board(PCB)
    names = pin_names()
    ox, oy = G.ORIGIN
    lines = [
        "# Placement check for the JLCPCB preview",
        "",
        "Generated by `scripts/export_fab.py` from the board. For every polarised or",
        "orientation-critical part: where pin 1 (A1 on the DSBGAs) lies on the board.",
        "Compare each row with the part's pin-1 / cathode mark in JLCPCB's placement",
        "preview **before paying**; assemblers' part libraries often use another",
        "zero-rotation than KiCad footprints, so a part can show up turned by 90° or 180°.",
        "No correction table is applied: `cpl-jlcpcb.csv` carries KiCad's rotations.",
        "",
        "Directions are in the **front view** as the user sees the device: top = display",
        "edge (y 0), bottom = button edge, left = antenna edge (U1). Back-side parts are",
        "described through the board in that same front view, and again as seen when",
        "looking at the back (left and right swap; top and bottom stay).",
        "Coordinates: board-local mm, origin top-left corner in the front view",
        "(KiCad page = board-local + (100, 100); CPL Mid X = 100 + x, Mid Y = −(100 + y)).",
        "",
        "| Ref | Package | Side | CPL rotation | Centre (x, y) | Pin 1 pad | Pin 1 at (x, y) | Pin 1 in front view | Pin 1 seen from the back |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for ref in ORIENTATION_CRITICAL:
        fp = board.FindFootprintByReference(ref)
        c, pad = fp.GetPosition(), first_pad(fp)
        p = pad.GetPosition()
        cx, cy = pcbnew.ToMM(c.x) - ox, pcbnew.ToMM(c.y) - oy
        px, py = pcbnew.ToMM(p.x) - ox, pcbnew.ToMM(p.y) - oy
        back = fp.GetLayer() == pcbnew.B_Cu
        pin = names.get((ref, pad.GetNumber()), "")
        label = f"{pad.GetNumber()} ({pin}, net {pad.GetNetname() or '–'})" if pin else pad.GetNumber()
        front_words = where(px - cx, py - cy)
        back_words = where(px - cx, py - cy, mirror=True) if back else "–"
        lines.append(f"| {ref} | {fp.GetFPID().GetLibItemName()} | {'back' if back else 'front'} | "
                     f"{float(pos[ref]['Rot']):g} | ({cx:.2f}, {cy:.2f}) | {label} | ({px:.2f}, {py:.2f}) | "
                     f"{front_words} | {back_words} |")
    lines += [
        "",
        "Notes for the parts above:",
        "",
        "- D1 (LED) and D2 (Schottky): the pin named K is the cathode; the row says where it is.",
        "- D4 (BAS40-04T, two diodes in series): pin 3 is the common node (PIEZO_DRV).",
        "- J1 (FH34SRJ): pad 1 must be at the left in the front view (README, \"Before ordering\").",
        "- J2 (JST SH): pad 1 is VBAT (+); \"+\" and \"-\" are on the back silkscreen next to the pads.",
        "- SW1–SW3: pads 1 and 2 (button net, bottom row) and pads 3 and 4 (GND, top row) are",
        "  joined pairwise inside the switch, which is why the footprint gives each pair one net.",
        "  A 90° turn in the preview would join the button net to GND (button always pressed);",
        "  180° is harmless.",
        "",
        "## Parts without a 3D model",
        "",
        "In `board-front.png` / `board-back.png` these show as bare pads (no effect on the order):",
        "",
    ]
    fitted = sorted(pos, key=lambda r: (re.sub(r"\d+", "", r), int(re.sub(r"\D", "", r) or 0)))
    for ref in fitted:
        why = model_missing(board.FindFootprintByReference(ref))
        if why:
            lines.append(f"- {ref}: {why}")
    (OUT / "placement-check.md").write_text("\n".join(lines) + "\n")


def dim(svg, x0, y0, x1, y1, label, off, size=16):
    """Dimension line offset by `off` mm, label right beside the line (draw_views' dim
    puts it 0.4 x off away, too far for long offsets)."""
    horiz = abs(y1 - y0) < 1e-9
    a0, b0, a1, b1 = (x0, y0 + off, x1, y1 + off) if horiz else (x0 - off, y0, x1 - off, y1)
    svg.line(x0, y0, a0, b0, "#888", 0.7)
    svg.line(x1, y1, a1, b1, "#888", 0.7)
    svg.line(a0, b0, a1, b1, "#c00", 1.2)
    if horiz:
        svg.text((a0 + a1) / 2, b0 - 0.5, label, size, "middle", "#c00")
    else:
        svg.text(a0 - 0.6, (b0 + b1) / 2 + 0.3, label, size, "end", "#c00")


def panel_drawing():
    """Outline (front view) with the two tab windows and the no-tab stretches."""
    w, h, r = G.BOARD_W, G.BOARD_H, G.CORNER_R
    svg = DV.Svg(w + 72, h + 42, 26, 17)
    gap, rail = 2.0, 5.0                        # board-to-rail gap and rail width (schematic only)
    grey = dict(stroke="#888", fill="#eee", dash="5,3")
    svg.rect(-gap - rail, -gap - rail, w + gap, -gap, **grey)
    svg.rect(-gap - rail, -gap, -gap, h + gap, **grey)
    svg.text(w / 2 + 4, -gap - rail / 2 + 0.4, "rail / frame on the TOP (fiducials, tooling holes)", 17, "middle", "#555")
    svg.text(-gap - rail / 2, h + gap + 1.6, "rail on the LEFT", 17, "middle", "#555")
    a, b = svg.p(0, 0)
    svg.items.append(f'<rect x="{a:.1f}" y="{b:.1f}" width="{w * DV.S:.1f}" height="{h * DV.S:.1f}" '
                     f'rx="{r * DV.S:.1f}" fill="#e8f3e4" stroke="#4a7" stroke-width="2.5"/>')
    svg.text(w / 2, h / 2 - 3.0, "Swim Pacer Rev A, 44 x 30 mm, corner radius 6", 20, "middle")
    svg.text(w / 2, h / 2 - 1.2, "FRONT view (display side), board-local mm,", 17, "middle")
    svg.text(w / 2, h / 2 + 0.4, "origin = top-left corner, x right, y down", 17, "middle")
    svg.text(w / 2, h / 2 + 3.0, "Break-off tabs (5 mm, mouse bites) ONLY in the two green windows.", 17, "middle", "#070")
    svg.text(w / 2, h / 2 + 4.6, "No tab, mouse bites or V-cut anywhere else (red, and the corners).", 17, "middle", "#c00")
    (t_lo, t_hi), (l_lo, l_hi) = [(lo, hi) for _, lo, hi in G.TAB_WINDOWS]
    svg.rect(t_lo, -gap, t_hi, 0.0, stroke="#070", fill="#8d8")
    svg.rect(-gap, l_lo, 0.0, l_hi, stroke="#070", fill="#8d8")
    # dimensions: top window from the left edge, left window from the top edge
    dim(svg, 0, 0, t_lo, 0, f"{t_lo:.1f}", off=-9.0)
    dim(svg, t_lo, 0, t_hi, 0, f"tab {t_lo:.1f}–{t_hi:.1f}", off=-9.0)
    dim(svg, 0, 0, 0, l_lo, f"{l_lo:.1f}", off=9.0)
    dim(svg, 0, l_lo, 0, l_hi, f"tab {l_lo:.1f}–{l_hi:.1f}", off=9.0)
    dim(svg, w, 0, w, h, "30.0", off=-4.0)
    dim(svg, 0, h, w, h, "44.0", off=6.0)
    red = dict(stroke="#c00", sw=5)
    svg.line(r, 0, t_lo, 0, **red)
    svg.line(t_hi, 0, w - r, 0, **red)
    svg.text((t_hi + w - r) / 2, 1.8, "no tab: OLED flex fold x 22.1–37.6, H3", 16, "middle", "#c00")
    svg.line(w, r, w, h - r, **red)
    svg.text(w + 7.5, h / 2 - 1.0, "no tab, no V-cut:", 16, "start", "#c00")
    svg.text(w + 7.5, h / 2 + 0.5, "right edge", 16, "start", "#c00")
    svg.text(w + 7.5, h / 2 + 2.0, "(J5/J6 wire pads, U8)", 16, "start", "#c00")
    svg.line(r, h, w - r, h, **red)
    svg.text(w / 2, h - 1.2, "no tab, no V-cut: bottom edge (J4/J7 wire pads)", 16, "middle", "#c00")
    svg.line(0, r, 0, l_lo, **red)
    svg.line(0, l_hi, 0, h - r, **red)
    svg.text(0.8, 9.0, "no tab: left edge above", 16, "start", "#c00")
    svg.text(0.8, 10.4, "the window (U1 overhangs", 16, "start", "#c00")
    svg.text(0.8, 11.8, "the edge at y 5–16.5)", 16, "start", "#c00")
    svg.text(-gap - rail, h + 10.5, "Rails only on the top and the left (5 mm, as JLCPCB's process edges); "
             "gap and rail drawn schematically.", 16, "start")
    svg.text(-gap - rail, h + 12.0, "Tab windows: scripts/geometry.py TAB_WINDOWS, also drawn on the board's "
             "Cmts.User layer. Sand the tab rests flush.", 16, "start")
    svg.save(OUT / "panel-tabs.svg")


def renders():
    for side, name in (("top", "board-front.png"), ("bottom", "board-back.png")):
        kcli("pcb", "render", "--side", side, "--width", "1600", "--height", "1100",
             "--background", "opaque", "--quality", "high", "-o", OUT / name, PCB)


if __name__ == "__main__":
    guard()
    OUT.mkdir(exist_ok=True)
    fab_files()
    pos = bom_and_positions()
    placement_check(pos)
    panel_drawing()
    if "--no-render" not in sys.argv:
        renders()
    print("wrote", ", ".join(sorted(p.name for p in OUT.iterdir() if p.is_file() or p.is_dir())))
