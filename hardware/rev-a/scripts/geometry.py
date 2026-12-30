# SPDX-FileCopyrightText: 2026 Stefan Kremer
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Shared mechanical numbers of the Rev A board (Task 6).

Board-local millimetres: origin at the board's top-left corner, x to the
right, y down, seen from the FRONT (display side, buttons at the top). The
board file places this origin at ORIGIN on the KiCad page. Used by
build_board.py (to draw), checks/fit_model.py and checks/test_board.py (to
check), and recorded for the enclosure in parts.md, "Mechanical interface".
"""

ORIGIN = (100.0, 100.0)          # KiCad page position of board-local (0, 0)

# ------------------------------------------------------------------ board
BOARD_W, BOARD_H, CORNER_R = 44.0, 30.0, 6.0
THICKNESS = 0.8

# JLCPCB standard 2-layer capabilities (jlcpcb.com/capabilities/pcb-capabilities,
# read 2026-12-30) with margin; see README "Design rules".
RULES = dict(
    min_clearance=0.10,          # JLC min 0.10 (1 oz); netclasses use 0.15
    min_track=0.10,              # JLC min 0.10; netclasses use 0.15+
    min_via_diameter=0.40,       # JLC min 0.25; via dia = hole + 0.15 "preferred"
    min_drill=0.20,              # JLC min 0.15, "preferred min via hole 0.2"
    min_via_annular=0.075,       # (0.40 - 0.20) / 2 is 0.10; JLC: dia >= hole + 0.1
    hole_to_hole=0.25,           # JLC via hole-to-hole 0.2
    hole_clearance=0.20,         # hole to copper of other nets (no JLC figure; IPC-ish margin)
    copper_edge=0.30,            # JLC routed edge >= 0.2
    silk_clearance=0.15,         # JLC pad to silkscreen 0.15
    min_silk_text_height=1.0,    # JLC min character height 1.0
    min_silk_text_thickness=0.15,  # JLC min line width 0.15
    mask_min_web=0.10,           # JLC solder mask bridge 0.10 (green)
)

NETCLASSES = {
    "Default": dict(clearance=0.15, track=0.15, via=0.45, drill=0.30),
    # IPC-2221 external, 35 um copper, +10 K: 0.30 mm ~ 1.0 A, 0.40 mm ~ 1.2 A
    "Power": dict(clearance=0.15, track=0.30, via=0.60, drill=0.30,
                  why="VBAT <= 0.35 A (motor 0.21 A start + OLED 32 mA + charge 90 mA); "
                      "VQI_5V/QI_RECT <= 0.37 A (ILIM); MOTOR_N 0.21 A; V3V0 < 50 mA; GND return",
                  patterns=["*/VBAT", "*/VQI_5V", "*/QI_RECT", "*/V3V0", "GND", "*/MOTOR_N"]),
    "QiAC": dict(clearance=0.20, track=0.40, via=0.60, drill=0.30,
                 why="Qi coil AC, about 0.5-0.7 A rms at 2 W, up to ~15 V peak (RECT OVP)",
                 patterns=["*/QI_AC1", "*/QI_AC2", "*/QI_COIL"]),
}

# ------------------------------------------------------------------ RF
# Raytac MDBT50Q-1MV2 spec Ver. L p.11-12: no ground/copper in a 3.8 mm band
# across the antenna end on every layer, as wide as possible, module at the
# board edge. U1's antenna end points to +X (right short edge), module end
# 0.2 mm inside the edge. Band = 3.8 mm from the module end + the 0.2 mm to
# the edge, full board height (extends past the outline on purpose).
U1_END_X = 43.65
ANT_KEEPOUT = (U1_END_X - 3.8, -1.0, BOARD_W + 1.0, BOARD_H + 1.0)

# ------------------------------------------------------------------ display
# EastRising ER-OLED0.96-1.3W, datasheet rev 3.0 p.8: panel 26.70 x 19.26,
# active area 21.744 x 10.864, 2.1 mm from the edge opposite the tail and
# centred on the long side; flex 15.5 wide, centred on the long (tail) edge.
PANEL_W, PANEL_H = 26.70, 19.26
PANEL_X0, PANEL_Y0 = 0.8, 7.5   # left edge 0.8 from the board edge; 0.65 from U1's body
PANEL = (PANEL_X0, PANEL_Y0, PANEL_X0 + PANEL_W, PANEL_Y0 + PANEL_H)
AA_W, AA_H, AA_FROM_TOP = 21.744, 10.864, 2.1
ACTIVE_AREA = (PANEL_X0 + (PANEL_W - AA_W) / 2, PANEL_Y0 + AA_FROM_TOP,
               PANEL_X0 + (PANEL_W + AA_W) / 2, PANEL_Y0 + AA_FROM_TOP + AA_H)
FLEX_W = 15.5
FLEX_X = (PANEL_X0 + (PANEL_W - FLEX_W) / 2, PANEL_X0 + (PANEL_W + FLEX_W) / 2)
FOLD_OUTER_MAX = 2.0             # drawn envelope; fit_model computes the real value
# 1.0 mm foam pads that carry the panel next to J1 (Dwgs.User)
PANEL_SUPPORTS = [
    (2.6, 8.6, 25.7, 11.6),      # along the top edge of the panel
    (4.2, 22.2, 6.2, 25.8),      # bottom-left, beside the flex, clear of the J3 guide holes
    (22.7, 22.2, 26.7, 25.8),    # bottom-right corner, beside the flex
]

# ------------------------------------------------------------------ holes
# M2: 2.2 mm hole (ISO 273 fine series), ISO 7380 button head dk 3.5 mm.
# KiCad MountingHole_2.2mm_M2_ISO7380: NPTH, no copper, courtyard r 2.0.
HOLE_FOOTPRINT = "MountingHole_2.2mm_M2_ISO7380"
HOLES = {"H1": (3.4, 3.4), "H2": (34.2, 10.3), "H3": (34.2, 27.5)}
HOLE_HEAD_KEEPOUT_R = 2.0        # no copper under the screw head (1.75) + 0.25
BOSS_R = 2.5                     # enclosure boss under the board (back): no parts

# ------------------------------------------------------------------ battery
# 27 x 22 mm, back side, under the display (plan: 22 x 27)
BATTERY_AREA = (4.6, 7.5, 31.6, 29.5)

# ------------------------------------------------------------------ silkscreen
# front, under the panel (x, y = text centre)
BOARD_MARKING = [
    ("SWIM PACER", 14.15, 21.6, 1.2),
    ("Rev A  2026-12-30", 14.15, 23.3, 1.0),
    ("CERN-OHL-S-2.0", 14.15, 24.9, 1.0),
]
# (ref, pad, text): placed next to that pad
PAD_LABELS = [("J2", "1", "+"), ("J2", "2", "-"), ("J5", "1", "+")]
# (ref, text): placed next to the part
PART_LABELS = [("J2", "VBAT"), ("J4", "COIL"), ("J5", "MOTOR"), ("J6", "PIEZO"), ("J7", "NTC")]

# Project DRC rules, written to swim-pacer-rev-a.kicad_dru by build_board.py
CUSTOM_RULES = """(version 1)
# U5 X2SON-4 (TI SBVS277C land pattern): pads 1-4 sit 0.12 mm from the thermal
# pad, below the 0.15 mm default but above JLCPCB's 0.10 mm minimum.
(rule "U5 X2SON pad to thermal pad"
  (condition "A.memberOfFootprint('U5') && B.memberOfFootprint('U5')")
  (constraint clearance (min 0.11mm)))

