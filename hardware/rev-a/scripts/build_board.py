# SPDX-FileCopyrightText: 2026 Stefan Kremer
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Board setup and placement for swim-pacer-rev-a (Task 6).

Run with KiCad's Python after "Update PCB from schematic" (MCP
sync_schematic_to_board) has put the footprints and nets on the board:

    $KIPY scripts/build_board.py

It removes what it drew before (Edge.Cuts outline, its named rule areas,
board-level texts and drawings on the layers it owns, H* holes) and draws them
again, then places every footprint from the table in scripts/geometry.py.
KiCad's own pcbnew API writes the file; nothing is hand-edited.

Placing moves every footprint, which would tear up routing, so the script
refuses to run once the board has tracks or vias (pass --force to override)
and refuses while the board or schematic is open in a KiCad editor (lock file).

Coordinates in the table are board-local millimetres: origin at the board's
top-left corner (KiCad page position ORIGIN), x to the right, y down, as seen
from the FRONT (display side) as the user sees it: display at the top, buttons
at the bottom. Rotation in degrees as KiCad shows it in the PCB editor (front
view). Side "F" or "B".
"""
from __future__ import annotations

import json
import math
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
PROJECT = HERE.parent
BOARD = PROJECT / "swim-pacer-rev-a.kicad_pcb"
FPLIB = pathlib.Path("/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints")
PROJECT_FPLIB = PROJECT / "lib" / "swim-pacer.pretty"

sys.path.insert(0, str(HERE))
sys.path.insert(0, str(PROJECT / "checks"))
from kicad_env import pcbnew  # noqa: E402  (quiet import: SWIG deprecation warning, wxApp assert)
import geometry as G  # noqa: E402  (shared numbers: outline, panel, keep-outs, holes)
import netlist  # noqa: E402  (schematic netlist via kicad-cli)

mm = pcbnew.FromMM
_GRAVEYARD = []


def V(x, y):
    """Board-local mm -> KiCad internal units."""
    return pcbnew.VECTOR2I(mm(G.ORIGIN[0] + x), mm(G.ORIGIN[1] + y))


# ---------------------------------------------------------------- placement
# ref: (x, y, rotation, side)
PLACEMENT = G.PLACEMENT


def remove_owned(board):
    """Collect everything this script drew earlier, then remove it in one go."""
    owned_layers = {pcbnew.Edge_Cuts, pcbnew.Dwgs_User, pcbnew.Cmts_User}
    zones = [board.GetArea(i) for i in range(board.GetAreaCount())]
    doomed = [z for z in zones if z.GetIsRuleArea() and z.GetZoneName() in G.OWNED_ZONE_NAMES]
    for d in board.GetDrawings():
        if d.GetLayer() in owned_layers or d.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS):
            doomed.append(d)
    doomed += [f for f in board.GetFootprints() if f.GetReference().startswith("H") and f.IsBoardOnly()]
    for item in doomed:
        board.Remove(item)
    # Keep the Python proxies of removed items alive until the process ends:
    # letting them be garbage-collected corrupts SWIG's type table in KiCad 10
    # (later calls then return bare SwigPyObjects).
    _GRAVEYARD.extend(doomed)


def segment(board, layer, a, b, width=0.1):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(V(*a)); s.SetEnd(V(*b))
    s.SetLayer(layer); s.SetWidth(mm(width))
    board.Add(s)


def arc(board, layer, centre, start, angle_deg, width=0.1):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_ARC)
    s.SetCenter(V(*centre)); s.SetStart(V(*start))
    s.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(angle_deg, pcbnew.DEGREES_T), True)
    s.SetLayer(layer); s.SetWidth(mm(width))
    board.Add(s)


def rect(board, layer, x0, y0, x1, y1, width=0.1):
    for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        segment(board, layer, a, b, width)


def circle(board, layer, c, r, width=0.1):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_CIRCLE)
    s.SetCenter(V(*c)); s.SetEnd(V(c[0] + r, c[1]))
    s.SetLayer(layer); s.SetWidth(mm(width))
    board.Add(s)


def text(board, layer, s, x, y, size=1.0, thick=0.15, angle=0, justify=None):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s); t.SetLayer(layer)
    t.SetPosition(V(x, y))
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
    t.SetTextThickness(mm(thick))
    t.SetTextAngleDegrees(angle)
    if layer in (pcbnew.B_SilkS, pcbnew.B_Fab, pcbnew.B_Cu):
        t.SetMirrored(True)
    if justify == "left":
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
    board.Add(t)
    return t


def outline(board):
    w, h, r = G.BOARD_W, G.BOARD_H, G.CORNER_R
    L = pcbnew.Edge_Cuts
    segment(board, L, (r, 0), (w - r, 0), 0.05)
    segment(board, L, (w, r), (w, h - r), 0.05)
    segment(board, L, (w - r, h), (r, h), 0.05)
    segment(board, L, (0, h - r), (0, r), 0.05)
    arc(board, L, (w - r, r), (w - r, 0), 90, 0.05)
    arc(board, L, (w - r, h - r), (w, h - r), 90, 0.05)
    arc(board, L, (r, h - r), (r, h), 90, 0.05)
    arc(board, L, (r, r), (0, r), 90, 0.05)


def rule_area(board, name, layers, pts, *, tracks, vias, pads, zones, footprints):
    z = pcbnew.ZONE(board)
    z.SetIsRuleArea(True)
    z.SetZoneName(name)
    ls = pcbnew.LSET()
    for l in layers:
        ls.AddLayer(l)
    z.SetLayerSet(ls)
    z.SetDoNotAllowTracks(tracks); z.SetDoNotAllowVias(vias); z.SetDoNotAllowPads(pads)
    z.SetDoNotAllowZoneFills(zones); z.SetDoNotAllowFootprints(footprints)
    o = z.Outline()
    o.NewOutline()
    for p in pts:
        o.Append(V(*p))
    board.Add(z)
    return z


def circle_pts(c, r, n=24):
    return [(c[0] + r * math.cos(2 * math.pi * i / n), c[1] + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def design_rules(board):
    """Board thickness goes into the board; rules and netclasses into the project file.

    KiCad 10's Python bindings cannot reach the PROJECT object (GetProject()
    returns an untyped SWIG pointer), so pcbnew cannot save the .kicad_pro.
    The rules are therefore written into the project JSON directly, under the
    keys KiCad itself uses; KiCad and kicad-cli read them from there.
    """
    board.GetDesignSettings().SetBoardThickness(mm(G.THICKNESS))
    board.SetCopperLayerCount(G.COPPER_LAYERS)
    # U1's own antenna keep-out (RF_Module:Raytac_MDBT50Q) is on all copper layers in the
    # library; the board copy follows the layer count, or DRC reports a library mismatch
    for z in board.FindFootprintByReference("U1").Zones():
        if z.GetLayerSet().CuStack().size() > 1:
            z.SetLayerSet(pcbnew.LSET.AllCuMask())
    types = {"signal": pcbnew.LT_SIGNAL, "power": pcbnew.LT_POWER, "mixed": pcbnew.LT_MIXED}
    for name, role in G.LAYER_ROLES.items():
        board.SetLayerType(board.GetLayerID(name), types[role])
    pro = BOARD.with_suffix(".kicad_pro")
    d = json.loads(pro.read_text())
    R = G.RULES
    rules = d["board"]["design_settings"]["rules"]
    rules.update({
        "min_clearance": R["min_clearance"],
        "min_track_width": R["min_track"],
        "min_via_diameter": R["min_via_diameter"],
        "min_through_hole_diameter": R["min_drill"],
        "min_via_annular_width": R["min_via_annular"],
        "min_hole_to_hole": R["hole_to_hole"],
        "min_hole_clearance": R["hole_clearance"],
        "min_copper_edge_clearance": R["copper_edge"],
        "min_silk_clearance": R["silk_clearance"],
        "min_text_height": R["min_silk_text_height"],
        "min_text_thickness": R["min_silk_text_thickness"],
    })
    ns = d["net_settings"]
    template = next(c for c in ns["classes"] if c["name"] == "Default")
    classes = []
    for prio, (name, v) in enumerate(G.NETCLASSES.items()):
        c = dict(template)
        c.update(name=name, clearance=v["clearance"], track_width=v["track"],
                 via_diameter=v["via"], via_drill=v["drill"])
        c["priority"] = 2147483647 if name == "Default" else prio
        classes.append(c)
    ns["classes"] = classes
    ns["netclass_patterns"] = [{"netclass": name, "pattern": pat}
                               for name, v in G.NETCLASSES.items() if name != "Default"
                               for pat in v["patterns"]]
    pro.write_text(json.dumps(d, indent=2) + "\n")


def place(board):
    missing = []
    for ref, (x, y, rot, side) in PLACEMENT.items():
        f = board.FindFootprintByReference(ref)
        if f is None:
            missing.append(ref)
            continue
        want_back = side == "B"
        if f.IsFlipped() != want_back:
            f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        f.SetPosition(V(x, y))
        f.SetOrientationDegrees(rot)
    if missing:
        raise SystemExit(f"not on the board: {missing}")
    unplaced = sorted(f.GetReference() for f in board.GetFootprints()
                      if f.GetReference() not in PLACEMENT and not f.IsBoardOnly())
    if unplaced:
        raise SystemExit(f"no placement for: {unplaced}")


def hide_extra_fields(board):
    """Only Reference (silk) and Value (fab) stay visible; Datasheet/Description/LCSC fields off."""
    for f in board.GetFootprints():
        for fld in f.GetFields():
            if not (fld.IsReference() or fld.IsValue()):
                fld.SetVisible(False)


def sync_flags(board):
    """Copy the schematic's DNP / BOM / position-file attributes onto the footprints
    (the board update does not carry 'exclude from position files' for DNP parts)."""
    for ref in netlist.components():
        a, f = netlist.attributes(ref), board.FindFootprintByReference(ref)
        f.SetDNP("dnp" in a)
        f.SetExcludedFromBOM("exclude_from_bom" in a)
        f.SetExcludedFromPosFiles("exclude_from_pos_files" in a)


def holes(board):
    lib = str(FPLIB / "MountingHole.pretty")
    for ref, (x, y) in G.HOLES.items():
        f = pcbnew.FootprintLoad(lib, G.HOLE_FOOTPRINT)
        f.SetFPID(pcbnew.LIB_ID("MountingHole", G.HOLE_FOOTPRINT))
        f.SetReference(ref)
        f.SetValue("M2")
        f.SetPosition(V(x, y))
        f.SetBoardOnly(True); f.SetExcludedFromBOM(True); f.SetExcludedFromPosFiles(True)
        f.Reference().SetVisible(False)
        board.Add(f)


def rule_areas(board):
    F, B = pcbnew.F_Cu, pcbnew.B_Cu
    copper = [board.GetLayerID(n) for n in G.LAYER_ROLES]        # all four copper layers
    x0, y0, x1, y1 = G.ANT_KEEPOUT
    rule_area(board, "ANT_KEEPOUT", copper, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)],
              tracks=True, vias=True, pads=True, zones=True, footprints=False)
    # flex fingers outside J1's mouth lie on F.Cu: no vias or exposed pads there (tracks under mask are fine)
    mouth = G.PLACEMENT["J1"][1] - G.J1_MOUTH_DY
    fx0, fx1 = G.FLEX_X
    rule_area(board, "J1_FLEX", (F,), [(fx0, mouth - 2.0), (fx1, mouth - 2.0), (fx1, mouth - 0.05), (fx0, mouth - 0.05)],
              tracks=False, vias=True, pads=True, zones=False, footprints=False)
    x0, y0, x1, y1 = G.BATTERY_AREA
    rule_area(board, "BATTERY_AREA", (B,), [(x0, y0), (x1, y0), (x1, y1), (x0, y1)],
              tracks=False, vias=False, pads=False, zones=False, footprints=False)
    for ref, c in G.HOLES.items():
        rule_area(board, f"{ref}_HEAD", (F, B), circle_pts(c, G.HOLE_HEAD_KEEPOUT_R),
                  tracks=True, vias=True, pads=False, zones=True, footprints=False)
        rule_area(board, f"{ref}_BOSS", (B,), circle_pts(c, G.BOSS_R),
                  tracks=False, vias=False, pads=False, zones=False, footprints=True)
    # Tag-Connect TC2030-NL drawing note 1: no tracks or vias between the pads
    j3 = board.FindFootprintByReference("J3")
    # pad-field rectangle in footprint coordinates, mirrored and rotated with the footprint
    ang = math.radians(j3.GetOrientationDegrees())
    c = j3.GetPosition()
    rpts = []
    for dx, dy in ((-1.27, -0.635), (1.27, -0.635), (1.27, 0.635), (-1.27, 0.635)):
        if j3.IsFlipped():
            dx = -dx
        rx = dx * math.cos(ang) + dy * math.sin(ang)
        ry = -dx * math.sin(ang) + dy * math.cos(ang)
        rpts.append((pcbnew.ToMM(c.x) - G.ORIGIN[0] + rx, pcbnew.ToMM(c.y) - G.ORIGIN[1] + ry))
    rule_area(board, "J3_KEEPOUT", (B if j3.IsFlipped() else F,), rpts,
              tracks=True, vias=True, pads=False, zones=False, footprints=False)


def drawings(board):
    D, C = pcbnew.Dwgs_User, pcbnew.Cmts_User
    # display panel (cap and ledge), active area, flex and fold, spacers (mechanical interface)
    px0, py0, px1, py1 = G.PANEL
    rect(board, D, px0, py0, px1, py1, 0.1)
    segment(board, D, (px0, G.CAP[1]), (px1, G.CAP[1]), 0.05)
    text(board, D, "LEDGE 3.76 (flex bond, higher than the cap back)", px0 + 0.5, (py0 + G.CAP[1]) / 2, 0.6, 0.08,
         justify="left")
    ax0, ay0, ax1, ay1 = G.ACTIVE_AREA
    rect(board, D, ax0, ay0, ax1, ay1, 0.05)
    fx0, fx1 = G.FLEX_X
    rect(board, D, fx0, py0 - G.FOLD_OUTER_MAX, fx1, py0, 0.05)
    text(board, D, "FLEX FOLD", (fx0 + fx1) / 2, py0 - G.FOLD_OUTER_MAX / 2, 0.6, 0.08)
    text(board, D, "OLED panel 26.70 x 19.26 rotated 180 deg, tail edge at the top; active area inside",
         px0 + 0.5, py1 - 0.8, 0.6, 0.08, justify="left")
    for (x0, y0, x1, y1) in G.PANEL_SUPPORTS:
        rect(board, D, x0, y0, x1, y1, 0.05)
        text(board, D, "SPACER %.1f-%.1f" % G.SPACER_H, (x0 + x1) / 2, (y0 + y1) / 2, 0.5, 0.07)
    x0, y0, x1, y1 = G.BATTERY_AREA
    rect(board, C, x0, y0, x1, y1, 0.1)
    text(board, C, "BATTERY_AREA 27 x 22 (back)", (x0 + x1) / 2, y1 - 1.0, 0.8, 0.1)
    for ref, c in G.HOLES.items():
        circle(board, C, c, G.BOSS_R, 0.05)
    for (x, y, r) in G.VIA_SPOTS:          # reserved for Task 7: GND stitching vias (Raytac p.12)
        circle(board, C, (x, y), r, 0.05)
        text(board, C, "GND VIAS", x, y, 0.4, 0.06)
    for (edge, lo, hi) in G.TAB_WINDOWS:    # panel break-off tab windows (Task 7 review)
        x0, y0, x1, y1 = G.tab_rect(edge, lo, hi, G.TAB_COURTYARD, margin=0.0, outside=0.0)
        rect(board, C, x0, y0, x1, y1, 0.05)
        text(board, C, "TAB", (x0 + x1) / 2, (y0 + y1) / 2, 0.5, 0.07)


# ------------------------------------------------------------------ silkscreen
SILK_H, SILK_T, SILK_GAP = 1.0, 0.15, 0.15     # JLCPCB: text >= 1.0 high, line >= 0.15, pad gap 0.15


def _bb(item, grow=0.0):
    """Board-local bounding box; for texts the box of the stroked glyphs (what DRC sees)."""
    b = item.GetEffectiveTextShape().BBox() if hasattr(item, "GetEffectiveTextShape") else item.GetBoundingBox()
    return (pcbnew.ToMM(b.GetLeft()) - G.ORIGIN[0] - grow, pcbnew.ToMM(b.GetTop()) - G.ORIGIN[1] - grow,
            pcbnew.ToMM(b.GetRight()) - G.ORIGIN[0] + grow, pcbnew.ToMM(b.GetBottom()) - G.ORIGIN[1] + grow)


def _hit(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def _inside_outline(bb, inset=SILK_GAP):
    w, h, r = G.BOARD_W, G.BOARD_H, G.CORNER_R
    for x, y in ((bb[0], bb[1]), (bb[2], bb[1]), (bb[0], bb[3]), (bb[2], bb[3])):
        if not (inset <= x <= w - inset and inset <= y <= h - inset):
            return False
        cx = min(max(x, r), w - r); cy = min(max(y, r), h - r)
        if math.hypot(x - cx, y - cy) > r - inset:
            return False
    return True


class SilkSpace:
    """Bounding boxes already taken on one side's silkscreen (pads, footprint silk, texts, holes)."""

    def __init__(self, board, side):
        self.side = side
        silk = pcbnew.F_SilkS if side == "F" else pcbnew.B_SilkS
        cu = pcbnew.F_Cu if side == "F" else pcbnew.B_Cu
        self.boxes = []
        for f in board.GetFootprints():
            for p in f.Pads():
                if p.IsOnLayer(cu) or p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                    self.boxes.append(_bb(p, SILK_GAP))
            for g in f.GraphicalItems():
                if g.GetLayer() == silk and g.IsVisible() if hasattr(g, "IsVisible") else g.GetLayer() == silk:
                    self.boxes.append(_bb(g, SILK_GAP))
        for d in board.GetDrawings():
            if d.GetLayer() == silk:
                self.boxes.append(_bb(d, SILK_GAP))

    def free(self, bb):
        return _inside_outline(bb) and not any(_hit(bb, o) for o in self.boxes)


