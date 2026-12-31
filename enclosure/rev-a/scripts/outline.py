# SPDX-FileCopyrightText: 2026 Stefan Kremer
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""2D maths of the outline: superellipse points and distances to the board."""
import math

import params as P


def points(o: P.Outline, k: int = 96) -> list[tuple[float, float]]:
    """k points anticlockwise; none on an axis, where the curve parameter is singular."""
    out = []
    for i in range(k):
        t = 2 * math.pi * (i + 0.5) / k
        c, s = math.cos(t), math.sin(t)
        out.append((o.a * math.copysign(abs(c) ** (2 / o.n), c),
                    o.b * math.copysign(abs(s) ** (2 / o.n), s)))
    return out


def board_gap(x: float, y: float) -> float:
    """Distance from the board's rounded rectangle, negative inside."""
    qx = abs(x) - (P.g.BOARD_W / 2 - P.g.CORNER_R)
    qy = abs(y) - (P.g.BOARD_H / 2 - P.g.CORNER_R)
    return math.hypot(max(qx, 0), max(qy, 0)) + min(max(qx, qy), 0) - P.g.CORNER_R


def min_gap(o: P.Outline) -> float:
    return min(board_gap(x, y) for x, y in points(o, 4000))


def screw_room(o: P.Outline, sx: float, sy: float) -> float:
    """Distance from a point inside to the outline."""
    return min(math.dist((sx, sy), p) for p in points(o, 4000))