# U4, U8 DSBGA at 0.4 mm pitch: 0.23 mm NSMD lands with 0.33 mm mask openings
# leave a 0.07 mm mask web, below JLCPCB's 0.10 mm minimum, so the fab opens
# the mask over the whole ball field (ganged opening). Intended; ENIG finish.
(rule "DSBGA ganged mask opening"
  (condition "A.memberOfFootprint('U4') || A.memberOfFootprint('U8')")
  (constraint bridged_mask)
  (severity ignore))
"""

OWNED_ZONE_NAMES = {"ANT_KEEPOUT", "BATTERY_AREA", "J3_KEEPOUT"} | {
    f"{h}_{k}" for h in HOLES for k in ("HEAD", "BOSS")}

# ------------------------------------------------------------------ placement
# ref: (x, y, rotation, side)
PLACEMENT = {
    # ---- front: module at the right edge (antenna +X), panel, buttons, LED
    "U1": (U1_END_X - 7.75, 18.75, -90, "F"),
    "J1": (PANEL_X0 + PANEL_W / 2, 17.64, 0, "F"),   # y from checks/fit_model.py
    "SW1": (10.2, 3.9, 0, "F"),
    "SW2": (22.2, 3.9, 0, "F"),
    "SW3": (34.2, 3.9, 0, "F"),
    "D1": (29.2, 10.0, 90, "F"),
    "R23": (30.7, 10.0, 90, "F"),
    # ---- back, left edge: wire pads (wires leave to -X), SWD pads
    "J6": (2.0, 9.2, 90, "B"),
    "J5": (2.0, 15.6, 90, "B"),
    "J3": (2.55, 22.45, 90, "B"),
    # ---- back, top edge: coil wire pads (wires leave to -Y), Qi receiver
    "J4": (9.0, 1.95, 0, "B"),
    "C1": (9.0, 4.6, 0, "B"),
    "C2": (9.0, 6.2, 0, "B"),
    "C3": (9.0, 7.8, 0, "B"),
    "C4": (11.6, 5.8, 90, "B"),
    "C5": (13.2, 5.8, 90, "B"),
    "U3": (17.0, 4.8, 270, "B"),
    "C6": (14.4, 1.6, 0, "B"),
    "C7": (16.9, 1.6, 0, "B"),
    "C8": (19.4, 1.6, 0, "B"),
    "C15": (20.6, 4.4, 90, "B"),
    "C16": (22.0, 4.4, 90, "B"),
    "R7": (21.6, 1.0, 0, "B"),
    "C13": (12.7, 8.9, 90, "B"),
    "C12": (14.3, 8.9, 90, "B"),
    "C14": (15.65, 8.0, 90, "B"),
    "C9": (16.75, 8.0, 90, "B"),
    "C10": (18.05, 8.6, 90, "B"),
    "C11": (19.35, 8.0, 90, "B"),
    "R1": (15.0, 11.5, 90, "B"),
    "R2": (16.1, 11.5, 90, "B"),
    "R3": (17.2, 11.5, 90, "B"),
    "R4": (18.3, 11.5, 90, "B"),
    "R5": (19.4, 11.5, 90, "B"),
    "R6": (20.5, 11.5, 90, "B"),
    # ---- back, top edge: NTC wire pads, battery connector (plug enters from -X)
    "J7": (26.0, 1.95, 0, "B"),
    "J2": (36.4, 3.3, 90, "B"),
    # LDO between J7 and J2, below the plug's insertion path
    "U5": (30.4, 7.0, 0, "B"),
    "C19": (28.4, 7.0, 90, "B"),
    "C20": (32.3, 7.0, 90, "B"),
    # ---- back, right of the H2 boss: charger
    "U4": (38.4, 8.4, 0, "B"),
    "C17": (38.4, 10.2, 0, "B"),
    "C18": (38.4, 11.25, 0, "B"),
    "R8": (38.4, 12.3, 0, "B"),
    "R9": (38.4, 13.35, 0, "B"),
    "R10": (38.4, 14.4, 0, "B"),
    # ---- back, under U1: battery sense, flash
    "Q2": (32.8, 13.7, 0, "B"),
    "Q3": (32.8, 15.3, 0, "B"),
    "R11": (35.0, 13.7, 0, "B"),
    "R12": (35.0, 14.75, 0, "B"),
    "R13": (35.0, 15.8, 0, "B"),
    "R14": (32.8, 16.75, 0, "B"),
    "U7": (35.8, 21.6, 0, "B"),
    "C25": (38.4, 17.6, 0, "B"),
    "R18": (35.0, 17.6, 0, "B"),
    "R19": (32.8, 17.85, 0, "B"),
    # ---- back, battery area (every part <= 1.0 mm): MCU support
    "Y1": (30.3, 15.95, 90, "B"),
    "C22": (28.2, 15.2, 0, "B"),
    "C23": (28.2, 16.7, 0, "B"),
    "C21": (30.4, 20.6, 90, "B"),
    "C24": (30.4, 23.3, 90, "B"),
    "U6": (27.6, 11.4, 0, "B"),
    "R16": (27.6, 9.3, 0, "B"),
    "R17": (27.6, 13.4, 0, "B"),
    "R15": (25.4, 9.3, 0, "B"),
    # ---- back, battery area: IMU near the centre
    "U2": (22.5, 15.0, 90, "B"),
    "C26": (22.5, 12.5, 0, "B"),
    "C27": (22.5, 17.5, 0, "B"),
    # ---- back, battery area: OLED support under J1
    "C31": (8.0, 19.9, 0, "B"),
    "C32": (8.0, 21.0, 0, "B"),
    "U8": (10.4, 20.0, 0, "B"),
    "C29": (10.4, 21.9, 0, "B"),
    "C28": (12.4, 20.0, 90, "B"),
    "C30": (13.6, 20.0, 90, "B"),
    "R24": (14.8, 20.0, 90, "B"),
    "R21": (16.2, 20.0, 90, "B"),
    "R22": (17.4, 20.0, 90, "B"),
    "R20": (18.8, 20.0, 90, "B"),
    "C34": (20.3, 20.4, 90, "B"),
    "C33": (22.0, 20.4, 90, "B"),
    # ---- back, battery area: motor and piezo drivers next to their pads
    "D4": (5.9, 10.0, 0, "B"),
    "R26": (5.6, 12.2, 0, "B"),
    "R27": (7.6, 12.2, 0, "B"),
    "Q1": (9.8, 14.6, 0, "B"),
    "D2": (9.8, 16.1, 0, "B"),
    "C35": (9.8, 17.5, 0, "B"),
    "R25": (11.8, 14.9, 90, "B"),
    # ---- back, bottom edge: test points (reachable with the battery lifted)
    "TP1": (9.0, 27.6, 0, "B"),
    "TP2": (12.0, 27.6, 0, "B"),
    "TP3": (15.0, 27.6, 0, "B"),
    "TP4": (18.0, 27.6, 0, "B"),
    "TP5": (21.0, 27.6, 0, "B"),
}
