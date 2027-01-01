# SPDX-FileCopyrightText: 2026 Stefan Kremer
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Every number of the Rev A enclosure, in millimetres.

Device frame: origin at the board centre, x right and y up seen from the
front, z = 0 at the outer back face, +z towards the front. Board numbers come
from hardware/rev-a/scripts/geometry.py and are never repeated here.
"""
import sys
from pathlib import Path
from typing import NamedTuple

_BOARD_SCRIPTS = Path(__file__).resolve().parents[3] / "hardware" / "rev-a" / "scripts"
if str(_BOARD_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_BOARD_SCRIPTS))
import geometry as g  # noqa: E402


class Outline(NamedTuple):
    """Superellipse |x/a|^n + |y/b|^n = 1."""
    a: float
    b: float
    n: float


def to_device(bx: float, by: float) -> tuple[float, float]:
    return (bx - g.BOARD_W / 2, g.BOARD_H / 2 - by)


# Along z, from the outer back face to the front surface.
STACK = {
    "back cover": 1.5,
    "free gap to the cover": 0.6,
    "ferrite and coil": 1.2,
    "cell with swelling": 5.0,
    "parts and foam under the cell": 1.35,
    "board": g.THICKNESS,
    "board face to outer surface": 6.2,     # switch, pusher, insert and groove (button_sample.py)
}
THICKNESS = 16.7

# Budgets, outwards from the board edge. Walls are whole lines of a 0.4 mm nozzle: 1.6 is four of
# them, 1.2 three (only the inner land, which stays dry on both sides).
CLEARANCE = 0.5
INNER_LAND = 1.2
GROOVE_W = 2.5          # for a 2 mm ring
OUTER_LAND = 1.6        # groove to the nearest screw hole
WALL = 1.6
BACK_RIM = 0.2          # lost to the rounded back edge at the depth of the groove
SCREW_HOLE_D, SCREW_HEAD_D = 2.2, 3.8              # M2, stainless
PLASTIC_HOLE_D, PLASTIC_HEAD_D = 2.7, 4.5          # M2.5, polyamide, DIN 84
HEAD_PLAY = 0.2
SEAL_OUTER = CLEARANCE + INNER_LAND + GROOVE_W + OUTER_LAND                 # 5.8
SEAL_BUDGET = SEAL_OUTER + BACK_RIM                                         # 6.0
SCREW_TO_BOARD = SEAL_OUTER + SCREW_HOLE_D / 2                              # 6.9
SCREW_TO_OUTLINE = (SCREW_HEAD_D + HEAD_PLAY) / 2 + WALL                    # 3.6

# LARGE is the smallest outline in 0.25 mm steps (exponent 3) that meets the
# budgets for all screws and the eyelet (checks/test_outline.py).
LARGE = Outline(33.5, 25.75, 3.0)
SMALL = Outline(28.0, 21.0, 3.0)     # comparison dummy only, cannot be built with outside screws

BUTTONS = {name: to_device(*g.PLACEMENT[ref][:2])
           for name, ref in (("LEFT", "SW1"), ("MID", "SW2"), ("RIGHT", "SW3"))}

EYELET_D = 3.0
EYELET_WALL = 1.6
EYELET = (29.8, 0.0)

SCREWS = [(x, sy * y) for x, y in ((-10.0, 21.91), (10.0, 21.91), (29.25, 7.0)) for sy in (1, -1)]
# At the antenna end nothing may be metal
PLASTIC_SCREWS = [(-29.15, sy * 8.0) for sy in (1, -1)]
