#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Stefan Kremer
# SPDX-License-Identifier: GPL-3.0-or-later
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

FILE_START_RE = re.compile(r"^--- FILE\s+/?([^\s(]+)(?:\s*\([^)]*\))?\s*---$")
FILE_END_RE = re.compile(r"^--- END\s+/?([^\s-]+)\s*---$")


def split_dump(lines: list[str], out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []

    current_name: str | None = None
    buffer: list[str] = []

    for line in lines:
        stripped = line.rstrip("\r\n")
        start_match = FILE_START_RE.match(stripped.strip())
        if start_match:
            current_name = Path(start_match.group(1)).name
            buffer = []
            continue

        end_match = FILE_END_RE.match(stripped.strip())
        if end_match and current_name is not None:
            target = out_dir / current_name
            content = "\n".join(buffer).strip()
            target.write_text((content + "\n") if content else "", encoding="utf-8")
            written.append(target)
            current_name = None
            buffer = []
            continue

        if current_name is not None:
            if stripped.startswith("ERR:") or stripped.startswith("OK:"):
                continue
            buffer.append(stripped)

    return written


def main() -> None:
    parser = argparse.ArgumentParser(description="Split serial DUMP output into CSV files.")
    parser.add_argument("dump_file", nargs="?", type=Path, help="Path to saved DUMP log (or read from stdin)")
    parser.add_argument("--out-dir", type=Path, default=Path("notes-private"), help="Output directory")
    args = parser.parse_args()

    if args.dump_file:
        lines = args.dump_file.read_text(encoding="utf-8", errors="replace").splitlines()
    else:
        lines = sys.stdin.read().splitlines()

    files = split_dump(lines, args.out_dir)
    if not files:
        print("No FILE/END blocks found.", file=sys.stderr)
        sys.exit(1)

    for path in files:
        print(f"Wrote {path}")


if __name__ == "__main__":
    main()
