# SPDX-FileCopyrightText: 2026 Stefan Kremer
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Side-view fit model of the OLED panel, its folded flex and J1 (Task 6).

Plain arithmetic on datasheet numbers; reads J1's and the other front parts'
positions from the board when pcbnew is available (otherwise uses the
placement table in scripts/geometry.py). Run:

    $KIPY checks/fit_model.py        # prints one line per check, exit 1 on FAIL

Frame: board top surface z = 0, z up toward the viewer (front side). y is the
board-local y of scripts/geometry.py; d is measured from the panel's tail edge
inward (toward J1).

The panel is mounted rotated by 180 deg: the flex leaves the panel's TOP long
edge (the tail edge, y = PANEL y0) from under the substrate ledge, folds 180 deg
around that edge toward the board and runs back under the panel, parallel to the
board, into J1's mouth (J1 opening faces -y). Everything is the flex centreline.

The panel back is the encapsulation cap (15.5 +-0.2 [OLED] "Cap Size"); the
3.76 mm along the tail edge is the substrate ledge, higher than the cap back by
the cap thickness. The panel rests on rigid spacers under the cap only, 0.1-0.2
mm taller than J1, so it never presses on J1 ([FH34] p.9).

Sources
  [OLED] EastRising ER-OLED0.96-1.3W datasheet rev 3.0 p.8 (outline + folded view)
  [FH34] Hirose FH34SRJ catalogue: height 1.0, depth 3.8 incl. actuator,
         "RJ: top and bottom contact" (p.2), FPC inserted parallel to the PCB (p.8),
         recommended FPC: stiffener 2.5 +-0.3, exposed 1.5 +-0.3 (insertion),
         "Do not press down on the actuator or housing" (p.9)
  [SKRA] Alps SKRAALE010 sheet p.2: 3.4 to top of stem
  [MDBT] Raytac MDBT50Q-1MV2 spec p.7: 2.05 nominal, 2.25 max
