# SPDX-FileCopyrightText: 2026 Stefan Kremer
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Write STEP and STL of every printed part and an overview picture to out/."""
from collections import Counter
from pathlib import Path

import numpy as np
from build123d import Rot, export_step, export_stl

import button_sample as B
import dummies as D
import params as P
import render

OUT = Path(__file__).resolve().parent.parent / "out"

PARTS = {
    "dummy-large": lambda: D.dummy(P.LARGE),
    "dummy-small": lambda: D.dummy(P.SMALL),
    "sample-top": B.sample_top,
    "sample-base": B.sample_base,
    "insert-tpu-flat": lambda: B.insert_tpu(0.5, False),
    "insert-tpu-folded": lambda: B.insert_tpu(0.5, True),
    "mould-a": lambda: B.mould()[0],
    "mould-b": lambda: B.mould()[1],
}


def stl_facts(path: Path) -> tuple[float, int, float, np.ndarray]:
    """(volume, number of open or doubled edges, size in x, centre of mass) of a binary STL."""
    raw = path.read_bytes()
    n = int(np.frombuffer(raw, "<u4", 1, 80)[0])
    rec = np.frombuffer(raw, np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), n, 84)
    v = rec["v"].astype(float)
    tets = np.einsum("ij,ij->i", v[:, 0], np.cross(v[:, 1], v[:, 2])) / 6
    volume = tets.sum()
    centre = (tets[:, None] * v.sum(1) / 4).sum(0) / volume
    keys = [[tuple(np.round(p, 4)) for p in t] for t in v]
    edges = Counter((t[i], t[(i + 1) % 3]) for t in keys for i in range(3) if t[i] != t[(i + 1) % 3])
    open_edges = sum(1 for (a, b), c in edges.items() if c != edges.get((b, a), 0))
    return volume, open_edges, float(np.ptp(v[:, :, 0])), centre


def main() -> None:
    OUT.mkdir(exist_ok=True)
    parts = {stem: build() for stem, build in PARTS.items()}
    for stem, part in parts.items():
        part.label = stem
        export_step(part, OUT / f"{stem}.step")
        export_stl(part, OUT / f"{stem}.stl", tolerance=0.02, angular_tolerance=0.1)
        print(stem, "%.1f cm3" % (part.volume / 1000), "open edges:", stl_facts(OUT / f"{stem}.stl")[1])
    p, flip = parts, Rot(180, 0, 0)
    render.sheet([[(p["dummy-large"], "tilted"), (p["dummy-small"], "tilted")],
                  [(p["sample-top"], "tilted"), (p["sample-base"], "tilted")],
                  [(p["insert-tpu-flat"], "front"), (flip * p["insert-tpu-folded"], "front")],
                  [(flip * p["mould-a"], "tilted"), (p["mould-b"], "tilted")]], OUT / "overview.png", 8)


if __name__ == "__main__":
    main()