def _candidates(box, w, h):
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    for gap in (0.12, 0.5, 1.0):
        yield cx, y0 - h / 2 - gap, 0          # above
        yield cx, y1 + h / 2 + gap, 0          # below
        yield x0 - w / 2 - gap, cy, 0          # left
        yield x1 + w / 2 + gap, cy, 0          # right
        yield x0 - h / 2 - gap, cy, 90         # left, vertical
        yield x1 + h / 2 + gap, cy, 90         # right, vertical
        for d in (-0.25, 0.25, -0.5, 0.5, -0.75, 0.75):   # slide along the sides
            yield cx + d * max(x1 - x0, w), y0 - h / 2 - gap, 0
            yield cx + d * max(x1 - x0, w), y1 + h / 2 + gap, 0
            yield x0 - h / 2 - gap, cy + d * max(y1 - y0, w), 90
            yield x1 + h / 2 + gap, cy + d * max(y1 - y0, w), 90
    yield cx, cy, 90                           # last resort: inside the part, between its pads
    yield cx, cy, 0


def _try_place(space, t, box, extra=()):
    for x, y, ang in list(extra) + list(_candidates(box, *_text_size(t))):
        t.SetTextAngleDegrees(ang)
        t.SetPosition(V(x, y))
        bb = _bb(t)
        if space.free(bb):
            space.boxes.append(_bb(t, SILK_GAP))
            return True
    return False


