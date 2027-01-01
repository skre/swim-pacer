# SPDX-FileCopyrightText: 2026 Stefan Kremer
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Write the shell draft to draft/. Nothing in there is for ordering.

The STEP files stay in the device frame, the STL files lie as they are printed: the front shell on
its seal face, the cover on its back.
"""
from pathlib import Path

import numpy as np
from build123d import Box, Color, Compound, Pos, Rot, export_step, export_stl
from PIL import Image

import render
import shells as S

OUT = Path(__file__).resolve().parent.parent / "draft"
COLOURS = {"front shell": "slategray", "back cover": "steelblue", "board": "seagreen", "module and parts": "silver",
           "switches": "gold", "display": "black", "cell": "orange", "coil": "peru"}


def _named(parts: dict, label: str) -> Compound:
    children = []
    for name, part in parts.items():
        solid = Compound(part.solids()) if len(part.solids()) > 1 else part.solid()
        solid.label, solid.color = name, Color(COLOURS[name])
        children.append(solid)
    return Compound(label=label, children=children)


def _slice(parts: dict, x: float):
    """Picture of a cut across the device at x, front side up, one colour per part."""
    corners = [Pos(x - 1, sy * 27, z) * Box(0.1, 0.1, 0.1) for sy in (1, -1) for z in (0, 17)]     # same frame for all
    out = None
    for name, part in parts.items():
        thin = part & (Pos(x - 0.1, 0, 0) * Box(0.2, 100, 100))
        if not thin.solids():
            continue
        rgb = tuple(Color(COLOURS[name]))[:3]
        img = np.array(render.view(Compound(list(thin.solids()) + corners), "side", 20, tuple(0.6 * c + 0.05 for c in rgb)))
        out = img if out is None else np.where((img < 250).any(2)[..., None], img, out)
    return Image.fromarray(out)


def main() -> None:
    OUT.mkdir(exist_ok=True)
    front, cover, inside = S.front_shell(), S.back_cover(), S.stand_ins()
    for name, part in (("front-shell", front), ("back-cover", cover)):
        part.label = name
        export_step(part, OUT / f"{name}.step")
        export_stl(Pos(0, 0, -part.bounding_box().min.Z) * part, OUT / f"{name}.stl", tolerance=0.02, angular_tolerance=0.1)
    # Both insides up, as if the device lay on its front and the cover was put down beside it
    lying = Pos(0, 0, S.P.THICKNESS) * Rot(180, 0, 0) * front
    beside = Pos(0, 58, 0) * cover
    export_step(_named({"front shell": lying, "back cover": beside}, "opened"), OUT / "opened.step")
    # Cut through the middle button, with everything inside
    x = S.P.BUTTONS["MID"][0]
    half = Pos(x - 50, 0, 0) * Box(100, 100, 100)
    cut = {name: part & half for name, part in {"front shell": front, "back cover": cover, **inside}.items()}
    export_step(_named({n: p for n, p in cut.items() if p.solids()}, "section"), OUT / "section.step")
    render.paste([[render.view(p, "front", 14, relief=True)] for p in (cover, lying)], OUT / "opened.png")
    everything = {"front shell": front, "back cover": cover, **inside}
    render.paste([[_slice(everything, at)] for at in (x, S.COIL_AT[0], S.P.SCREWS[0][0], S.P.PLASTIC_SCREWS[0][0])], OUT / "section.png")


if __name__ == "__main__":
    main()
