# SPDX-FileCopyrightText: 2026 Stefan Kremer
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Import KiCad's pcbnew quietly: `from kicad_env import pcbnew`.

KiCad 10 warns on import that the SWIG API is deprecated (fatal under
`python -W error`), and pcbnew.LoadBoard prints the wxWidgets assert
`"traits" failed in Get(): create wxApp before calling this` when no wx
application object exists. Both are noise for these scripts; this module
silences the first and removes the cause of the second.

load_board(path) returns one shared BOARD per file, so the test modules do not
each load their own copy. KiCad 10's SWIG layer showed sporadic segfaults in a
process holding several boards (seen in BOARD.GetBoardEdgesBoundingBox, which
test_board therefore no longer calls).
"""
import pathlib
import warnings

with warnings.catch_warnings():
    warnings.simplefilter("ignore", DeprecationWarning)
    import wx
    import pcbnew  # noqa: F401  (re-exported)

APP = wx.GetApp() or wx.App(False)   # no window is opened

_BOARDS = {}


def load_board(path):
    """pcbnew.LoadBoard, once per file per process (see the module docstring)."""
    key = str(pathlib.Path(path).resolve())
    if key not in _BOARDS:
        _BOARDS[key] = pcbnew.LoadBoard(key)
    return _BOARDS[key]
