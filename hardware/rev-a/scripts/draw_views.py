# SPDX-FileCopyrightText: 2026 Stefan Kremer
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Drawings for the enclosure and the placement review (Task 6).

    $KIPY scripts/draw_views.py

writes into hardware/rev-a/out/:
  fit-side.svg       dimensioned side view: board, J1, panel, folded flex (fit model numbers)
  fit-plan.svg       dimensioned plan view (front): outline, holes, panel, active area,
                     buttons, LED, U1 and antenna keep-out, battery area (back)
  placement-front.svg, placement-back.svg   kicad-cli plots of both sides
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
    """Section along y through J1 (x = J1 centre), looking from +x. Vertical scale x4."""
    V = 4.0                                     # vertical exaggeration
    jx, jy = G.PLACEMENT["J1"][:2]
    y_edge = G.PANEL[3]
    y_mouth = jy + F.J1_MOUTH_DY
    z_back = F.J1_H
    z_exit = z_back + F.EXIT_ABOVE_BACK
    z_in = F.ENTRY_Z[1]
    r = (z_exit - z_in) / 2
    s1 = F.GLUE_BEAD
    svg = Svg(36, 24, 2 - G.PANEL[1] + 2, 0)

    def P(y, z):                                # board y, height z -> drawing coords
        return y, 16 - z * V

    def L(y0, z0, y1, z1, **k):
        svg.line(*P(y0, z0), *P(y1, z1), **k)

    def R(y0, z0, y1, z1, **k):
        svg.rect(*P(y0, z0), *P(y1, z1), **k)

    R(G.PANEL[1] - 2, 0, y_edge + 3, -G.THICKNESS, fill="#cfe3c8", stroke="#4a7")
    svg.text(*P(G.PANEL[1] - 1.8, -0.55), "PCB 0.8", 10)
    jy0, jy1 = jy - 1.95, jy + 1.83
    R(jy0, 0, jy1, F.J1_H, fill="#ddd")
    svg.text(*P(jy0, F.J1_H + 0.12), "J1 FH34SRJ (1.0)", 10)
    R(G.PANEL[1], z_back, y_edge, z_back + F.GLASS, fill="#cde", stroke="#36a")
    R(G.PANEL[1], z_back + F.GLASS, y_edge - 0.3, z_back + F.GLASS + F.POLARIZER, fill="#eef", stroke="#36a")
    svg.text(*P(G.PANEL[1] + 0.5, z_back + 0.45), "glass 1.4 (panel 19.26)", 10)
    for (x0, y0, x1, y1) in G.PANEL_SUPPORTS[:1]:
        R(y0, 0, y1, z_back, fill="#fd9", stroke="#a80")
        svg.text(*P(y0, -0.35), "foam 1.0", 9)
    # flex centreline: upper run, bend, lower run into J1
    ya, za = P(y_edge, z_exit)
    yb, zb = P(y_edge + s1, z_exit)
    yc, zc = P(y_edge + s1, z_in)
    yd, zd = P(y_mouth - 1.75, z_in)
    svg.path(f"M {ya * S:.1f} {za * S:.1f} L {yb * S:.1f} {zb * S:.1f} "
             f"A {r * S:.1f} {r * V * S:.1f} 0 0 1 {yc * S:.1f} {zc * S:.1f} L {yd * S:.1f} {zd * S:.1f}",
             "#d60", 2.5)
    stiff_end = y_mouth - 1.75 + 4.5
    L(y_mouth - 1.75, z_in, stiff_end, z_in, stroke="#000", sw=5)
    svg.text(*P(stiff_end - 3.5, z_in - 0.2), "stiffener 4.5", 9)
    # dimensions
    svg.dim(*P(y_mouth, 0), *P(y_edge, 0), f"{y_edge - y_mouth:.2f} mouth to panel edge", off=-3)
    svg.dim(*P(y_edge, 0), *P(y_edge + s1 + r + F.FLEX_T / 2, 0), "fold <= 1.81", off=-5.5)
    svg.text(*P(y_edge + 2.2, z_in - 0.35), f"r = {r:.2f} (0.43..0.57)", 10)
    for z, lab in ((0, "z 0 board top"), (F.J1_H, "1.00 J1 top / panel back"),
                   (z_back + F.GLASS, "2.40 glass top"), (z_back + F.GLASS + F.POLARIZER, "2.60 polarizer"),
                   (F.U1_TOP[0], "2.05 U1 top (2.25 max), not in this section"),
                   (F.SWITCH_TOP, "3.40 switch stem top, not in this section")):
        L(y_edge + 3.2, z, y_edge + 3.8, z, stroke="#888", sw=0.8)
        svg.text(*P(y_edge + 4.0, z - 0.03), lab, 10)
    svg.text(*P(G.PANEL[1] - 1.8, 4.7), "Side view through J1 (x = %.2f), looking from +x; heights x4" % jx, 13)
    svg.text(*P(G.PANEL[1] - 1.8, 4.3), "Flex centreline orange: exit 0.55 above panel back (estimate), "
             "J1 entry 0.55 (estimate, 0.40-0.70)", 10)
    svg.save(OUT / "fit-side.svg")


