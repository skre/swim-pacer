# SPDX-FileCopyrightText: 2026 Stefan Kremer
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Geometry helpers for the Task 7 routing checks (track widths, net path lengths).

Used by checks/test_board.py and checks/test_routing.py; KiCad's own Python.
"""
import heapq
import math

from kicad_env import pcbnew

mm = pcbnew.ToMM

# Ruling 4: >= 0.4 mm on these nets (currents in the Task 7 report)
WIDE_NETS = ("VBAT", "VQI_5V", "QI_AC1", "QI_AC2", "MOTOR_N", "QI_COIL", "QI_RECT")
# Parts whose pads cannot take a 0.4 mm track (pad width < 0.4 mm or pitch <= 0.5 mm):
# U3 VQFN-20 0.5 mm pitch, 0.24 mm leads; U4/U8 DSBGA 0.4 mm pitch, 0.23 mm lands;
# U5 X2SON-4 0.31 mm pads 0.12 mm from the thermal pad; Q1/Q2 SOT-883 0.25 mm gate/source
# pads 0.2 mm apart; D2 SOD-882 0.4 mm pads.
NECK_PARTS = ("U3", "U4", "U5", "U8", "Q1", "Q2", "D2")
NECK_MIN = 0.2          # mm, or the pad's width if narrower
NECK_MAX_LEN = 1.0      # mm of narrow track per pad
V3V0_MIN = 0.25         # ruling 4: V3V0 distribution outside fan-outs
FANOUT_MIN = 0.15
EPS = 1e-4


def short(net):
    return net.split("/")[-1]


def tracks_of(board, nets):
    return [t for t in board.GetTracks()
            if t.Type() in (pcbnew.PCB_TRACE_T, pcbnew.PCB_ARC_T) and short(t.GetNetname()) in nets]


def _pt(v):
    return (round(mm(v.x), 4), round(mm(v.y), 4))


def _pads_at(board, track, point):
    v = pcbnew.VECTOR2I(pcbnew.FromMM(point[0]), pcbnew.FromMM(point[1]))
    hits = []
    for f in board.GetFootprints():
        for p in f.Pads():
            if p.GetNetname() == track.GetNetname() and p.IsOnLayer(track.GetLayer()) and p.HitTest(v):
                hits.append(p)
    return hits


def width_violations(board, nets, minw, neck_parts=NECK_PARTS, neck_min=NECK_MIN,
                     max_len=NECK_MAX_LEN):
    """Narrow segments must form chains <= max_len that end on a pad of neck_parts
    (any pad if neck_parts is None), each segment >= min(neck_min, pad width)."""
    narrow = [t for t in tracks_of(board, nets) if mm(t.GetWidth()) < minw - EPS]
    # chains: narrow segments joined end to end on the same layer and net
    parent = list(range(len(narrow)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    ends = {}
    for i, t in enumerate(narrow):
        for p in (_pt(t.GetStart()), _pt(t.GetEnd())):
            key = (t.GetNetname(), t.GetLayer(), p)
            if key in ends:
                parent[find(i)] = find(ends[key])
            else:
                ends[key] = i
    chains = {}
    for i in range(len(narrow)):
        chains.setdefault(find(i), []).append(narrow[i])
    bad = []
    for segs in chains.values():
        net = short(segs[0].GetNetname())
        length = sum(mm(s.GetLength()) for s in segs)
        pads = {}
        for s in segs:
            for p in (_pt(s.GetStart()), _pt(s.GetEnd())):
                for pad in _pads_at(board, s, p):
                    pads[(pad.GetParentFootprint().GetReference(), pad.GetNumber())] = pad
        where = "%s %.2f,%.2f" % (net, mm(segs[0].GetStart().x) - 100, mm(segs[0].GetStart().y) - 100)
        ok_pads = {k: p for k, p in pads.items() if neck_parts is None or k[0] in neck_parts}
        if not ok_pads:
            bad.append(f"{where}: narrow track not ending on an allowed pad {sorted(pads)}")
            continue
        if length > max_len * len(ok_pads) + EPS:
            bad.append(f"{where}: neck-down {length:.2f} mm > {max_len} mm per pad")
        floor = min(min(neck_min, mm(min(p.GetSize().x, p.GetSize().y))) for p in ok_pads.values())
        for s in segs:
            if mm(s.GetWidth()) < floor - EPS:
                bad.append(f"{where}: {mm(s.GetWidth()):.3f} mm < {floor:.3f} mm")
    return bad


def _seg_dist(p, a, b):
    ax, ay = a; bx, by = b; px, py = p
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
    return math.hypot(ax + t * dx - px, ay + t * dy - py)


def net_graph(board, net, widths=None):
    """Undirected graph of a net's copper. Nodes are (point, layer): track ends and via
    centres (a via node exists on every copper layer, joined at zero length). Two items
    are joined where their copper touches (a track end lying on another track, a track
    end inside a via), not only where coordinates coincide; edges carry the distance
    along the copper. Pads are joined in path_length (copper through the pad)."""
    segs = [(_pt(t.GetStart()), _pt(t.GetEnd()), t) for t in tracks_of(board, (net,))]
    nodes = []          # (point, layer, half-size of the item the node belongs to)
    for a, b, t in segs:
        w2 = mm(t.GetWidth()) / 2
        nodes += [(a, t.GetLayer(), w2), (b, t.GetLayer(), w2)]
    cu = list(board.GetEnabledLayers().CuStack())
    vias = [(_pt(v.GetPosition()), mm(v.GetWidth(pcbnew.F_Cu)) / 2) for v in vias_of(board, net)]
    for c, r in vias:
        nodes += [(c, l, r) for l in cu]
    g = {}
    half = {}
    for p, l, h in nodes:
        half[(p, l)] = max(h, half.get((p, l), 0.0))

    def edge(a, b, d=None, w=None):
        d = math.dist(a[0], b[0]) if d is None else d
        g.setdefault(a, {})[b] = min(d, g.get(a, {}).get(b, 1e9))
        g.setdefault(b, {})[a] = min(d, g.get(b, {}).get(a, 1e9))
        if widths is not None and w is not None:
            widths[(a, b)] = widths[(b, a)] = max(w, widths.get((a, b), 0.0))
    for c, r in vias:
        for l1, l2 in zip(cu, cu[1:]):
            edge((c, l1), (c, l2), 0.0)
    for a, b, t in segs:
        lay, w2 = t.GetLayer(), mm(t.GetWidth()) / 2
        on = {(p, l) for p, l, h in nodes if l == lay and _seg_dist(p, a, b) <= w2 + h + EPS}
        on |= {(a, lay), (b, lay)}
        L = math.dist(a, b)

        def along(n):
            p = n[0]
            if L == 0:
                return 0.0
            return max(0.0, min(L, ((p[0] - a[0]) * (b[0] - a[0]) + (p[1] - a[1]) * (b[1] - a[1])) / L))
        chain = sorted(on, key=along)
        for n1, n2 in zip(chain, chain[1:]):
            edge(n1, n2, abs(along(n2) - along(n1)), 2 * w2)
    return g, half


def pad_of(board, ref, num):
    return next(p for p in board.FindFootprintByReference(ref).Pads() if p.GetNumber() == num)


def terminals(g, half, pad):
    """Graph nodes whose copper (track end or via) touches the pad on one of its layers."""
    return {n for n in g if pad.IsOnLayer(n[1]) and
            pad.HitTest(pcbnew.VECTOR2I(pcbnew.FromMM(n[0][0]), pcbnew.FromMM(n[0][1])),
                        pcbnew.FromMM(half.get(n, 0.0)))}


def path_length(board, net, pad_a, pad_b):
    """Shortest copper path (mm) between two pads of a net; None if not connected.
    Copper through any pad of the net counts (e.g. a pull-up pad on the way)."""
    r = path_detail(board, net, pad_a, pad_b)
    return None if r is None else r[0]


def path_detail(board, net, pad_a, pad_b):
    """(length, steps) of the shortest copper path between two pads, or None. steps is a
    list of (from_node, to_node, length, track_width or None); None marks a step through a
    pad or a via (no track). Nodes are ((x, y), layer) in page millimetres."""
    widths = {}
    g, half = net_graph(board, net, widths)
    for f in board.GetFootprints():
        for p in f.Pads():
            if short(p.GetNetname()) == net:
                ts = sorted(terminals(g, half, p))
                for x, y in zip(ts, ts[1:]):
                    g.setdefault(x, {})[y] = min(math.dist(x[0], y[0]), g.get(x, {}).get(y, 1e9))
                    g.setdefault(y, {})[x] = g[x][y]
    src, dst = terminals(g, half, pad_a), terminals(g, half, pad_b)
    if not src or not dst:
        return None
    dist = {s: 0.0 for s in src}
    prev = {}
    heap = [(0.0, s) for s in src]
    while heap:
        d, u = heapq.heappop(heap)
        if u in dst:
            steps = []
            while u in prev:
                p = prev[u]
                steps.append((p, u, g[p][u], widths.get((p, u))))
                u = p
            return d, steps[::-1]
        if d > dist.get(u, 1e9):
            continue
        for v, w in g.get(u, {}).items():
            if d + w < dist.get(v, 1e9):
                dist[v] = d + w
                prev[v] = u
                heapq.heappush(heap, (d + w, v))
    return None


def stub_length(board, net, pad):
    """Length (mm) of the dead-end branch that ends on `pad`: copper from the pad to the
    nearest point where the net branches (three or more ways) or touches another pad of
    the net. 0 when the pad sits inline (copper enters and leaves it)."""
    g, half = net_graph(board, net)
    # merge the zero-length via stacks into one node
    root = {}

    def find(n):
        while root.get(n, n) != n:
            n = root[n]
        return n
    for a in g:
        for b, d in g[a].items():
            if d == 0.0:
                ra, rb = find(a), find(b)
                if ra != rb:
                    root[ra] = rb
    nb = {}
    for a in g:
        for b, d in g[a].items():
            ra, rb = find(a), find(b)
            if ra != rb:
                nb.setdefault(ra, {})[rb] = min(d, nb.get(ra, {}).get(rb, 1e9))
    others = set()
    for f in board.GetFootprints():
        for p in f.Pads():
            if short(p.GetNetname()) == net and p.m_Uuid.AsString() != pad.m_Uuid.AsString():
                others |= {find(n) for n in terminals(g, half, p)}
    start = {find(n) for n in terminals(g, half, pad)}
    if not start:
        return None
    if len(start) > 1:
        return 0.0
    stop = others | {n for n in nb if len(nb[n]) >= 3}
    dist = {s: 0.0 for s in start}
    heap = [(0.0, s) for s in start]
    while heap:
        d, u = heapq.heappop(heap)
        if u in stop:
            return d
        if d > dist.get(u, 1e9):
            continue
        for v, w in nb.get(u, {}).items():
            if d + w < dist.get(v, 1e9):
                dist[v] = d + w
                heapq.heappush(heap, (d + w, v))
    return None


def net_length(board, net):
    return sum(mm(t.GetLength()) for t in tracks_of(board, (net,)))


def vias_of(board, net):
    return [t for t in board.GetTracks() if t.Type() == pcbnew.PCB_VIA_T and short(t.GetNetname()) == net]


def geometry_of(path):
    """Sorted tracks, vias and filled pours of a board file (for the reproducibility check)."""
    b = pcbnew.LoadBoard(str(path))

    def local(v):
        return (round(mm(v.x) - 100, 4), round(mm(v.y) - 100, 4))
    out = []
    for t in b.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T:
            out.append(("via", t.GetNetname(), local(t.GetPosition()), mm(t.GetWidth(pcbnew.F_Cu)),
                        mm(t.GetDrillValue())))
        else:
            out.append(("track", t.GetNetname(), t.GetLayer(), local(t.GetStart()), local(t.GetEnd()),
                        mm(t.GetWidth())))
    for z in b.Zones():
        if z.GetIsRuleArea():
            if z.GetZoneName().startswith("RT_"):     # rule areas owned by route_board.py
                o = z.Outline()
                pts = tuple(local(o.CVertex(i)) for i in range(o.TotalVertices()))
                out.append(("rule_area", z.GetZoneName(), tuple(z.GetLayerSet().CuStack()), pts,
                            z.GetDoNotAllowTracks(), z.GetDoNotAllowVias(), z.GetDoNotAllowZoneFills(),
                            z.GetDoNotAllowPads(), z.GetDoNotAllowFootprints()))
            continue
        o = z.Outline()
        pts = tuple(local(o.CVertex(i)) for i in range(o.TotalVertices()))
        fills = tuple(round(mm(mm(z.GetFilledPolysList(l).Area())), 2) for l in z.GetLayerSet().CuStack())
        out.append(("zone", z.GetZoneName(), z.GetNetname(), tuple(z.GetLayerSet().CuStack()), pts, fills))
    return sorted(out, key=repr)


def strip_copper(path):
    """Remove tracks, vias and pours (keep rule areas): the build_board.py state."""
    b = pcbnew.LoadBoard(str(path))
    for item in list(b.GetTracks()) + [z for z in b.Zones() if not z.GetIsRuleArea()]:
        b.Remove(item)
    pcbnew.SaveBoard(str(path), b)


if __name__ == "__main__":
    # run in a separate process: loading a second board file in the test process would
    # unload the project of the board the tests hold
    import json
    import sys
    if sys.argv[1] == "strip":
        strip_copper(sys.argv[2])
    elif sys.argv[1] == "geometry":
        print(json.dumps(geometry_of(sys.argv[2])))
