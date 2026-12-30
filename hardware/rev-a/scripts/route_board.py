# SPDX-FileCopyrightText: 2026 Stefan Kremer
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Routing of swim-pacer-rev-a (Task 7): tracks, vias and copper zones.

Run with KiCad's Python after scripts/build_board.py:

    $KIPY scripts/route_board.py [board.kicad_pcb]

The routing itself is data in scripts/route_data.py (tables grouped by net group,
board-local millimetres as in scripts/geometry.py). This script removes every track,
via and copper zone on the board (it owns all of them; build_board.py owns only rule
areas), draws the tables again, fills the zones and saves. Running it twice gives the
same board. It refuses while the board or a sheet is open in a KiCad editor.
"""
from __future__ import annotations

import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
PROJECT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(PROJECT / "checks"))
from kicad_env import pcbnew  # noqa: E402
import geometry as G  # noqa: E402
import route_data as D  # noqa: E402

mm = pcbnew.FromMM
LAYERS = {"F": pcbnew.F_Cu, "In1": pcbnew.In1_Cu, "In2": pcbnew.In2_Cu, "B": pcbnew.B_Cu}
_GRAVEYARD = []          # see build_board.py: keep SWIG proxies of removed items alive


def V(x, y):
    return pcbnew.VECTOR2I(mm(G.ORIGIN[0] + x), mm(G.ORIGIN[1] + y))


def refuse_if_locked(project: pathlib.Path):
    locks = sorted(p.name for p in project.glob("*.lck") if p.name.endswith((".kicad_pcb.lck", ".kicad_sch.lck")))
    if locks:
        raise SystemExit(f"refusing: KiCad editor open ({', '.join(locks)}); close it first")


class Nets:
    def __init__(self, board):
        self.by_short = {}
        for name, n in board.GetNetsByName().items():
            name = str(name)
            if name:
                self.by_short.setdefault(name.split("/")[-1], []).append(n)

    def __call__(self, short):
        found = self.by_short.get(short, [])
        if len(found) != 1:
            raise SystemExit(f"net {short!r}: {len(found)} matches")
        return found[0]


def remove_owned(board):
    doomed = list(board.GetTracks()) + [z for z in board.Zones()
                                        if not z.GetIsRuleArea() or z.GetZoneName().startswith(D.RULE_PREFIX)]
    for item in doomed:
        board.Remove(item)
    _GRAVEYARD.extend(doomed)


def add_track(board, net, layer, width, pts):
    for a, b in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(V(*a)); t.SetEnd(V(*b))
        t.SetLayer(LAYERS[layer]); t.SetWidth(mm(width)); t.SetNet(net)
        board.Add(t)


def add_via(board, net, x, y, kind):
    dia, drill = D.VIA_SIZES[kind]
    v = pcbnew.PCB_VIA(board)
    v.SetViaType(pcbnew.VIATYPE_THROUGH)
    v.SetPosition(V(x, y))
    v.SetWidth(mm(dia)); v.SetDrill(mm(drill)); v.SetNet(net)
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.SetFrontTentingMode(pcbnew.TENTING_MODE_TENTED)
    v.SetBackTentingMode(pcbnew.TENTING_MODE_TENTED)
    board.Add(v)


def add_zone(board, nets, z):
    zone = pcbnew.ZONE(board)
    zone.SetZoneName(z["name"])
    ls = pcbnew.LSET()
    ls.AddLayer(LAYERS[z["layer"]])
    zone.SetLayerSet(ls)
    zone.SetNet(nets(z["net"]))
    zone.SetAssignedPriority(z.get("priority", 0))
    zone.SetLocalClearance(mm(z.get("clearance", D.ZONE_CLEARANCE)))
    zone.SetMinThickness(mm(z.get("min_width", D.ZONE_MIN_WIDTH)))
    zone.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    zone.SetThermalReliefGap(mm(0.3)); zone.SetThermalReliefSpokeWidth(mm(0.5))
    zone.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    zone.SetFillMode(pcbnew.ZONE_FILL_MODE_POLYGONS)
    o = zone.Outline()
    o.NewOutline()
    for p in z["pts"]:
        o.Append(V(*p))
    for hole in z.get("holes", ()):
        o.NewHole()
        for p in hole:
            o.Append(V(*p), 0, o.HoleCount(0) - 1)
    board.Add(zone)
    return zone


def add_rule_area(board, a):
    zone = pcbnew.ZONE(board)
    zone.SetIsRuleArea(True)
    zone.SetZoneName(a["name"])
    ls = pcbnew.LSET()
    for l in a["layers"]:
        ls.AddLayer(LAYERS[l])
    zone.SetLayerSet(ls)
    zone.SetDoNotAllowZoneFills(a.get("fills", True))
    zone.SetDoNotAllowTracks(a.get("tracks", False))
    zone.SetDoNotAllowVias(a.get("vias", False))
    zone.SetDoNotAllowPads(False)
    zone.SetDoNotAllowFootprints(False)
    o = zone.Outline()
    o.NewOutline()
    for p in a["pts"]:
        o.Append(V(*p))
    board.Add(zone)


def build(board):
    nets = Nets(board)
    ds = board.GetDesignSettings()
    ds.m_TentViasFront = True        # ruling 3: every via tented (board setup and per via)
    ds.m_TentViasBack = True
    for group, items in D.TRACKS.items():
        for net, layer, width, pts in items:
            add_track(board, nets(net), layer, width, pts)
    for group, items in D.VIAS.items():
        for net, x, y, kind in items:
            add_via(board, nets(net), x, y, kind)
    for a in D.RULE_AREAS:
        add_rule_area(board, a)
    zones = [add_zone(board, nets, z) for z in D.ZONES]
    board.BuildConnectivity()
    pcbnew.ZONE_FILLER(board).Fill(zones)
    board.BuildConnectivity()


def main():
    path = pathlib.Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else PROJECT / "swim-pacer-rev-a.kicad_pcb"
    refuse_if_locked(path.parent)
    board = pcbnew.LoadBoard(str(path))
    remove_owned(board)
    build(board)
    pcbnew.SaveBoard(str(path), board)
    n_t = sum(1 for t in board.GetTracks() if t.Type() != pcbnew.PCB_VIA_T)
    n_v = sum(1 for t in board.GetTracks() if t.Type() == pcbnew.PCB_VIA_T)
    print(f"saved {path}: {n_t} track segments, {n_v} vias, {len(D.ZONES)} zones")


if __name__ == "__main__":
    main()
