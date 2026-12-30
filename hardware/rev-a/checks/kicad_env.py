# SPDX-FileCopyrightText: 2026 Stefan Kremer
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Import KiCad's pcbnew quietly: `from kicad_env import pcbnew`.

KiCad 10 warns on import that the SWIG API is deprecated (fatal under
`python -W error`), and pcbnew.LoadBoard prints the wxWidgets assert
`"traits" failed in Get(): create wxApp before calling this` when no wx
application object exists. Both are noise for these scripts; this module
silences the first and removes the cause of the second.
"""
import warnings

with warnings.catch_warnings():
    warnings.simplefilter("ignore", DeprecationWarning)
    import wx
    import pcbnew  # noqa: F401  (re-exported)

APP = wx.GetApp() or wx.App(False)   # no window is opened
