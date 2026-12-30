# SPDX-FileCopyrightText: 2026 Stefan Kremer
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Set the title block of every Rev A schematic sheet.

No KiCad MCP tool sets the title block, so this script writes KiCad 10's
`(title_block ...)` entry directly: it replaces an existing one, or inserts
one right after `(paper ...)`. Nothing else in the files changes.

    $KIPY checks/set_title_block.py            # apply
    $KIPY checks/set_title_block.py --dry-run  # only report

Same safety rules as set_flags.py: refuses while a schematic is open in KiCad,
is idempotent, and checks every file before writing any.
"""
from __future__ import annotations  # KiCad bundles Python 3.9

import sys

from set_flags import PROJECT, parse, refuse_if_locked

TITLE = "Swim Pacer Rev A"
REV = "A"
DATE = "2026-12-30"
LICENCE = "CERN-OHL-S-2.0"
# file -> sheet name (comment 2); sub-sheet names as in the root's Sheetname fields
SHEETS = {
    "swim-pacer-rev-a.kicad_sch": "root",
    "power.kicad_sch": "power",
    "mcu.kicad_sch": "mcu",
    "sensors_ui.kicad_sch": "sensors_ui",
    "feedback.kicad_sch": "feedback",
}


def block(sheet: str) -> str:
    return (
        "(title_block\n"
        f'\t\t(title "{TITLE}")\n'
        f'\t\t(date "{DATE}")\n'
        f'\t\t(rev "{REV}")\n'
        f'\t\t(comment 1 "{LICENCE}")\n'
        f'\t\t(comment 2 "{sheet}")\n'
        "\t)"
    )


def plan(text: str, sheet: str) -> tuple[int, int, str] | None:
    """(start, end, replacement) that makes the title block right, or None."""
    (sch,) = parse(text).children
    if sch.head != "kicad_sch":
        raise ValueError("not a schematic")
    want = block(sheet)
    tbs = [ch for ch in sch.children if ch.head == "title_block"]
    if len(tbs) > 1:
        raise ValueError("more than one title_block")
    if tbs:
        tb = tbs[0]
        return None if text[tb.start:tb.end] == want else (tb.start, tb.end, want)
    papers = [ch for ch in sch.children if ch.head == "paper"]
    if len(papers) != 1:
        raise ValueError("no single (paper ...) entry to insert after")
    p = papers[0]
    return (p.end, p.end, "\n\t" + want)


def main(argv: list[str]) -> int:
    dry = "--dry-run" in argv
    if refuse_if_locked():
        return 2
    pending = []
    for name, sheet in SHEETS.items():
        path = PROJECT / name
        if not path.exists():
            print(f"error: {name} missing; nothing written")
            return 1
        text = path.read_text()
        try:
            edit = plan(text, sheet)
        except ValueError as e:
            print(f"error: {name}: {e}; nothing written")
            return 1
        if edit:
            print(f"{name}: title block -> {TITLE} / rev {REV} / {DATE} / {LICENCE} / {sheet}")
            pending.append((path, text, edit))
    if not pending:
        print("all title blocks already set")
    elif dry:
        print("dry run: nothing written")
    else:
        for path, text, (start, end, new) in pending:
            path.write_text(text[:start] + new + text[end:])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
