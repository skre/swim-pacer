# SPDX-FileCopyrightText: 2026 Stefan Kremer
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Import this first: puts scripts/ and the board's geometry.py on the path."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out"
for p in (ROOT / "scripts", ROOT.parent.parent / "hardware" / "rev-a" / "scripts"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
