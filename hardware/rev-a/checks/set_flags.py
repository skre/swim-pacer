# SPDX-FileCopyrightText: 2026 Stefan Kremer
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Set the DNP / BOM / position-file attributes of placed symbols.

No KiCad MCP tool can set these symbol attributes, so this script does it by a
minimal text edit of the .kicad_sch files: for each placed symbol whose
reference is named below it rewrites only the values inside its own
`(in_bom ..)`, `(on_board ..)`, `(in_pos_files ..)` and `(dnp ..)` entries.
Nothing else in the files changes (no reformatting).

Run with KiCad's Python from hardware/rev-a or anywhere:

    $KIPY checks/set_flags.py            # apply
    $KIPY checks/set_flags.py --dry-run  # only report

It is idempotent, refuses to run while a schematic is open in KiCad (a
`*.kicad_sch.lck` exists; a project lock alone only prints a note), prints
every change, and exits non-zero if a named reference is missing or placed
more than once. `--dry-run` says so and writes nothing.
"""
from __future__ import annotations  # KiCad bundles Python 3.9

import pathlib
import sys

PROJECT = pathlib.Path(__file__).resolve().parent.parent

# Spare positions, not fitted: Qi tuning capacitors C3, C5 (parts.md, Qi receiver
# coil) and U3 calibration resistors R3, R5 (power sheet).
DNP = ["C3", "C5", "R3", "R5"]
# On the board but nothing to assemble: Tag-Connect pads, wire pads, test pads.
NOT_ASSEMBLED = ["J3", "J4", "J5", "J6", "J7", "TP1", "TP2", "TP3", "TP4", "TP5"]

WANTED: dict[str, dict[str, str]] = {}
for _ref in DNP:
    WANTED[_ref] = {"in_bom": "no", "on_board": "yes", "in_pos_files": "no", "dnp": "yes"}
for _ref in NOT_ASSEMBLED:
    WANTED[_ref] = {"in_bom": "no", "on_board": "yes", "in_pos_files": "no", "dnp": "no"}


class Node:
    __slots__ = ("start", "end", "depth", "children", "head")

    def __init__(self, start: int, depth: int):
        self.start, self.end, self.depth = start, -1, depth
        self.children: list[Node] = []
        self.head = ""


def parse(text: str) -> Node:
    """S-expression tree of `text` with character spans (strings handled)."""
    root = Node(-1, -1)
    stack = [root]
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if c == '"':
            i += 1
            while text[i] != '"':
                i += 2 if text[i] == "\\" else 1
        elif c == "(":
            node = Node(i, len(stack) - 1)
            j = i + 1
            while j < n and text[j] not in ' \t\r\n()"':
                j += 1
            node.head = text[i + 1:j]
            stack[-1].children.append(node)
            stack.append(node)
        elif c == ")":
            stack.pop().end = i + 1
        i += 1
    if len(stack) != 1:
        raise ValueError("unbalanced parentheses")
    return root


def string_arg(text: str, node: Node) -> str:
    """First quoted argument of `node`, e.g. X of (reference "X")."""
    s = text.index('"', node.start)
    e = s + 1
    while text[e] != '"':
        e += 2 if text[e] == "\\" else 1
    return text[s + 1:e]


def walk(node: Node):
    for ch in node.children:
        yield ch
        yield from walk(ch)


def placed_symbols(text: str):
    """(references, symbol node) for each placed symbol of a schematic file."""
    (sch,) = parse(text).children
    for sym in sch.children:
        if sym.head != "symbol":
            continue
        inst = [ch for ch in sym.children if ch.head == "instances"]
        refs = {string_arg(text, r) for i in inst for r in walk(i) if r.head == "reference"}
        yield refs, sym


def refuse_if_locked() -> bool:
    """True (and a message) if a schematic is open in KiCad.

    A schematic lock means KiCad would overwrite our edit on its next save, so
    refuse. A project lock alone (`~*.kicad_pro.lck`, KiCad's project window) is
    harmless for the files edited here; only say that it is there.
    """
    locks = sorted(PROJECT.glob("*.kicad_sch.lck"))  # KiCad names them ~<sheet>.kicad_sch.lck
    if locks:
        print(f"refusing: schematic open in KiCad ({', '.join(p.name for p in locks)})")
        return True
    pro = sorted(PROJECT.glob("*.kicad_pro.lck"))
    if pro:
        print(f"note: project open in KiCad ({', '.join(p.name for p in pro)}); no schematic lock, continuing")
    return False


def main(argv: list[str]) -> int:
    dry = "--dry-run" in argv
    if refuse_if_locked():
        return 2
    found = {ref: [] for ref in WANTED}
    pending = []  # (path, text, edits)
    for path in sorted(PROJECT.glob("*.kicad_sch")):
        text = path.read_text()
        edits = []  # (start, end, replacement)
        for refs, sym in placed_symbols(text):
            for ref in refs & WANTED.keys():
                found[ref].append(path.name)
                attrs = {ch.head: ch for ch in sym.children if ch.head in WANTED[ref]}
                missing = WANTED[ref].keys() - attrs.keys()
                if missing:
                    print(f"{path.name}: {ref} has no {sorted(missing)} entry; not editing by insertion")
                    return 1
                for key, val in WANTED[ref].items():
                    node = attrs[key]
                    old = text[node.start:node.end]
                    new = f"({key} {val})"
                    if old != new:
                        edits.append((node.start, node.end, new))
                        print(f"{path.name}: {ref}: {old} -> {new}")
        if edits:
            pending.append((path, text, edits))
    bad = {ref: files for ref, files in found.items() if len(files) != 1}
    for ref, files in sorted(bad.items()):
        print(f"error: {ref} placed {len(files)} times ({', '.join(files) or 'nowhere'})")
    if bad:
        print("nothing written")
        return 1
    if not pending:
        print("all flags already set")
    elif dry:
        print("dry run: nothing written")
    else:
        for path, text, edits in pending:
            for start, end, new in sorted(edits, reverse=True):
                text = text[:start] + new + text[end:]
            path.write_text(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
