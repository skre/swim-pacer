# SPDX-FileCopyrightText: 2026 Stefan Kremer
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Hand-held button sample: groove plate, base with three loose switches, three inserts, mould.

Own frame: z = 0 is the outer surface, the MID button is at the origin. The
insert lies on the floor of the groove cut; its top is the groove floor.
"""
from build123d import (Align, Axis, Box, Cylinder, Part, Plane, Polyline, Pos, RectangleRounded, SlotOverall,
                       Sphere, extrude, fillet, revolve, trace)

import dummies as D
import params as P

SPOTS = tuple(round(P.BUTTONS[k][0] - P.BUTTONS["MID"][0], 6) for k in ("LEFT", "MID", "RIGHT"))
PLATE = (50.0, 22.0, 4.0)                   # length, width, corner radius
OPENING_D = 6.0
INSERT_T = 1.2
FLOOR_T = 1.2
INSERT_TOP = -D.GROOVE[2]
SEAT = INSERT_TOP - INSERT_T
TOP_T = -(SEAT - FLOOR_T)
SEAT_CLEARANCE = 0.2                        # insert to groove wall, per side
PUSHER_D = 2.0
BUMP = (2.0, 0.7)                           # narrower than on the dummies: must not stiffen the web
FOLD_H = 0.8

# Alps SKRAALE010 (hardware/rev-a/parts.md, SW1)
SW_BODY, SW_LONG, SW_BODY_H, SW_STEM_H, SW_STEM_D = 6.2, 6.8, 2.5, 3.4, 2.9
POCKET, POCKET_LONG = 6.7, 7.3
STEM_TOP = -2.8
PUSHER_TIP = -2.6
POCKET_FLOOR = STEM_TOP - SW_STEM_H

BASE_T = 5.0
SCREW_L = 8.0                               # M2 x 8 self-tapping
SCREW_SPOTS = [(sx * 21.5, sy * 7.5) for sx in (1, -1) for sy in (1, -1)]

DOWN = (Align.CENTER, Align.CENTER, Align.MAX)
UP = (Align.CENTER, Align.CENTER, Align.MIN)


def stem_gap() -> float:
    return PUSHER_TIP - STEM_TOP


def _slab(z0: float, z1: float, grow: float = 0.0) -> Part:
    return Pos(0, 0, z0) * extrude(RectangleRounded(PLATE[0] + 2 * grow, PLATE[1] + 2 * grow, PLATE[2] + grow), z1 - z0)


def _slot(z0: float, z1: float, inset: float = 0.0) -> Part:
    return Pos(0, 0, z0) * extrude(SlotOverall(D.GROOVE[0] - 2 * inset, D.GROOVE[1] - 2 * inset), z1 - z0)


def sample_top() -> Part:
    p = _slab(-TOP_T, 0)
    p = fillet(p.edges().group_by(Axis.Z)[-1], 1.5)
    before = p
    p = p - _slot(SEAT, 1)
    p = fillet([e for e in (p.edges() - before.edges()) if abs(e.center().Z) < 1e-6], D.GROOVE_EDGE_R)
    for x in SPOTS:
        p -= Pos(x, 0, SEAT + 0.1) * Cylinder(OPENING_D / 2, 10, align=DOWN)
    for x, y in SCREW_SPOTS:
        p -= Pos(x, y, 0) * Cylinder(1.2, 20)
    return p


def sample_base() -> Part:
    p = _slab(-TOP_T - BASE_T, -TOP_T)
    p = fillet(p.edges().group_by(Axis.Z)[0], 1.5)
    for x in SPOTS:
        p -= Pos(x, 0, POCKET_FLOOR) * Box(POCKET_LONG, POCKET, 20, align=UP)
    for x, y in SCREW_SPOTS:
        p -= Pos(x, y, -TOP_T) * Cylinder(0.8, 20)
    return p


def switches() -> Part:
    """Stand-ins for the three switches, for the collision check."""
    p = Part()
    for x in SPOTS:
        p += Pos(x, 0, POCKET_FLOOR) * Box(SW_BODY, SW_BODY, SW_BODY_H, align=UP)
        p += Pos(x, 0, POCKET_FLOOR) * Box(SW_LONG, 5.0, 0.4, align=UP)
        p += Pos(x, 0, POCKET_FLOOR) * Cylinder(SW_STEM_D / 2, SW_STEM_H, align=UP)
    return p


def _insert(web: float, folded: bool = False) -> Part:
    p = _slot(SEAT, INSERT_TOP, SEAT_CLEARANCE)
    for x in SPOTS:
        p -= Pos(x, 0, INSERT_TOP - web) * Cylinder(OPENING_D / 2, 10, align=DOWN)
        if folded:
            p -= Pos(x, 0, INSERT_TOP + 1) * Cylinder(OPENING_D / 2, 10, align=DOWN)
            p += Pos(x, 0, 0) * _folded_web(web)
        p += Pos(x, 0, INSERT_TOP - web / 2) * Cylinder(PUSHER_D / 2, INSERT_TOP - web / 2 - PUSHER_TIP, align=DOWN)
    r = D._cap(*BUMP)
    cap = Pos(0, 0, INSERT_TOP + BUMP[1] - r) * Sphere(r) & Pos(0, 0, INSERT_TOP - web / 2) * Box(9, 9, 5, align=UP)
    return p + cap


def _folded_web(t: float) -> Part:
    """Web of constant thickness t with one ring-shaped fold downwards."""
    z = INSERT_TOP - t / 2
    line = Polyline((0, z), (1.25, z), (1.6, z - FOLD_H), (2.4, z - FOLD_H), (2.75, z), (3.1, z))
    return revolve(Plane.XZ * trace(line, t), Axis.Z)


def insert_tpu(web: float, folded: bool) -> Part:
    return _insert(web, folded)


def silicone_insert() -> Part:
    return _insert(1.0)


def mould() -> tuple[Part, Part]:
    """(a, b): a holds the insert's upper side and is filled, b is pressed on and forms the underside."""
    ins = silicone_insert()
    size, r = (46.0, 19.0), 3.0
    block = RectangleRounded(*size, r)
    a = Pos(0, 0, SEAT) * extrude(block, 5.0)
    b = Pos(0, 0, SEAT) * extrude(block, -4.0)
    moat = Pos(0, 0, SEAT) * (extrude(SlotOverall(D.GROOVE[0] + 5, D.GROOVE[1] + 5), 1.0)
                              - extrude(SlotOverall(D.GROOVE[0] + 2, D.GROOVE[1] + 2), 1.0))
    a = a - moat - ins - _slot(SEAT, INSERT_TOP, SEAT_CLEARANCE)
    b = b - ins
    for x in SPOTS:                         # discs that form the hollows under the webs
        b += Pos(x, 0, SEAT) * (Cylinder(OPENING_D / 2, INSERT_T - 1.0, align=UP)) - ins
    b -= Pos(size[0] / 2, 0, SEAT) * Box(4.0, 6.0, 1.5, align=DOWN)     # notch to pry the halves apart
    for s in (1, -1):
        a += Pos(s * 20.5, s * 7.0, SEAT) * Cylinder(1.0, 2.5, align=DOWN)
        b -= Pos(s * 20.5, s * 7.0, SEAT) * Cylinder(1.2, 3.0, align=DOWN)
    return a, b
