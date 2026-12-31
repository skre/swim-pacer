# SPDX-FileCopyrightText: 2026 Stefan Kremer
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Shaded PNG views of parts, for looking at them without a CAD program."""
import numpy as np
from PIL import Image

VIEWS = {   # name: (right, up, towards viewer)
    "front": ((1, 0, 0), (0, 1, 0), (0, 0, 1)),
    "back": ((-1, 0, 0), (0, 1, 0), (0, 0, -1)),
    "side": ((0, 1, 0), (0, 0, 1), (1, 0, 0)),
    "below": ((1, 0, 0), (0, 0, 1), (0, -1, 0)),
    "tilted": ((0.94, 0.0, -0.34), (0.17, 0.87, 0.47), (0.30, -0.50, 0.82)),
}


def view(part, name="front", scale=10, colour=(0.36, 0.40, 0.45), margin=3.0, relief=False):
    """z-buffer rendering with smooth normals; scale in pixels per millimetre. relief: deeper is darker."""
    r, u, w = (np.array(v, float) for v in VIEWS[name])
    w /= np.linalg.norm(w); r -= w * (r @ w); r /= np.linalg.norm(r); u = np.cross(w, r)
    verts, tris = part.tessellate(0.02, 0.1)
    v = np.array([tuple(p) for p in verts]); t = np.array(tris)
    p = np.c_[v @ r, v @ u, v @ w]
    lo = p[:, :2].min(0) - margin
    wh = np.ceil((p[:, :2].max(0) + margin - lo) * scale).astype(int)
    depth = np.full((wh[1], wh[0]), -1e9); img = np.ones((wh[1], wh[0], 3))
    light = np.array([-0.35, 0.55, 0.76]); light /= np.linalg.norm(light)
    for a, b, c in t:
        n3 = np.cross(p[b] - p[a], p[c] - p[a]); ln = np.linalg.norm(n3)
        if ln < 1e-12 or n3[2] <= 0:
            continue
        n3 /= ln
        q = (p[[a, b, c], :2] - lo) * scale
        x0, y0 = np.floor(q.min(0)).astype(int); x1, y1 = np.ceil(q.max(0)).astype(int) + 1
        xs, ys = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
        d = (q[1, 1] - q[2, 1]) * (q[0, 0] - q[2, 0]) + (q[2, 0] - q[1, 0]) * (q[0, 1] - q[2, 1])
        if abs(d) < 1e-9:
            continue
        l0 = ((q[1, 1] - q[2, 1]) * (xs - q[2, 0]) + (q[2, 0] - q[1, 0]) * (ys - q[2, 1])) / d
        l1 = ((q[2, 1] - q[0, 1]) * (xs - q[2, 0]) + (q[0, 0] - q[2, 0]) * (ys - q[2, 1])) / d
        l2 = 1 - l0 - l1
        z = l0 * p[a, 2] + l1 * p[b, 2] + l2 * p[c, 2]
        ok = (l0 >= -1e-6) & (l1 >= -1e-6) & (l2 >= -1e-6)
        sub = depth[y0:y1, x0:x1]; ok &= z > sub
        sub[ok] = z[ok]
        k = 0.30 + 0.70 * max(0.0, n3 @ light) + 0.35 * max(0.0, 2 * (n3 @ light) * n3[2] - light[2]) ** 24
        img[y0:y1, x0:x1][ok] = np.clip(np.array(colour) * 1.55 * k, 0, 1)
    if relief:
        seen = depth > -1e8
        near, far = depth[seen].max(), depth[seen].min()
        img[seen] *= (0.35 + 0.65 * (depth[seen] - far) / (near - far))[:, None]
    return Image.fromarray((img[::-1] * 255).astype("uint8"))


def sheet(rows, path, scale=8):
    """rows: list of lists of (part, view name); written as one PNG."""
    paste([[view(part, name, scale) for part, name in row] for row in rows], path)


def paste(imgs, path):
    """Rows of pictures as one PNG."""
    w = max(sum(i.width for i in row) for row in imgs)
    h = sum(max(i.height for i in row) for row in imgs)
    out, y = Image.new("RGB", (w, h), "white"), 0
    for row in imgs:
        x = 0
        for i in row:
            out.paste(i, (x, y)); x += i.width
        y += max(i.height for i in row)
    out.save(path)
