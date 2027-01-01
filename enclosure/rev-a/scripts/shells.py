# SPDX-FileCopyrightText: 2026 Stefan Kremer
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""DRAFT of the two shells, built for a filament printer. Not for ordering: sizes follow the wear test.

Device frame as in params.py. The inner frame (cell, motor, support behind the buttons), the
window and the button insert are separate parts and only partly shown, as stand-ins.
"""
from build123d import Box, Cylinder, Part, Pos, RectangleRounded, SlotOverall, extrude

import button_sample as B
import dummies as D
import params as P

g = P.g
UP, DOWN = B.UP, B.DOWN

BOARD_TOP = P.THICKNESS - P.STACK["board face to outer surface"]
BOARD_BACK = BOARD_TOP - g.THICKNESS
SPLIT = 4.0                                     # cover below, front shell above; more than the back rim radius

# Front shell
CEILING = BOARD_TOP + 2.8 + 0.5                 # polarizer top plus clearance
BUTTON_CEILING = P.THICKNESS + B.SEAT - B.FLOOR_T
CEILING_STEP_Y = -7.8                           # between the panel (-7.5) and the switches (-8.4)
WINDOW = (-23.5, D.WINDOW_Y[0], 23.5, D.WINDOW_Y[1])
WINDOW_T = 1.5
WINDOW_OPENING = (-8.5, -5.6, 20.0, 6.6)        # display and LED; the rest is the seat
POST_D, PILOT_D = 4.0, 1.6
PILOT_TOP = {"H1": 14.7, "H2": 13.7, "H3": 14.7}    # H2 lies under the window
REST = (*P.to_device(39.5, 1.6), 2.4)           # corner without a screw: x, y, diameter

# Seal and closing
RING_GROOVE_DEPTH = 1.5                         # for a ring 47 x 2 mm
HEAD_DEPTH, SCREW_DEPTH = 2.2, 6.0              # heads end below the rounded rim
COVER_SCREW_L = 6.0                             # machine screw M2 x 6
# Brass insert M2 x 4 as sold by ruthex (RX-M2x4, dealers' table): outside 3.6, hole 3.2, wall at
# least 1.3; printed in layers it gets 1.6. It sits below the seal face, in a recess that takes the plastic it pushes up.
INSERT_HOLE_D, INSERT_L, INSERT_WALL = 3.2, 4.0, 1.6
INSERT_SUNK, INSERT_RECESS_D = 0.5, 3.8
# Antenna end: polyamide screws M2.5 x 10. A steel screw driven in once forms the thread.
PLASTIC_SCREW_L, PLASTIC_PILOT_D, PLASTIC_DEPTH = 10.0, 2.1, 8.8

# Back cover
COIL_FLOOR = P.STACK["back cover"]
FLOOR = COIL_FLOOR + P.STACK["free gap to the cover"]      # beside the coil
COIL_D, COIL_T, COIL_ROOM_D = 22.0, 0.87, 23.6
CELL = (27.0, 20.5, 4.5)
CELL_AT = P.to_device((g.BATTERY_AREA[0] + g.BATTERY_AREA[2]) / 2, 10.75)
COIL_AT = (CELL_AT[0], g.BOARD_H / 2 + P.CLEARANCE - COIL_ROOM_D / 2 - 0.2)     # below the cell, clear of the seal


def _around_board(grow: float, z0: float, z1: float) -> Part:
    """The board's outline, larger by `grow` on every side."""
    return Pos(0, 0, z0) * extrude(RectangleRounded(g.BOARD_W + 2 * grow, g.BOARD_H + 2 * grow, g.CORNER_R + grow), z1 - z0)


def _block(x0: float, y0: float, x1: float, y1: float, z0: float, z1: float) -> Part:
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, z0) * Box(x1 - x0, y1 - y0, z1 - z0, align=UP)


def _on_board(rect, h0: float, h1: float, front: bool = True) -> Part:
    """A board-local rectangle, h0 to h1 above the front or behind the back."""
    (x0, y1), (x1, y0) = P.to_device(rect[0], rect[1]), P.to_device(rect[2], rect[3])
    return _block(x0, y0, x1, y1, *((BOARD_TOP + h0, BOARD_TOP + h1) if front else (BOARD_BACK - h1, BOARD_BACK - h0)))


def _body() -> Part:
    """Both shells in one, with everything that is cut from outside."""
    top, (mx, my) = P.THICKNESS, P.BUTTONS["MID"]
    body = D.pebble(P.LARGE)
    x0, y0, x1, y1 = WINDOW
    cut = body - Pos((x0 + x1) / 2, (y0 + y1) / 2, top - WINDOW_T) * extrude(RectangleRounded(x1 - x0, y1 - y0, 2.5), 3)
    body = D._round_rim(body, cut, 0.25)
    cut = body - Pos(mx, my, top + B.SEAT) * extrude(SlotOverall(*D.GROOVE[:2]), 5)
    body = D._round_rim(body, cut, D.GROOVE_EDGE_R)
    cut = body - Pos(*P.EYELET, top / 2) * Cylinder(P.EYELET_D / 2, 2 * top)
    return D._round_rim(body, cut, D.EYELET_EDGE_R)