def _text_size(t):
    t.SetTextAngleDegrees(0)
    bb = _bb(t)
    return bb[2] - bb[0], bb[3] - bb[1]


def _courtyard_box(f):
    c = f.GetCourtyard(pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd).BBox()
    return (pcbnew.ToMM(c.GetLeft()) - G.ORIGIN[0], pcbnew.ToMM(c.GetTop()) - G.ORIGIN[1],
            pcbnew.ToMM(c.GetRight()) - G.ORIGIN[0], pcbnew.ToMM(c.GetBottom()) - G.ORIGIN[1])


def _pad(f, num):
    p = next(p for p in f.Pads() if p.GetNumber() == num)
    return pcbnew.ToMM(p.GetPosition().x) - G.ORIGIN[0], pcbnew.ToMM(p.GetPosition().y) - G.ORIGIN[1]


def imu_axes(board):
    """U2 +X and +Y unit vectors in board-local coordinates (BMI270 DS p.144 axis drawing:
    +X points from the package centre toward pins 12-14, +Y toward pins 1-4)."""
    f = board.FindFootprintByReference("U2")
    c = pcbnew.ToMM(f.GetPosition().x) - G.ORIGIN[0], pcbnew.ToMM(f.GetPosition().y) - G.ORIGIN[1]
    def toward(nums):
        ps = [_pad(f, n) for n in nums]
        v = (sum(p[0] for p in ps) / len(ps) - c[0], sum(p[1] for p in ps) / len(ps) - c[1])
        n = math.hypot(*v)
        return v[0] / n, v[1] / n
    return c, toward(("12", "13", "14")), toward(("1", "2", "3", "4"))