def plan_view():
    svg = Svg(G.BOARD_W + 26, G.BOARD_H + 10, 4, 4)
    w, h, r = G.BOARD_W, G.BOARD_H, G.CORNER_R
    (a, b) = svg.p(0, 0)
    svg.items.append(f'<rect x="{a:.1f}" y="{b:.1f}" width="{w * S:.1f}" height="{h * S:.1f}" rx="{r * S:.1f}" '
                     f'fill="#e8f3e4" stroke="#4a7" stroke-width="2"/>')
    svg.rect(*G.ANT_KEEPOUT[:2], G.BOARD_W, G.BOARD_H, stroke="#c00", fill="#fdd", dash="6,4")
    svg.text(G.ANT_KEEPOUT[0] + 0.3, 29.0, "ANT_KEEPOUT", 10, fill="#c00")
    svg.rect(*G.BATTERY_AREA, stroke="#888", dash="3,3")
    svg.text(G.BATTERY_AREA[0] + 0.3, G.BATTERY_AREA[3] - 0.4, "battery 27 x 22 (back)", 10, fill="#666")
    u1x, u1y = G.PLACEMENT["U1"][:2]
    svg.rect(G.U1_END_X - 15.5, u1y - 5.25, G.U1_END_X, u1y + 5.25, stroke="#333", fill="#ccc")
    svg.text(u1x - 4, u1y, "U1 (2.05)", 11)
    svg.rect(*G.PANEL, stroke="#36a", fill="#cde")
    svg.rect(*G.ACTIVE_AREA, stroke="#36a", fill="#fff", dash="4,3")
    ax = (G.ACTIVE_AREA[0] + G.ACTIVE_AREA[2]) / 2
    ay = (G.ACTIVE_AREA[1] + G.ACTIVE_AREA[3]) / 2
    svg.circle(ax, ay, 0.3, "#36a", "#36a")
    svg.text(ax, ay - 0.6, f"active area centre ({ax:.2f}, {ay:.2f})", 10, "middle")
    svg.rect(G.FLEX_X[0], G.PANEL[3], G.FLEX_X[1], G.PANEL[3] + 1.81, stroke="#d60", dash="3,2")
    for ref in ("SW1", "SW2", "SW3"):
        x, y = G.PLACEMENT[ref][:2]
        svg.rect(x - 3.1, y - 3.1, x + 3.1, y + 3.1, stroke="#333", fill="#eee")
        svg.circle(x, y, 1.45, "#333")
        svg.text(x, y + 0.35, ref, 10, "middle")
    x, y = G.PLACEMENT["D1"][:2]
    svg.circle(x, y, 0.5, "#c00", "#f88")
    svg.text(x + 0.8, y + 0.3, f"D1 ({x}, {y})", 10)
    for ref, (x, y) in G.HOLES.items():
        svg.circle(x, y, 1.1, "#000", "#fff")
        svg.circle(x, y, G.BOSS_R, "#888")
        svg.text(x + 2.7, y + 0.3, f"{ref} ({x}, {y})", 10)
    # dimensions from the board's top-left corner
    svg.dim(0, 0, G.BOARD_W, 0, f"{G.BOARD_W:.0f}", off=-2.5)
    svg.dim(0, 0, 0, G.BOARD_H, f"{G.BOARD_H:.0f}", off=2.5)
    svg.dim(0, G.PANEL[1], G.PANEL[0], G.PANEL[1], f"{G.PANEL[0]}", off=-0.8)
    svg.dim(G.PANEL[0], G.PANEL[3], G.PANEL[2], G.PANEL[3], f"panel {G.PANEL_W}", off=2.6)
    svg.dim(G.PANEL[2], G.PANEL[1], G.PANEL[2], G.PANEL[3], f"{G.PANEL_H}", off=-1.2)
    svg.dim(G.BOARD_W, 0, G.BOARD_W, G.PANEL[1], f"{G.PANEL[1]}", off=-3.5)
    xs = [G.PLACEMENT[r][0] for r in ("SW1", "SW2", "SW3")]
    svg.dim(xs[0], 0.4, xs[1], 0.4, "12.0", off=-0.0)
    svg.dim(xs[1], 0.4, xs[2], 0.4, "12.0", off=-0.0)
    tx = G.BOARD_W + 1.5
    for i, s in enumerate(["Plan view, front (display side), board-local mm,",
                           "origin top-left corner, x right, y down.",
                           f"Panel {G.PANEL[0]:.2f}..{G.PANEL[2]:.2f} x {G.PANEL[1]:.2f}..{G.PANEL[3]:.2f}",
                           f"Active area {G.ACTIVE_AREA[0]:.2f}..{G.ACTIVE_AREA[2]:.2f} x "
                           f"{G.ACTIVE_AREA[1]:.2f}..{G.ACTIVE_AREA[3]:.2f}",
                           "Buttons (stem centres): " + ", ".join(
                               f"{r} ({G.PLACEMENT[r][0]}, {G.PLACEMENT[r][1]})" for r in ("SW1", "SW2")),
                           f"  SW3 ({G.PLACEMENT['SW3'][0]}, {G.PLACEMENT['SW3'][1]})",
                           "Holes M2: 2.2 NPTH; boss r 2.5 on the back",
                           f"Antenna keep-out x >= {G.ANT_KEEPOUT[0]:.2f}, both layers",
                           "Flex fold (orange) up to 1.81 below the panel edge"]):
        svg.text(tx, 2 + i * 1.1, s, 10)
    svg.save(OUT / "fit-plan.svg")


def placement_plots():
    pcb = str(PROJECT / "swim-pacer-rev-a.kicad_pcb")
    for side, extra in (("F", []), ("B", ["--mirror"])):
        name = "front" if side == "F" else "back"
        subprocess.run([KCLI, "pcb", "export", "svg", "--layers",
                        f"Edge.Cuts,{side}.Cu,{side}.Silkscreen,{side}.Courtyard,Dwgs.User,Cmts.User",
                        "--mode-single", "--exclude-drawing-sheet", "--fit-page-to-board", *extra,
                        "-o", str(OUT / f"placement-{name}.svg"), pcb], check=True, capture_output=True)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    side_view()
    plan_view()
    placement_plots()
    print("wrote", ", ".join(p.name for p in sorted(OUT.glob("*.svg"))))
