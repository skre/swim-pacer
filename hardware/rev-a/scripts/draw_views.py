# SPDX-FileCopyrightText: 2026 Stefan Kremer
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Drawings for the enclosure and the placement review (Task 6).

    $KIPY scripts/draw_views.py

writes into hardware/rev-a/out/:
  fit-side.svg       dimensioned side view: board, J1, panel, folded flex (fit model numbers)
  fit-plan.svg       dimensioned plan view (front): outline, holes, panel, active area,
                     buttons, LED, U1 and antenna keep-out, battery area (back)
  placement-front.svg, placement-back.svg   kicad-cli plots of both sides
  fab-front.pdf, fab-back.pdf               Fab-layer assembly drawings (back mirrored)
  routed-{F,In1,In2,B}_Cu.svg               one plot per copper layer (Task 7)
  routed-front.svg, routed-back.svg         copper + silk + mask per side, back mirrored (Task 7)
"""
from __future__ import annotations

import html
import math
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
PROJECT = HERE.parent
OUT = PROJECT / "out"
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(PROJECT / "checks"))
import geometry as G  # noqa: E402
import fit_model as F  # noqa: E402

KCLI = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
S = 20.0  # px per mm


class Svg:
    def __init__(self, w, h, ox, oy):
        self.w, self.h, self.ox, self.oy = w, h, ox, oy
        self.items = []

    def p(self, x, y):
        return (self.ox + x) * S, (self.oy + y) * S

    def rect(self, x0, y0, x1, y1, stroke="#000", fill="none", dash=None, sw=1.5):
        (a, b), (c, d) = self.p(x0, y0), self.p(x1, y1)
        da = f' stroke-dasharray="{dash}"' if dash else ""
        self.items.append(f'<rect x="{min(a, c):.1f}" y="{min(b, d):.1f}" width="{abs(c - a):.1f}" '
                          f'height="{abs(d - b):.1f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{da}/>')

    def line(self, x0, y0, x1, y1, stroke="#000", sw=1.5, dash=None):
        (a, b), (c, d) = self.p(x0, y0), self.p(x1, y1)
        da = f' stroke-dasharray="{dash}"' if dash else ""
        self.items.append(f'<line x1="{a:.1f}" y1="{b:.1f}" x2="{c:.1f}" y2="{d:.1f}" stroke="{stroke}" '
                          f'stroke-width="{sw}"{da}/>')

    def path(self, d, stroke="#000", sw=1.5, fill="none"):
        self.items.append(f'<path d="{d}" stroke="{stroke}" stroke-width="{sw}" fill="{fill}"/>')

    def circle(self, x, y, r, stroke="#000", fill="none", sw=1.5):
        a, b = self.p(x, y)
        self.items.append(f'<circle cx="{a:.1f}" cy="{b:.1f}" r="{r * S:.1f}" stroke="{stroke}" fill="{fill}" '
                          f'stroke-width="{sw}"/>')

    def text(self, x, y, s, size=11, anchor="start", fill="#000"):
        a, b = self.p(x, y)
        self.items.append(f'<text x="{a:.1f}" y="{b:.1f}" font-family="sans-serif" font-size="{size}" '
                          f'text-anchor="{anchor}" fill="{fill}">{html.escape(s)}</text>')

    def dim(self, x0, y0, x1, y1, label, off=1.0, size=10):
        """Dimension line between two points, offset perpendicular by `off` mm."""
        dx, dy = x1 - x0, y1 - y0
        n = math.hypot(dx, dy) or 1
        nx, ny = -dy / n * off, dx / n * off
        a0, b0, a1, b1 = x0 + nx, y0 + ny, x1 + nx, y1 + ny
        self.line(x0, y0, a0, b0, "#888", 0.7)
        self.line(x1, y1, a1, b1, "#888", 0.7)
        self.line(a0, b0, a1, b1, "#c00", 0.9)
        self.text((a0 + a1) / 2 + nx * 0.4, (b0 + b1) / 2 + ny * 0.4 + 0.15, label, size, "middle", "#c00")

    def save(self, path):
        body = "\n".join(self.items)
        path.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w * S:.0f}" '
                        f'height="{self.h * S:.0f}" viewBox="0 0 {self.w * S:.0f} {self.h * S:.0f}">\n'
                        f'<rect width="100%" height="100%" fill="#fff"/>\n{body}\n</svg>\n')


def side_view():
    """Section along y through J1 (x = J1 centre), seen from -x: the tail edge (top of
    the board in the user's view) is on the left. Vertical scale x4."""
    V = 4.0                                     # vertical exaggeration
    jx, jy = G.PLACEMENT["J1"][:2]
    y_edge = G.TAIL_EDGE_Y
    y_mouth = jy - F.J1_MOUTH_DY
    d = y_mouth - y_edge
    z_back = sum(G.SPACER_H) / 2                # nominal spacer height
    z_exit = z_back + F.EXIT_ABOVE_BACK
    z_in = F.ENTRY_Z[1]
    r = (z_exit - z_in) / 2
    tail, ins = F.TAIL[1], sum(F.INSERT) / 2
    s1, s2 = F.fold(tail, r, ins, d)
    y_far = G.PANEL[3]
    x_left = y_edge - 5.0                       # drawing starts 5 mm before the tail edge
    svg = Svg(y_far - x_left + 16, 27, -x_left, 0)
    ZB = 19.0                                   # drawing y of z = 0

    def P(y, z):                                # board y, height z -> drawing coords (mm)
        return y, ZB - z * V

    def L(y0, z0, y1, z1, **k):
        svg.line(*P(y0, z0), *P(y1, z1), **k)

    def R(y0, z0, y1, z1, **k):
        svg.rect(*P(y0, z0), *P(y1, z1), **k)

    def T(y, z, s_, size=10, **k):
        svg.text(*P(y, z), s_, size, **k)

    # board and J1
    R(max(0.0, x_left), 0, y_far + 1.0, -G.THICKNESS, fill="#cfe3c8", stroke="#4a7")
    T(y_far - 4.0, -0.55, "PCB 0.8", 10)
    L(0, 0.0, 0, -G.THICKNESS, stroke="#4a7", sw=2.5)
    T(0.1, -1.25, "board edge", 9)
    R(y_mouth, 0, y_mouth + 3.8, F.J1_H, fill="#ddd")
    T(y_mouth + 0.2, 0.25, "J1 (1.0)", 9)
    # spacers: the far one lies in this section, the two beside J1 do not (dashed)
    for (x0, y0, x1, y1) in G.PANEL_SUPPORTS:
        if x0 <= jx <= x1:
            R(y0, 0, y1, z_back, fill="#fd9", stroke="#a80")
            T(y0, -0.3 - 0.0, "spacer %.1f-%.1f" % G.SPACER_H, 9)
        else:
            R(y0, 0, y1, z_back, stroke="#a80", dash="4,3")
    T(G.PANEL_SUPPORTS[0][1], -0.3, "spacers beside J1 (other x), dashed", 9)
    # panel: cap (back, on the spacers), substrate with the ledge, polarizer
    cap_y0 = G.CAP[1]
    R(cap_y0, z_back, y_far, z_back + F.CAP_T, fill="#bcd", stroke="#36a")
    R(y_edge, z_back + F.CAP_T, y_far, z_back + F.GLASS, fill="#cde", stroke="#36a")
    R(y_edge + 0.3, z_back + F.GLASS, y_far, z_back + F.GLASS + F.POLARIZER, fill="#eef", stroke="#36a")
    T(cap_y0 + 4.0, z_back + 0.2, "cap 15.5 (back face, on the spacers)", 9)
    T(cap_y0 + 6.0, z_back + F.CAP_T + 0.2, "substrate (glass 1.4 total)", 9)
    T(y_edge + 0.6, z_back + F.CAP_T + 0.2, "ledge 3.76", 9)
    # flex centreline: from under the ledge out over the edge, bend, lower run into J1
    ya, za = svg.p(*P(y_edge + 1.2, z_exit))
    yb, zb = svg.p(*P(y_edge - s1, z_exit))
    yc, zc = svg.p(*P(y_edge - s1, z_in))
    yd, zd = svg.p(*P(y_mouth + ins, z_in))
    svg.path(f"M {ya:.1f} {za:.1f} L {yb:.1f} {zb:.1f} "
             f"A {r * S:.1f} {r * V * S:.1f} 0 0 0 {yc:.1f} {zc:.1f} L {yd:.1f} {zd:.1f}", "#d60", 2.5)
    stiff0 = y_mouth + ins - F.STIFFENER[1]
    L(stiff0, z_in, y_mouth + ins, z_in, stroke="#000", sw=5)
    T(stiff0, z_in - 0.35, "stiffener 4.5", 9)
    # dimensions
    svg.dim(*P(y_edge, -G.THICKNESS), *P(y_mouth, -G.THICKNESS), f"{d:.2f} tail edge to J1 mouth", off=2.4)
    outer = s1 + r + F.FLEX_T / 2
    ztop = z_back + F.GLASS + F.POLARIZER
    svg.dim(*P(y_edge - outer, ztop), *P(y_edge, ztop), f"fold {outer:.2f} (<= {G.FOLD_OUTER_MAX})", off=-2.0)
    T(y_edge - s1 - r - 1.0, z_exit + 0.45, f"r = {r:.2f}", 9)
    for z, lab in ((0, "z 0.00 board top"), (F.J1_H, f"{F.J1_H:.2f} J1 top"),
                   (z_back, f"{z_back:.2f} cap back / spacers ({G.SPACER_H[0]:.1f}-{G.SPACER_H[1]:.1f})"),
                   (z_back + F.GLASS, f"{z_back + F.GLASS:.2f} glass top"),
                   (z_back + F.GLASS + F.POLARIZER, f"{z_back + F.GLASS + F.POLARIZER:.2f} polarizer"),
                   (F.SWITCH_TOP, "3.40 switch stem top (not in this section)")):
        L(y_far + 1.2, z, y_far + 1.8, z, stroke="#888", sw=0.8)
        T(y_far + 2.0, z - 0.03, lab, 10)
    svg.text(x_left + 0.5, 1.2, "Side view through J1 (x = %.2f), looking from -x; tail edge (top of the board) "
             "on the left; heights x4" % jx, 13)
    svg.text(x_left + 0.5, 2.2, f"Flex centreline orange (nominal: tail {tail}, insertion {ins:.2f}, entry z {z_in}); "
             f"exit {F.EXIT_ABOVE_BACK:.2f} above the cap back under the ledge (estimate)", 10)
    svg.text(x_left + 0.5, 3.1, "The panel rests on the spacers under its cap only, never on J1 "
             "(Hirose FH34SRJ p.9).", 10)
    svg.save(OUT / "fit-side.svg")


def plan_view():
    svg = Svg(G.BOARD_W + 36, G.BOARD_H + 13, 6, 7)
    w, h, r = G.BOARD_W, G.BOARD_H, G.CORNER_R
    (a, b) = svg.p(0, 0)
    svg.items.append(f'<rect x="{a:.1f}" y="{b:.1f}" width="{w * S:.1f}" height="{h * S:.1f}" rx="{r * S:.1f}" '
                     f'fill="#e8f3e4" stroke="#4a7" stroke-width="2"/>')
    ak = G.ANT_KEEPOUT
    svg.rect(0, 0, ak[2], G.BOARD_H, stroke="#c00", fill="#fdd", dash="6,4")
    svg.text(0.3, 29.0, "ANT_KEEPOUT", 9, fill="#c00")
    svg.rect(*G.BATTERY_AREA, stroke="#888", dash="3,3")
    svg.text(G.BATTERY_AREA[0] + 0.3, G.BATTERY_AREA[3] + 0.0, "battery 27 x 22 (back)", 9, fill="#666")
    svg.rect(*G.U1_BODY, stroke="#333", fill="#ccc")
    svg.text((G.U1_BODY[0] + G.U1_BODY[2]) / 2 + 1.0, G.PLACEMENT["U1"][1], "U1 (2.05)", 11, "middle")
    for (x, y, rr) in G.VIA_SPOTS:
        svg.circle(x, y, rr, "#a0a")
    svg.rect(*G.PANEL, stroke="#36a", fill="#cde")
    svg.rect(*G.LEDGE, stroke="#36a", fill="#b8cce4")
    svg.text(G.PANEL[0] + 0.4, G.LEDGE[3] - 0.9, "ledge 3.76 (flex bond)", 9, fill="#36a")
    svg.rect(*G.ACTIVE_AREA, stroke="#36a", fill="#fff", dash="4,3")
    for (x0, y0, x1, y1) in G.PANEL_SUPPORTS:
        svg.rect(x0, y0, x1, y1, stroke="#a80", fill="#fd9", dash="2,2")
    ax = (G.ACTIVE_AREA[0] + G.ACTIVE_AREA[2]) / 2
    ay = (G.ACTIVE_AREA[1] + G.ACTIVE_AREA[3]) / 2
    svg.circle(ax, ay, 0.3, "#36a", "#36a")
    svg.text(ax, ay - 0.6, f"active area centre ({ax:.2f}, {ay:.2f})", 10, "middle")
    svg.rect(G.FLEX_X[0], G.PANEL[1] - G.FOLD_OUTER_MAX, G.FLEX_X[1], G.PANEL[1], stroke="#d60", dash="3,2")
    svg.text((G.FLEX_X[0] + G.FLEX_X[1]) / 2, G.PANEL[1] - 0.8, "flex fold", 9, "middle", "#d60")
    jx, jy = G.PLACEMENT["J1"][:2]
    svg.rect(jx - 8.55, jy - 1.83, jx + 8.55, jy + 1.95, stroke="#333", fill="#ddd")
    svg.text(jx, jy + 0.4, "J1 (opening up)", 9, "middle")
    for ref in ("SW1", "SW2", "SW3"):
        x, y = G.PLACEMENT[ref][:2]
        svg.rect(x - 3.1, y - 3.1, x + 3.1, y + 3.1, stroke="#333", fill="#eee")
        svg.circle(x, y, 1.45, "#333")
        svg.text(x, y + 0.35, ref, 10, "middle")
    x, y = G.PLACEMENT["D1"][:2]
    svg.circle(x, y, 0.5, "#c00", "#f88")
    svg.text(x + 0.8, y - 0.9, f"D1 ({x}, {y})", 9)
    for ref, (x, y) in G.HOLES.items():
        svg.circle(x, y, 1.1, "#000", "#fff")
        svg.circle(x, y, G.BOSS_R, "#888")
        svg.text(x + 2.7, y + 0.3, f"{ref} ({x}, {y})", 9)
    jx3, jy3 = G.PLACEMENT["J3"][:2]
    for dx, dy in ((0, 2.54), (-1.02, -2.54), (1.02, -2.54)):
        svg.circle(jx3 + dx, jy3 + dy, 0.5, "#000", "#000")
    svg.text(jx3 - 1.8, jy3 + 0.3, "J3", 9)
    # dimensions from the board's top-left corner
    svg.dim(0, 0, G.BOARD_W, 0, f"{G.BOARD_W:.0f}", off=-3.8)
    svg.dim(0, 0, 0, G.BOARD_H, f"{G.BOARD_H:.0f}", off=2.5)
    svg.dim(0, G.PANEL[3], G.PANEL[0], G.PANEL[3], f"{G.PANEL[0]}", off=0.6)
    svg.dim(G.PANEL[0], G.PANEL[3], G.PANEL[2], G.PANEL[3], f"panel {G.PANEL_W}", off=-1.4)
    svg.dim(G.PANEL[2], G.PANEL[1], G.PANEL[2], G.PANEL[3], f"{G.PANEL_H}", off=-0.7)
    svg.dim(G.BOARD_W, 0, G.BOARD_W, G.PANEL[1], f"{G.PANEL[1]}", off=-2.2)
    xs = [G.PLACEMENT[r][0] for r in ("SW1", "SW2", "SW3")]
    yb = G.BOARD_H + 0.3
    svg.dim(xs[0], yb, xs[1], yb, "12.0", off=1.2)
    svg.dim(xs[1], yb, xs[2], yb, "12.0", off=1.2)
    tx = G.BOARD_W + 5.0
    for i, s_ in enumerate(["Plan view, front (display side) as the user",
                            "sees it; board-local mm, origin top-left,",
                            "x right, y down.",
                            f"Panel {G.PANEL[0]:.2f}..{G.PANEL[2]:.2f} x {G.PANEL[1]:.2f}..{G.PANEL[3]:.2f},",
                            "  rotated 180 deg, flex from its top edge",
                            f"Active area {G.ACTIVE_AREA[0]:.2f}..{G.ACTIVE_AREA[2]:.2f} x "
                            f"{G.ACTIVE_AREA[1]:.2f}..{G.ACTIVE_AREA[3]:.2f}",
                            "Buttons (stem centres), left to right:",
                            "  " + ", ".join(f"{r} ({G.PLACEMENT[r][0]}, {G.PLACEMENT[r][1]})" for r in ("SW1", "SW2")),
                            f"  SW3 ({G.PLACEMENT['SW3'][0]}, {G.PLACEMENT['SW3'][1]})",
                            "Holes M2: 2.2 NPTH; boss r 2.5 on the back",
                            f"Antenna keep-out x <= {G.ANT_KEEPOUT[2]:.2f}, all 4 layers",
                            f"Flex fold (orange) up to {G.FOLD_OUTER_MAX} above the panel",
                            "Spacers (yellow) %.1f-%.1f under the cap" % G.SPACER_H,
                            "J3 guide holes (black dots) come through",
                            "  to the front: keep the lid clear there",
                            "Magenta: reserved GND via spots (Task 7)"]):
        svg.text(tx, 1 + i * 1.1, s_, 10)
    svg.save(OUT / "fit-plan.svg")


def placement_plots():
    pcb = str(PROJECT / "swim-pacer-rev-a.kicad_pcb")
    for side, extra in (("F", []), ("B", ["--mirror"])):
        name = "front" if side == "F" else "back"
        subprocess.run([KCLI, "pcb", "export", "svg", "--layers",
                        f"Edge.Cuts,{side}.Cu,{side}.Silkscreen,{side}.Courtyard,Dwgs.User,Cmts.User",
                        "--mode-single", "--exclude-drawing-sheet", "--fit-page-to-board", *extra,
                        "-o", str(OUT / f"placement-{name}.svg"), pcb], check=True, capture_output=True)
        # assembly drawing: Fab layer (outlines, ${REFERENCE}) of each side
        subprocess.run([KCLI, "pcb", "export", "pdf", "--layers", f"Edge.Cuts,{side}.Fab", "--mode-single",
                        "--sketch-pads-on-fab-layers", "--exclude-value", "--black-and-white", *extra,
                        "-o", str(OUT / f"fab-{name}.pdf"), pcb], check=True, capture_output=True)


def routed_plots():
    """Task 7: one SVG per copper layer (with outline and pads), plus front/back views (back mirrored)."""
    pcb = str(PROJECT / "swim-pacer-rev-a.kicad_pcb")
    common = ["--mode-single", "--exclude-drawing-sheet", "--fit-page-to-board"]
    for layer in ("F.Cu", "In1.Cu", "In2.Cu", "B.Cu"):
        subprocess.run([KCLI, "pcb", "export", "svg", "--layers", f"Edge.Cuts,{layer}", *common,
                        "-o", str(OUT / f"routed-{layer.replace('.', '_')}.svg"), pcb], check=True, capture_output=True)
    for side, extra in (("F", []), ("B", ["--mirror"])):
        name = "front" if side == "F" else "back"
        subprocess.run([KCLI, "pcb", "export", "svg", "--layers",
                        f"Edge.Cuts,{side}.Cu,{side}.Silkscreen,{side}.Mask", *common, *extra,
                        "-o", str(OUT / f"routed-{name}.svg"), pcb], check=True, capture_output=True)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    side_view()
    plan_view()
    placement_plots()
    routed_plots()
    print("wrote", ", ".join(p.name for p in sorted(OUT.glob("*.svg")) + sorted(OUT.glob("fab-*.pdf"))))
