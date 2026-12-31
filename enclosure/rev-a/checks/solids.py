# SPDX-FileCopyrightText: 2026 Stefan Kremer
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Measuring helpers for the solid models."""
import math

from build123d import GeomType, Vector


def back_face_area(part) -> float:
    """Largest planar face lying in z = 0."""
    return max((f.area for f in part.faces()
                if f.geom_type == GeomType.PLANE and abs(f.bounding_box().max.Z) < 1e-4), default=0.0)


def sharp_convex_edges(part, max_deg=30.0):
    """Edges where the surface turns outwards by more than max_deg."""
    seen = {}
    for f in part.faces():
        for e in f.edges():
            seen.setdefault(e, []).append(f)
    bad = []
    for e, fs in seen.items():
        if len(fs) != 2 or e.length < 1e-3:
            continue
        def angle(at):
            n1, n2 = (f.normal_at(e.position_at(at)) for f in fs)
            return math.degrees(math.acos(max(-1.0, min(1.0, n1.dot(n2)))))
        at = max((i / 10 for i in range(1, 10)), key=angle)      # its sharpest spot
        p, ang = e.position_at(at), angle(at)
        if ang <= max_deg:
            continue
        n1, n2 = (f.normal_at(p) for f in fs)
        # convex: a point just inside along -(n1+n2) is material and the one outside is not,
        # and stepping along one face's normal from the edge leaves the part on both sides
        step = 0.02
        d = (n1 + n2).normalized() if (n1 + n2).length > 1e-6 else Vector(0, 0, 0)
        t = e.tangent_at(at)
        side = t.cross(n1).normalized()
        # inside face 1 the material lies where the face continues; test both directions
        on1 = [q for q in (p + side * step, p - side * step) if fs[0].is_inside(q, 1e-3)]
        convex = bool(on1) and (on1[0] - p).dot(n2) < 0 and not part.is_inside(tuple(p + d * step))
        if convex:
            bad.append((round(p.X, 2), round(p.Y, 2), round(p.Z, 2), round(ang)))
    return bad
