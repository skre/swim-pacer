# SPDX-FileCopyrightText: 2026 Stefan Kremer
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Solid wear dummies: outer shape, finger groove, bump, window mark, eyelet."""
from build123d import (Axis, Box, Cylinder, Part, Pos, RectangleRounded, SlotOverall, Sphere, Spline, extrude,
                       fillet, make_face)

import outline as O
import params as P

FRONT_R = 7.0
BACK_R = 2.5                    # more would leave too thin a wall beside the screw heads
GROOVE = (34.2, 7.4, 1.2)       # length, width, depth
GROOVE_EDGE_R = 0.9
DISH = (6.0, 0.4)               # diameter, depth below the groove floor
BUMP = (3.0, 0.7)               # diameter and height at the groove floor
WINDOW_Y = (-6.6, 7.6)
WINDOW_DEPTH = 0.3
EYELET_EDGE_R = 0.7


def pebble(o: P.Outline, thickness: float = P.THICKNESS) -> Part:
    """Outer body without features; flat back at z = 0."""
    body = extrude(make_face(Spline(*O.points(o), periodic=True)), thickness)
    body = fillet(body.edges().group_by(Axis.Z)[-1], FRONT_R)
    return fillet(body.edges().group_by(Axis.Z)[0], BACK_R)


def eyelet_x(o: P.Outline) -> float:
    """Right end, as far in as the wall outside it asks for; LARGE has its fixed place."""
    return P.EYELET[0] if o == P.LARGE else o.a - P.EYELET_D / 2 - P.EYELET_WALL


def _cap(diameter: float, height: float):
    """Radius of the sphere whose cap has this diameter and height."""
    return ((diameter / 2) ** 2 + height ** 2) / (2 * height)


def _round_rim(before: Part, after: Part, radius: float) -> Part:
    """Round the edges a cut left on the outer skin of `before`."""
    def on_skin(p):
        return min(f.distance_to(p) for f in before.faces()) < 1e-3
    return fillet([e for e in after.edges() - before.edges()
                   if all(on_skin(e.position_at(t)) for t in (0.1, 0.35, 0.6, 0.85))], radius)


def dummy(o: P.Outline) -> Part:
    top, (mx, my) = P.THICKNESS, P.BUTTONS["MID"]
    floor = top - GROOVE[2]

    body = pebble(o)
    cut = body - Pos(0, (WINDOW_Y[0] + WINDOW_Y[1]) / 2, top - WINDOW_DEPTH) * extrude(
        RectangleRounded(2 * (o.a - FRONT_R - 1.0), WINDOW_Y[1] - WINDOW_Y[0], 2.5), 2)
    body = _round_rim(body, cut, 0.25)

    cut = body - Pos(mx, my, floor) * extrude(SlotOverall(GROOVE[0], GROOVE[1]), 10)
    body = _round_rim(body, cut, GROOVE_EDGE_R)

    r = _cap(*DISH)
    for x, y in P.BUTTONS.values():
        ball = Pos(x, y, floor - DISH[1] + r) * Sphere(r)
        body -= ball & Pos(x, y, floor - 1) * Box(20, 20, 2)     # only below the groove floor
    r = _cap(*BUMP)
    body += Pos(mx, my, floor + BUMP[1] - r) * Sphere(r)

    cut = body - Pos(eyelet_x(o), 0, top / 2) * Cylinder(P.EYELET_D / 2, 2 * top)
    return _round_rim(body, cut, EYELET_EDGE_R)