def front_shell() -> Part:
    p = _body() & _block(-40, -40, 40, 40, SPLIT, 30)
    room = _around_board(P.CLEARANCE, SPLIT - 1, CEILING)
    p -= room - _block(-40, -40, 40, CEILING_STEP_Y, BUTTON_CEILING, 30)
    x0, y0, x1, y1 = WINDOW_OPENING
    p -= Pos((x0 + x1) / 2, (y0 + y1) / 2, CEILING - 1) * extrude(RectangleRounded(x1 - x0, y1 - y0, 1.5), 5)
    for x, y in P.BUTTONS.values():
        p -= Pos(x, y, BUTTON_CEILING - 1) * Cylinder(B.OPENING_D / 2, 5, align=UP)
    for name, (bx, by) in g.HOLES.items():
        at = Pos(*P.to_device(bx, by), BOARD_TOP)
        p += at * Cylinder(POST_D / 2, CEILING + 0.2 - BOARD_TOP, align=UP)
        p -= at * Cylinder(PILOT_D / 2, PILOT_TOP[name] - BOARD_TOP, align=UP)
    p += Pos(*REST[:2], BOARD_TOP) * Cylinder(REST[2] / 2, CEILING + 0.2 - BOARD_TOP, align=UP)
    for x, y in P.SCREWS:
        p -= Pos(x, y, SPLIT) * Cylinder(INSERT_HOLE_D / 2, SCREW_DEPTH, align=UP)
        p -= Pos(x, y, SPLIT) * Cylinder(INSERT_RECESS_D / 2, INSERT_SUNK, align=UP)
    for x, y in P.PLASTIC_SCREWS:
        p -= Pos(x, y, SPLIT) * Cylinder(PLASTIC_PILOT_D / 2, PLASTIC_DEPTH, align=UP)
    return p


def back_cover() -> Part:
    p = _body() & _block(-40, -40, 40, 40, -1, SPLIT)
    p -= _around_board(P.CLEARANCE, FLOOR, 9)
    p -= Pos(*COIL_AT, COIL_FLOOR) * Cylinder(COIL_ROOM_D / 2, 9, align=UP)
    inner = P.CLEARANCE + P.INNER_LAND
    p -= _around_board(inner + P.GROOVE_W, SPLIT - RING_GROOVE_DEPTH, 9) - _around_board(inner, 0, 10)
    for at, hole, head in ((P.SCREWS, P.SCREW_HOLE_D, P.SCREW_HEAD_D), (P.PLASTIC_SCREWS, P.PLASTIC_HOLE_D, P.PLASTIC_HEAD_D)):
        for x, y in at:
            p -= Pos(x, y, -1) * Cylinder(hole / 2, 9, align=UP)
            p -= Pos(x, y, HEAD_DEPTH) * Cylinder((head + P.HEAD_PLAY) / 2, 9, align=DOWN)
    return p


def stand_ins() -> dict[str, Part]:
    """What has to fit inside, as simple blocks at their largest size."""
    board = _around_board(0, BOARD_BACK, BOARD_TOP)
    for bx, by in g.HOLES.values():
        board -= Pos(*P.to_device(bx, by), 0) * Cylinder(1.1, 60)
    parts = _on_board(g.U1_BODY, 0, 2.25) + _on_board((26.5, 24.5, 29.1, 27.5), 0, 0.9) + _on_board((14.8, 18.5, 15.8, 20.3), 0, 0.8)
    parts += _on_board((4.6, 23.7, 10.6, 29.7), 0, 2.95, front=False)       # battery connector
    switches = Part()
    for x, y in P.BUTTONS.values():
        switches += Pos(x, y, BOARD_TOP) * Box(B.SW_LONG, B.SW_BODY, B.SW_BODY_H, align=UP)
        switches += Pos(x, y, BOARD_TOP) * Cylinder(B.SW_STEM_D / 2, B.SW_STEM_H, align=UP)
    x0, y0, x1, y1 = g.PANEL
    display = _on_board((x0 - 0.1, y0 - 0.1, x1 + 0.1, y1 + 0.1), 1.1, 2.8)
    display += _on_board((g.FLEX_X[0], y0 - g.FOLD_OUTER_MAX, g.FLEX_X[1], y0 + 1), 0.25, 1.9)
    coil = Pos(*COIL_AT, FLOOR) * Cylinder(COIL_D / 2, COIL_T, align=UP)
    cell = Pos(*CELL_AT, FLOOR + P.STACK["ferrite and coil"]) * Box(CELL[0], CELL[1], P.STACK["cell with swelling"], align=UP)
    return {"board": board, "module and parts": parts, "switches": switches, "display": display, "cell": cell, "coil": coil}
