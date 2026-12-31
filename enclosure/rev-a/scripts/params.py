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
    "back cover": 1.0,
    "free gap to the cover": 0.6,
    "ferrite and coil": 1.2,
    "cell with swelling": 5.0,
    "parts and foam under the cell": 1.35,
    "board": g.THICKNESS,
    "board face to outer surface": 6.2,     # switch, pusher, insert and groove (button_sample.py)
}
THICKNESS = 16.2

# Budgets, outwards from the board edge.
CLEARANCE = 0.5
INNER_LAND = 1.0
GROOVE_W = 2.0          # for a 1.5 mm ring
OUTER_LAND = 0.8
WALL = 1.0
BACK_RIM = 1.5          # lost to the rounded back edge
SCREW_HEAD_D = 3.8
SEAL_OUTER = CLEARANCE + INNER_LAND + GROOVE_W + OUTER_LAND   # 4.3
SEAL_BUDGET = SEAL_OUTER + WALL + BACK_RIM                    # 6.8
SCREW_TO_BOARD = SEAL_OUTER + SCREW_HEAD_D / 2                # 6.2
SCREW_TO_OUTLINE = SCREW_HEAD_D / 2 + WALL                    # 2.9

# LARGE is the smallest outline in 0.5 mm steps (exponent 3) that meets the
# budgets: at a = 31.0 there is no room for a screw at the right end, at
# b = 24.0 none on the long sides (checks/test_outline.py).
LARGE = Outline(31.5, 24.5, 3.0)
SMALL = Outline(28.0, 21.0, 3.0)     # comparison dummy only, cannot be built with outside screws

BUTTONS = {name: to_device(*g.PLACEMENT[ref][:2])
           for name, ref in (("LEFT", "SW1"), ("MID", "SW2"), ("RIGHT", "SW3"))}

EYELET_D = 3.0
EYELET_WALL = 1.5
EYELET = (28.2, 0.0)

SCREWS = [(x, sy * y) for x, y in ((-10.0, 21.25), (10.0, 21.25), (28.3, 5.5)) for sy in (1, -1)]