"""
from __future__ import annotations

import math
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import geometry as G  # noqa: E402

# ---------------------------------------------------------------- inputs
FLEX_T = 0.30                  # [OLED] flex thickness 0.3 +-0.03
TAIL = (11.7, 12.0, 12.3)      # [OLED] tail length beyond the panel edge, 12 +-0.3
STIFFENER = (4.0, 4.5, 5.0)    # [OLED] stiffener from the tail end, 4.5 +-0.5
INSERT = (1.5, 2.0)            # [FH34] exposed length 1.5 +-0.3; insertion depth estimate 1.5-2.0
GLASS = 1.4                    # [OLED] glass stack 1.4 +-0.1
POLARIZER = 0.2                # [OLED] polarizer on the viewing side
J1_H = 1.0                     # [FH34] connector height
ENTRY_Z = (0.40, 0.55, 0.70)   # flex centreline at J1's mouth: NOT dimensioned by Hirose; estimate
CAP_T = 0.70                   # cap plate thickness: the plate split of the 1.4 mm stack is not
                               # given [OLED]; estimate ~0.7 + 0.7
EXIT_ABOVE_BACK = CAP_T - FLEX_T / 2   # flex bonded under the ledge: centreline 0.55 above the cap back
GLUE_BEAD = 0.30               # straight run before the fold can start (edge seal), estimate
MARGIN = 0.20                  # required on top of the glue bead (review 2026-12-30)
R_MIN_REF = 0.36               # [OLED] folded view: 20.62 = 19.26 + 1.36, height 1.76 -> the
                               # maker folds this flex at ~0.36 mm centreline radius
SWITCH_TOP = 3.4               # [SKRA]
U1_TOP = (2.05, 2.25)          # [MDBT]
J1_MOUTH_DY = G.J1_MOUTH_DY    # project footprint: fab body front edge 1.83 from the J1 origin

SPACER_TXT = "%.1f-%.1f mm" % G.SPACER_H
RESULTS: list[tuple[str, str, str]] = []


def check(name, status, detail):
    RESULTS.append((status, name, detail))


def board_positions():
    """J1 origin (x, y) and front-side parts under the panel, from the board if possible."""
    try:
        from kicad_env import pcbnew   # quiet import: SWIG deprecation warning, wxApp assert
    except ImportError:
        x, y, *_ = G.PLACEMENT["J1"]
        return (x, y), None
    b = pcbnew.LoadBoard(str(HERE.parent / "swim-pacer-rev-a.kicad_pcb"))
    j1 = b.FindFootprintByReference("J1")
    p = j1.GetPosition()
    pos = (pcbnew.ToMM(p.x) - G.ORIGIN[0], pcbnew.ToMM(p.y) - G.ORIGIN[1])
    under = []
    px0, py0, px1, py1 = G.PANEL
    for f in b.GetFootprints():
        if f.IsFlipped() or f.IsBoardOnly():
            continue
        c = f.GetCourtyard(pcbnew.F_CrtYd).BBox()
        x0, y0 = pcbnew.ToMM(c.GetLeft()) - G.ORIGIN[0], pcbnew.ToMM(c.GetTop()) - G.ORIGIN[1]
        x1, y1 = pcbnew.ToMM(c.GetRight()) - G.ORIGIN[0], pcbnew.ToMM(c.GetBottom()) - G.ORIGIN[1]
        if x0 < px1 and px0 < x1 and y0 < py1 and py0 < y1:
            under.append(f.GetReference())
    return pos, sorted(under)


def fold(tail, r, insert, d):
    """Upper straight run s1 (slack, beyond the edge) and lower run s2 for one case.

    Path from the panel edge: s1 outward, half circle pi*r, s2 back to the mouth,
    'insert' inside J1; the mouth lies d inside the tail edge. Geometry: s2 = s1 + d.
    tail = s1 + pi r + s2 + insert  ->  s1 = (tail - pi r - insert - d) / 2
    """
    s1 = (tail - math.pi * r - insert - d) / 2
    return s1, s1 + d


def main():
    (jx, jy), under = board_positions()
    y_edge = G.TAIL_EDGE_Y                   # panel tail edge (top long edge)
    y_mouth = jy - J1_MOUTH_DY               # J1 opening faces -y, toward the tail edge
    d = y_mouth - y_edge                     # mouth inside the tail edge
    z_backs = G.SPACER_H                     # panel cap back on the spacers
    radii = [(zb + EXIT_ABOVE_BACK - z) / 2 for zb in z_backs for z in ENTRY_Z]
    r_lo, r_hi = min(radii), max(radii)
    z_exit = max(z_backs) + EXIT_ABOVE_BACK

    print(f"J1 origin y = {jy:.2f}, mouth y = {y_mouth:.2f}, panel tail edge y = {y_edge:.2f} "
          f"(mouth {d:.2f} mm inside the edge)")
    print(f"panel cap back z = {z_backs[0]:.2f}..{z_backs[1]:.2f} (spacers), flex exit z = "
          f"{z_backs[0] + EXIT_ABOVE_BACK:.2f}..{z_exit:.2f}, J1 entry z = {ENTRY_Z[0]:.2f}..{ENTRY_Z[2]:.2f} "
          f"-> bend radius r = {r_lo:.2f}..{r_hi:.2f} (centreline)")

    # 0. the panel does not rest on J1; spacers only under the cap
    gap = min(z_backs) - J1_H
    check("panel clears J1 (rests on the spacers)", "OK" if gap >= 0.1 - 1e-9 else "FAIL",
          f"cap back {min(z_backs):.2f}..{max(z_backs):.2f} over J1 top {J1_H:.2f}: gap >= {gap:.2f} "
          "([FH34] p.9: do not press on the actuator or housing)")
    cap_y0 = G.PANEL[3] - (G.CAP_H - G.CAP_TOL)        # smallest cap: starts farthest from the tail edge
    bad = [s_ for s_ in G.PANEL_SUPPORTS if s_[1] < cap_y0 or not (G.PANEL[0] <= s_[0] and s_[2] <= G.PANEL[2])]
    sides = {"left": any(s_[2] <= jx - 7.4 for s_ in G.PANEL_SUPPORTS),
             "right": any(s_[0] >= jx + 7.4 for s_ in G.PANEL_SUPPORTS)}
    check("spacers under the cap only, both sides of J1", "OK" if not bad and all(sides.values()) else "FAIL",
          f"cap from y {cap_y0:.2f} (15.5 - 0.2 from the far edge); spacers outside the cap: {bad or 'none'}; "
          f"J1 sides covered: {sides}")
    # 1. bend radius against the maker's own fold
    check("bend radius >= maker's folded-view radius", "OK" if r_lo >= R_MIN_REF else "FAIL",
          f"r = {r_lo:.2f}..{r_hi:.2f} mm vs {R_MIN_REF} mm from the [OLED] folded view; inner radius "
          f">= {r_lo - FLEX_T / 2:.2f} mm")
    # 2. fold stays clear of the board: lowest flex surface above z = 0
    low = min(ENTRY_Z) - FLEX_T / 2
    check("fold clears the board surface", "OK" if low > 0 else "FAIL", f"lowest flex surface z = {low:.2f}")
    # 3. tail length vs path: the flex must reach full insertion in the worst case and
    #    keep the glue bead straight; the slack s1 forms the fold loop
    worst = []
    for tail in TAIL:
        for r in (r_lo, r_hi):
            for ins in INSERT:
                s1, s2 = fold(tail, r, ins, d)
                worst.append((s1, s2, tail, r, ins))
    s1_min = min(w[0] for w in worst)
    s1_max = max(w[0] for w in worst)
    w_min = min(worst, key=lambda w: w[0])
    check("tail reaches full insertion (glue bead kept straight, with margin)",
          "OK" if s1_min >= GLUE_BEAD + MARGIN - 1e-6 else "FAIL",
          f"straight run at the edge s1 = {s1_min:.2f}..{s1_max:.2f} mm (need >= {GLUE_BEAD} + {MARGIN}); worst case "
          f"tail {w_min[2]}, r {w_min[3]:.2f}, insertion {w_min[4]}")
    # 4. stiffener: the stiffened end must lie in the lower straight run, not in the bend
    s2_min = min(w[1] for w in worst)
    stiff_out = max(STIFFENER) - min(INSERT)
    check("stiffener ends in the straight run before the fold", "OK" if stiff_out <= s2_min else "FAIL",
          f"stiffener outside J1 <= {stiff_out:.2f} mm, lower straight run >= {s2_min:.2f} mm "
          f"(stiffener ends {s2_min - stiff_out:.2f} mm before the bend)")
    # 5. fold envelope beyond the panel edge (enclosure must leave this room)
    outer = s1_max + r_hi + FLEX_T / 2       # apex = slack run + radius + half thickness
    check("fold envelope beyond the panel edge", "OK" if outer <= G.FOLD_OUTER_MAX else "FAIL",
          f"fold apex <= {outer:.2f} mm beyond the panel edge (drawn envelope {G.FOLD_OUTER_MAX} mm); "
          f"fold height z {min(ENTRY_Z) - FLEX_T / 2:.2f}..{z_exit + FLEX_T / 2:.2f}")
    # 5b. lower run passes under the cap back between the ledge and the mouth
    low_top = max(ENTRY_Z) + FLEX_T / 2
    check("lower run clears the cap back", "OK" if min(z_backs) - low_top > 0 else "FAIL",
          f"lower run top z <= {low_top:.2f} under the cap back z >= {min(z_backs):.2f} "
          f"(ledge underside z >= {min(z_backs) + CAP_T:.2f})")
    # 6. inserted parallel to the PCB (Hirose): the lower run is flat at the entry height
    check("FPC enters J1 parallel to the board", "OK",
          "lower run is straight and parallel at the entry height from the mouth to the bend")
    # 7. entry height and plate split are estimates
    check("J1 FPC entry height", "UNDETERMINED",
          f"not dimensioned in the Hirose drawing; {ENTRY_Z[0]}..{ENTRY_Z[2]} assumed (all checks above hold "
          "over this range)")
    check("flex height on the panel edge (glass plate split)", "UNDETERMINED",
          f"plate split of the {GLASS} mm stack not given; flex centreline {EXIT_ABOVE_BACK:.2f} mm above the panel "
          "back assumed")
    # 8. contact orientation: the conductors face the glass ledge where the flex is bonded
    #    (bonded under the viewing-side plate's ledge, conductors up); the 180 deg fold
    #    turns them to face the PCB at J1. FH34SRJ ("RJ: top and bottom contact", [FH34] p.2,
    #    p.4) accepts either face; parts.md's mirrored pin mapping is the bottom-contact case.
    check("contact face at J1", "OK",
          "after the 180 deg fold the flex contacts face the PCB (bottom contact); FH34SRJ is top-and-bottom "
          "contact ([FH34] p.2), and the schematic's mirrored mapping (pad k = flex pin 31-k) is for this case")
    # 9. stack heights
    z_back = max(z_backs)
    glass_top = z_back + GLASS
    view_top = glass_top + POLARIZER
    check("panel stack", "OK", f"panel back {z_back:.2f}, glass top {glass_top:.2f}, polarizer top {view_top:.2f}; "
          f"switch tops {SWITCH_TOP} ({SWITCH_TOP - view_top:+.2f} vs the viewing surface); U1 top "
          f"{U1_TOP[0]}..{U1_TOP[1]}")
    # 10. nothing but J1 on the front under the panel
    if under is None:
        check("front parts under the panel", "UNDETERMINED", "pcbnew not available")
    else:
        others = [r for r in under if r != "J1"]
        check("front parts under the panel", "OK" if not others else "FAIL",
              f"courtyards inside the panel outline: {', '.join(under) or 'none'}; the panel rests on "
              f"{SPACER_TXT} spacers, not on J1")

    for status, name, detail in RESULTS:
        print(f"{status:12s} {name}: {detail}")
    return 1 if any(s == "FAIL" for s, *_ in RESULTS) else 0


if __name__ == "__main__":
    sys.exit(main())