def silkscreen(board):
    spaces = {"F": SilkSpace(board, "F"), "B": SilkSpace(board, "B")}
    layer = {"F": pcbnew.F_SilkS, "B": pcbnew.B_SilkS}

    # 1. board marking (front, under the panel: readable with the panel lifted)
    for s_, x, y, size in G.BOARD_MARKING:
        t = text(board, layer["F"], s_, x, y, size, SILK_T if size >= 1.0 else 0.12)
        spaces["F"].boxes.append(_bb(t, SILK_GAP))

    # 2. IMU axis arrow on the back next to U2
    c, ex, ey = imu_axes(board)
    f = board.FindFootprintByReference("U2")
    cb = _courtyard_box(f)
    half = max(cb[2] - cb[0], cb[3] - cb[1]) / 2
    a = (c[0] + ex[0] * (half + 0.3), c[1] + ex[1] * (half + 0.3))
    tip = (a[0] + ex[0] * 2.2, a[1] + ex[1] * 2.2)
    nx, ny = -ex[1], ex[0]
    for p, q in ((a, tip), (tip, (tip[0] - ex[0] * 0.7 + nx * 0.45, tip[1] - ex[1] * 0.7 + ny * 0.45)),
                 (tip, (tip[0] - ex[0] * 0.7 - nx * 0.45, tip[1] - ex[1] * 0.7 - ny * 0.45))):
        segment(board, layer["B"], p, q, SILK_T)
    spaces["B"].boxes.append((min(a[0], tip[0]) - 0.6, min(a[1], tip[1]) - 0.6, max(a[0], tip[0]) + 0.6,
                              max(a[1], tip[1]) + 0.6))
    lab = (tip[0] + ex[0] * 1.2, tip[1] + ex[1] * 1.2)
    t = text(board, layer["B"], "+X", lab[0], lab[1], SILK_H, SILK_T)
    if not _try_place(spaces["B"], t, (tip[0] - 0.3, tip[1] - 0.3, tip[0] + 0.3, tip[1] + 0.3),
                      extra=[(lab[0], lab[1], 0)]):
        raise SystemExit("no room for the +X label at U2")

    # 3. connector labels next to their pads
    for ref, pad, s_ in G.PAD_LABELS:
        f = board.FindFootprintByReference(ref)
        side = "B" if f.IsFlipped() else "F"
        px, py = _pad(f, pad)
        p = next(p for p in f.Pads() if p.GetNumber() == pad)
        t = text(board, layer[side], s_, px, py, SILK_H, SILK_T)
        if not _try_place(spaces[side], t, _bb(p)):
            board.Remove(t); _GRAVEYARD.append(t)
            print(f"WARNING: no room for label {s_!r} at {ref} pad {pad}")
    for ref, s_ in G.PART_LABELS:
        f = board.FindFootprintByReference(ref)
        side = "B" if f.IsFlipped() else "F"
        t = text(board, layer[side], s_, 0, 0, SILK_H, SILK_T)
        if not _try_place(spaces[side], t, _courtyard_box(f)):
            board.Remove(t); _GRAVEYARD.append(t)
            print(f"WARNING: no room for label {s_!r} at {ref}")

    # 4. reference designators: on the silkscreen where they fit at 1.0 mm,
    #    otherwise hidden (the footprint's ${REFERENCE} on the Fab layer stays)
    hidden = []
    fps = sorted((f for f in board.GetFootprints() if not f.IsBoardOnly()),
                 key=lambda f: -(lambda b: (b[2] - b[0]) * (b[3] - b[1]))(_courtyard_box(f)))
    for f in fps:
        side = "B" if f.IsFlipped() else "F"
        r = f.Reference()
        r.SetVisible(True)
        r.SetLayer(layer[side]); r.SetMirrored(side == "B")
        r.SetTextSize(pcbnew.VECTOR2I(mm(SILK_H), mm(SILK_H))); r.SetTextThickness(mm(SILK_T))
        r.SetKeepUpright(False)
        if not _try_place(spaces[side], r, _courtyard_box(f)):
            r.SetVisible(False)
            hidden.append(f.GetReference())
    return hidden


def custom_rules():
    """Project DRC rules (KiCad reads <project>.kicad_dru)."""
    BOARD.with_suffix(".kicad_dru").write_text(G.CUSTOM_RULES)


def dsbga_mask(board):
    """0.025 mm solder-mask expansion on the DSBGA lands, in the project library
    (so the board stays equal to its library footprint) and on the board."""
    margin = mm(G.DSBGA_MASK_MARGIN)
    for ref in G.DSBGA_REFS:
        f = board.FindFootprintByReference(ref)
        name = str(f.GetFPID().GetLibItemName())
        lib = pcbnew.FootprintLoad(str(PROJECT_FPLIB), name)
        if any(p.GetNumber() and p.GetLocalSolderMaskMargin() != margin for p in lib.Pads()):
            for p in lib.Pads():
                if p.GetNumber():
                    p.SetLocalSolderMaskMargin(margin)
            pcbnew.FootprintSave(str(PROJECT_FPLIB), lib)
            _GRAVEYARD.append(lib)
            print("library footprint updated:", name)
        for p in f.Pads():
            if p.GetNumber():
                p.SetLocalSolderMaskMargin(margin)


def refuse_if_unsafe(board, force, project=PROJECT):
    locks = sorted(p.name for p in project.glob("*.lck") if p.name.endswith((".kicad_pcb.lck", ".kicad_sch.lck")))
    if locks:
        raise SystemExit(f"refusing: KiCad editor open ({', '.join(locks)}); close it first")
    n = len(board.GetTracks())
    if n and not force:
        raise SystemExit(f"refusing: the board has {n} tracks/vias and placing would tear them up; "
                         "pass --force to place anyway")


def main():
    force = "--force" in sys.argv[1:]
    board = pcbnew.LoadBoard(str(BOARD))
    refuse_if_unsafe(board, force)
    remove_owned(board)
    outline(board)
    design_rules(board)
    place(board)
    sync_flags(board)
    hide_extra_fields(board)
    dsbga_mask(board)
    holes(board)
    rule_areas(board)
    drawings(board)
    hidden = silkscreen(board)
    custom_rules()
    board.BuildConnectivity()
    pcbnew.SaveBoard(str(BOARD), board)
    print("saved", BOARD)
    print("reference designators only on the Fab layer:", " ".join(sorted(hidden)) or "none")


if __name__ == "__main__":
    main()
