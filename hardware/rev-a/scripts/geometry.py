# SPDX-FileCopyrightText: 2026 Stefan Kremer
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Shared mechanical numbers of the Rev A board (Task 6).

Board-local millimetres: origin at the board's top-left corner, x to the
right, y down, seen from the FRONT (display side) exactly as the user sees the
device: display at the top, button row at the bottom (decided 2026-12-30). The
board file places this origin at ORIGIN on the KiCad page. Used by
build_board.py (to draw), checks/fit_model.py and the checks (to check), and
recorded for the enclosure in parts.md, "Mechanical interface".

The OLED panel is mounted rotated by 180 deg against its datasheet drawing: its
flex leaves the panel's TOP long edge and folds under the panel into J1. The
firmware flips the image (SSD1306 segment remap and COM scan direction).
"""

ORIGIN = (100.0, 100.0)          # KiCad page position of board-local (0, 0)

# ------------------------------------------------------------------ board
BOARD_W, BOARD_H, CORNER_R = 44.0, 30.0, 6.0
THICKNESS = 0.8
COPPER_LAYERS = 4

# JLCPCB capabilities (jlcpcb.com/capabilities/pcb-capabilities, read 2026-12-30),
# multilayer column, with margin; see README "Design rules".
RULES = dict(
    min_clearance=0.10,          # JLC multilayer min 0.09 (1 oz outer); netclasses use 0.15
    min_track=0.10,              # JLC multilayer min 0.09; netclasses use 0.15+
    min_via_diameter=0.40,       # JLC multilayer min 0.25; dia = hole + 0.15 "preferred"
    min_drill=0.20,              # JLC multilayer min 0.15, "preferred min via hole 0.2"
    min_via_annular=0.075,       # (0.40 - 0.20) / 2 is 0.10; JLC: dia >= hole + 0.1
    hole_to_hole=0.25,           # JLC via hole-to-hole 0.2
    hole_clearance=0.20,         # hole to copper of other nets (no JLC figure; IPC-ish margin)
    copper_edge=0.30,            # JLC routed edge >= 0.2
    silk_clearance=0.15,         # JLC pad to silkscreen 0.15
    min_silk_text_height=1.0,    # JLC min character height 1.0
    min_silk_text_thickness=0.15,  # JLC min line width 0.15
    mask_min_web=0.10,           # JLC solder mask bridge 0.10 (green)
)

# 4-layer 0.8 mm stack (JLC04081H-3313 family: 1 oz outer, 0.5 oz inner). JLCPCB
# publishes the per-layer numbers only as images on its stackup page; the core
# (0.45-0.47) and prepreg (~0.1) thicknesses below are estimates that sum to the
# finished 0.8 mm (JLC tolerance +-0.1). Confirm the stackup name in the order form.
# (name, type, thickness mm, material, epsilon_r)
STACKUP = [
    ("F.Mask", "mask", 0.015, "LPI", 3.8),
    ("F.Cu", "copper", 0.035, None, None),          # signals and parts
    ("dielectric 1", "prepreg", 0.100, "3313", 4.1),
    ("In1.Cu", "copper", 0.0152, None, None),       # solid GND plane
    ("dielectric 2", "core", 0.4696, "FR4 NP-155F", 4.6),
    ("In2.Cu", "copper", 0.0152, None, None),       # power (VBAT, V3V0) + remaining signals
    ("dielectric 3", "prepreg", 0.100, "3313", 4.1),
    ("B.Cu", "copper", 0.035, None, None),          # signals and parts
    ("B.Mask", "mask", 0.015, "LPI", 3.8),
]
LAYER_ROLES = {"F.Cu": "signal", "In1.Cu": "power", "In2.Cu": "mixed", "B.Cu": "signal"}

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
# across the antenna end on EACH layer, as wide as possible, module at the board
# edge; GND vias "as many as possible, especially around the four corners".
# U1's antenna end points to -X (left short edge); the module end is 0.35 mm
# inside the edge. Band = the 0.35 mm to the edge + 3.8 mm from the module end,
# full board height (extends past the outline on purpose), all four copper layers.
U1_END_X = 0.35
ANT_SIDE = -1                    # antenna end toward -X
ANT_KEEPOUT = (-1.0, -1.0, U1_END_X + 3.8, BOARD_H + 1.0)
# GND stitching vias at the four corners of U1's ground part (Raytac p.12), placed by
# scripts/route_board.py (x, y, via radius). Task 7 (ruling 2): next to the corner GND
# pads, never in them; 0.45 mm vias at the band edge, clear of SWDCLK pad 53 by 0.15 mm.
U1_Y = 10.75                    # module centre y
U1_BODY = (U1_END_X, U1_Y - 5.25, U1_END_X + 15.5, U1_Y + 5.25)   # 15.5 x 10.5 module outline
VIA_SPOTS = [
    (4.90, 5.45, 0.225),        # band edge, top: above pads 55 (GND) / 53
    (4.90, 15.50, 0.225),       # band edge, bottom: between GND pads 1 and 2
    (16.00, 7.20, 0.225),       # far end, top: right of GND pads 32/33, below the flash U7
    (15.95, 15.55, 0.225),      # far end, bottom: right of GND pad 15
]

# ------------------------------------------------------------------ display
# EastRising ER-OLED0.96-1.3W, datasheet rev 3.0 p.8: panel 26.70 x 19.26,
# active area 21.744 x 10.864, 2.1 mm from the edge opposite the tail and
# centred on the long side; flex 15.5 wide, centred on the long (tail) edge.
# The back face is the encapsulation cap, 15.5 +-0.2 ("Cap Size") from the edge
# opposite the tail; the remaining 3.76 mm along the tail edge is the substrate
# ledge carrying the flex bond. The ledge is higher than the cap back by the cap
# thickness, so the panel is carried on the CAP back only.
PANEL_W, PANEL_H = 26.70, 19.26
PANEL_X0, PANEL_Y0 = 16.5, 3.24  # right edge 0.8 from the board edge; left edge 0.11 from U1's courtyard
PANEL = (PANEL_X0, PANEL_Y0, PANEL_X0 + PANEL_W, PANEL_Y0 + PANEL_H)
TAIL_EDGE_Y = PANEL[1]           # the flex leaves the panel's top long edge
CAP_H, CAP_TOL = 15.5, 0.2
LEDGE = (PANEL[0], PANEL[1], PANEL[2], PANEL[3] - CAP_H)          # 3.76 deep along the tail edge
CAP = (PANEL[0], PANEL[3] - CAP_H, PANEL[2], PANEL[3])
AA_W, AA_H, AA_FROM_EDGE = 21.744, 10.864, 2.1
ACTIVE_AREA = (PANEL_X0 + (PANEL_W - AA_W) / 2, PANEL[3] - AA_FROM_EDGE - AA_H,
               PANEL_X0 + (PANEL_W + AA_W) / 2, PANEL[3] - AA_FROM_EDGE)
FLEX_W = 15.5
FLEX_X = (PANEL_X0 + (PANEL_W - FLEX_W) / 2, PANEL_X0 + (PANEL_W + FLEX_W) / 2)
FOLD_OUTER_MAX = 2.5             # drawn envelope beyond the tail edge; fit_model checks the real value
# J1 mouth (FPC opening) distance inside the tail edge; checks/fit_model.py derives it
J1_MOUTH_INSET = 6.40
J1_MOUTH_DY = 1.83               # project footprint: fab body front edge 1.83 from the J1 origin
# Rigid spacers that carry the panel on its cap back, 0.1-0.2 mm taller than J1
# (Hirose FH34SRJ p.9: do not press on the actuator or housing). Dwgs.User.
SPACER_H = (1.10, 1.20)          # J1 is 1.0 high
PANEL_SUPPORTS = [
    (17.2, 7.8, 20.6, 14.2),     # left of J1, under the cap
    (39.1, 7.8, 42.5, 14.2),     # right of J1, under the cap
    (17.2, 19.0, 42.5, 21.8),    # along the edge opposite the tail
]

# ------------------------------------------------------------------ holes
# M2: 2.2 mm hole (ISO 273 fine series), ISO 7380 button head dk 3.5 mm.
# KiCad MountingHole_2.2mm_M2_ISO7380: NPTH, no copper, courtyard r 2.0.
HOLE_FOOTPRINT = "MountingHole_2.2mm_M2_ISO7380"
HOLES = {"H1": (40.6, 26.6), "H2": (10.75, 20.0), "H3": (9.8, 2.5)}
HOLE_HEAD_KEEPOUT_R = 2.0        # no copper under the screw head (1.75) + 0.25
BOSS_R = 2.5                     # enclosure boss under the board (back): no parts

# ------------------------------------------------------------------ panel tabs (Task 7 review, I4)
# Break-off tab windows (board-local), as (edge, lo, hi): "top" = x range on the top edge (y = 0),
# "left" = y range on the left short edge (x = 0). Controller rulings:
# - top, x 16.9-21.9: outside the flex fold (FLEX_X), the 6 mm corner radii and H3. The straight
#   top edge between H3's keep-out (x 11.8) and the fold (x 22.1) holds only this one window.
# - left, y 18.0-23.0 (review round 2): inside the antenna band (no copper at x <= 4.15), below
#   U1's courtyard overhang (ends y 16.55) and above J2 and the corner arc (y 23.75 / 24.0).
# No tab anywhere else: none on the right edge (U8 DSBGA) or the bottom edge (wire pads), and none
# on the left edge at y 5-16.5 where U1 overhangs. Each board is joined to the panel frame only by
# tabs at these two windows (routed gap elsewhere; the frame may surround the board);
# out/panel-tabs.svg (scripts/export_fab.py) shows them.
TAB_WINDOWS = [("top", 16.9, 21.9), ("left", 18.0, 23.0)]
TAB_W = 5.0
TAB_MARGIN = 1.0                 # keep-outs extend this far either side of a window
TAB_COURTYARD = 2.0              # no courtyard closer to the edge inside window + margin
TAB_VIA = 1.0                    # no via copper closer to the edge
TAB_TRACK = 0.5                  # no track copper closer to the edge (any layer)
TAB_FILL = 1.0                   # no pour fill closer to the edge (any copper layer; review N1)


def tab_rect(edge, lo, hi, depth, margin=TAB_MARGIN, outside=1.0):
    """Board-local (x0, y0, x1, y1) of the strip `depth` deep along a tab window plus `margin`
    either side, reaching `outside` mm past the edge."""
    if edge == "top":
        return (lo - margin, -outside, hi + margin, depth)
    if edge == "left":
        return (-outside, lo - margin, depth, hi + margin)
    raise ValueError(edge)

# ------------------------------------------------------------------ Qi switching block (Task 7 review, I1)
# U3's AC / BOOT / COMM / CLAMP copper plus 1 mm (TI SLUSB62D 11.1): on In2 only a GND
# pour (stitched to In1) and no tracks; on In2 and B no copper of other nets except U3's
# passives' own pads and escapes. Polygon, board-local.
QI_BLOCK = [(25.25, 18.22), (34.3, 18.22), (34.3, 20.72), (38.75, 20.72), (38.75, 30.0),
            (22.84, 30.0), (22.84, 20.72), (25.25, 20.72)]
# Nets of U3 and its passives (allowed in the block); the switching subset sets its size
QI_NETS = ("QI_AC1", "QI_AC2", "QI_COIL", "QI_BOOT1", "QI_BOOT2", "QI_CLAMP1", "QI_CLAMP2",
           "QI_COMM1", "QI_COMM2", "QI_RECT", "VQI_5V", "QI_PG", "QI_TS", "QI_FOD", "QI_ILIM", "GND")
QI_SWITCHING = ("QI_AC1", "QI_AC2", "QI_COIL", "QI_BOOT1", "QI_BOOT2", "QI_CLAMP1", "QI_CLAMP2",
                "QI_COMM1", "QI_COMM2")
# Crystal (review I2): no foreign copper within this distance of the XL copper and pads
XTAL_CLEAR = 0.5

# ------------------------------------------------------------------ battery
# 27 x 22 mm, back side, under the display
BATTERY_AREA = (13.3, 1.0, 40.3, 23.0)

# ------------------------------------------------------------------ silkscreen
# front, under the panel between J1 and the far spacer (x, y = text centre); upright
# in the user's view
BOARD_MARKING = [
    ("SWIM PACER", 29.85, 15.2, 1.2),
    ("Rev A  2026-12-30", 29.85, 16.9, 1.0),
    ("CERN-OHL-S-2.0", 29.85, 18.4, 1.0),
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

# Tag-Connect TC2030-IDC-NL footprint drawing, note 2: "No other track or signal
# within 0.020 in of any contact pad" (0.508 mm).
(rule "J3 Tag-Connect pad clearance"
  (condition "A.memberOfFootprint('J3') && A.Type == 'Pad' && !B.memberOfFootprint('J3')")
  (constraint clearance (min 0.508mm)))

# Task 7 (ruling 13): the wire pads are hand-soldered, so they join copper pours through
# thermal reliefs (the pours connect every other pad solidly).
(rule "Wire pads thermal relief"
  (condition "A.Type == 'Pad' && (A.memberOfFootprint('J4') || A.memberOfFootprint('J5') || A.memberOfFootprint('J6') || A.memberOfFootprint('J7'))")
  (constraint zone_connection thermal_reliefs)
  (constraint thermal_relief_gap (min 0.3mm))
  (constraint thermal_spoke_width (min 0.5mm))
  (constraint min_resolved_spokes 1))
"""

# U4, U8 DSBGA at 0.4 mm pitch: 0.23 mm NSMD lands with 0.025 mm mask expansion
# per side -> 0.28 mm openings, 0.12 mm mask web (JLCPCB minimum 0.10). Set on
# the pads in lib/swim-pacer.pretty and on the board (build_board.py).
DSBGA_REFS = ("U4", "U8")
DSBGA_MASK_MARGIN = 0.025

OWNED_ZONE_NAMES = {"ANT_KEEPOUT", "BATTERY_AREA", "J3_KEEPOUT", "J1_FLEX"} | {
    f"{h}_{k}" for h in HOLES for k in ("HEAD", "BOSS")}

# ------------------------------------------------------------------ placement
# ref: (x, y, rotation, side)
PLACEMENT = {
    # ---- front: module at the left edge (antenna -X), panel, buttons below, LED
    "U1": (U1_END_X + 7.75, U1_Y, 90, "F"),
    "J1": (PANEL_X0 + PANEL_W / 2, TAIL_EDGE_Y + J1_MOUTH_INSET + J1_MOUTH_DY, 180, "F"),
    "SW1": (9.80, 26.50, 180, "F"),
    "SW2": (21.80, 26.50, 180, "F"),
    "SW3": (33.80, 26.50, 180, "F"),
    "D1": (15.30, 19.40, 270, "F"),
    "R23": (13.80, 19.40, 270, "F"),
    # ---- back, right edge: wire pads (wires leave to +X)
    "J6": (42.15, 20.80, 270, "B"),
    "J5": (42.15, 14.40, 270, "B"),
    # ---- back, between U1 and the button row: SWD pads (holes clear of every front part)
    "J3": (6.20, 19.79, 90, "B"),
    # ---- back, bottom edge: coil wire pads (wires leave to +Y), Qi receiver
    "J4": (35.00, 28.05, 180, "B"),
    "C1": (35.00, 25.40, 180, "B"),
    "C2": (35.00, 23.80, 180, "B"),
    "C3": (35.00, 22.20, 180, "B"),
    "C4": (32.40, 24.20, 90, "B"),
    "C5": (30.80, 24.20, 90, "B"),
    "U3": (27.00, 25.20, 90, "B"),
    "C6": (29.60, 28.40, 180, "B"),
    "C7": (27.10, 28.50, 0, "B"),
    # COMM1 cap upright: its COMM1 pad >= 2 mm from J7's NTC pad (Task 7 review I1)
    "C8": (24.60, 28.40, 90, "B"),
    # U3 OUT bypass (TI SLUSB62D 11.1, review I3): on the FRONT between SW2 and SW3, right
    # above OUT's via; the back under pin 4 is taken by the BOOT1/CLAMP1 escapes and AC1
    "C15": (27.23, 26.00, 90, "F"),
    "C16": (28.57, 26.50, 90, "F"),
    # QI_PG pull-up outside the Qi block (review I1)
    "R7": (22.00, 25.20, 270, "B"),
    "C13": (23.40, 22.30, 270, "B"),
    "C12": (30.40, 20.95, 270, "B"),
    "C14": (29.15, 22.05, 90, "B"),
    "C9": (27.90, 21.40, 270, "B"),
    "C10": (27.60, 19.70, 180, "B"),
    "C11": (26.55, 22.00, 270, "B"),
    "R1": (24.30, 19.10, 90, "B"),
    "R2": (23.60, 16.50, 90, "B"),
    "R3": (24.70, 16.50, 90, "B"),
    "R4": (25.80, 16.50, 270, "B"),
    "R5": (26.90, 16.50, 270, "B"),
    "R6": (25.35, 19.10, 90, "B"),
    # ---- back, bottom-left: battery connector (opening faces +X, towards the battery area;
    #      seen from the back the plug enters from the left), NTC pads, LDO, charger
    "J2": (7.60, 26.70, 270, "B"),
    "J7": (19.30, 28.05, 180, "B"),
    "U5": (13.00, 23.95, 0, "B"),
    "C19": (14.50, 23.95, 270, "B"),
    "C20": (11.50, 23.95, 90, "B"),
    "U4": (12.30, 26.50, 180, "B"),
    "C17": (14.10, 26.20, 270, "B"),
    "C18": (14.10, 28.30, 270, "B"),
    "R8": (12.20, 28.40, 0, "B"),
    "R9": (15.60, 26.20, 270, "B"),
    "R10": (15.60, 28.30, 270, "B"),
    # ---- back, under U1 (outside the battery): IMU, battery sense
    "U2": (9.80, 10.40, 90, "B"),
    "C26": (8.65, 13.35, 270, "B"),   # V3V0 pad up toward pad 5, IMU_INT1 escapes beside it
    "C27": (12.13, 8.95, 270, "B"),
    "Q2": (7.20, 10.30, 180, "B"),
    "Q3": (7.20, 8.70, 0, "B"),
    "R11": (7.15, 11.95, 0, "B"),
    "R12": (5.15, 9.25, 180, "B"),
    "R13": (5.15, 8.20, 180, "B"),
    "R14": (5.15, 11.35, 180, "B"),
    # ---- back, battery area (every part <= 1.0 mm): flash, MCU support
    "U7": (15.75, 4.85, 180, "B"),
    "C25": (13.60, 0.95, 0, "B"),
    "R18": (20.30, 2.95, 180, "B"),
    "R19": (7.60, 6.35, 0, "B"),
    # crystal right of the module (Task 7 review I2): XL stubs leave pads 17/18 eastwards, so the
    # I2C pads next to them can escape westwards >= 0.5 mm clear of every XL copper
    "Y1": (16.95, 13.60, 90, "B"),
    "C22": (18.50, 14.90, 270, "B"),
    "C23": (18.50, 12.95, 90, "B"),
    "C21": (18.40, 9.00, 0, "B"),     # right of the U2 +X label, V3V0 pad toward U1 pads 28/30
    "C24": (15.20, 10.95, 180, "B"),
    "U6": (16.40, 18.60, 180, "B"),
    "R16": (16.40, 20.70, 180, "B"),
    "R17": (16.40, 16.60, 180, "B"),
    "R15": (18.60, 20.70, 180, "B"),
    # ---- back, battery area under J1: OLED support; U8 (DSBGA) outside, at the right edge
    "C31": (36.00, 10.10, 180, "B"),
    "C32": (36.00, 9.00, 0, "B"),
    "U8": (41.80, 8.40, 180, "B"),
    "C29": (41.80, 10.30, 180, "B"),
    "C28": (31.60, 10.00, 270, "B"),
    "C30": (30.40, 10.00, 270, "B"),
    "R24": (29.20, 10.00, 90, "B"),
    "R21": (26.60, 10.00, 270, "B"),
    "R22": (27.80, 10.00, 270, "B"),
    "R20": (25.20, 10.00, 90, "B"),
    "C34": (23.70, 9.60, 90, "B"),
    "C33": (22.00, 9.60, 90, "B"),
    # ---- back, battery area: motor and piezo drivers next to their pads
    "D4": (38.10, 20.00, 180, "B"),
    "R26": (38.40, 17.80, 180, "B"),
    "R27": (36.40, 17.80, 180, "B"),
    "Q1": (39.00, 16.50, 0, "B"),
    "D2": (38.45, 14.40, 270, "B"),
    "C35": (39.75, 14.40, 270, "B"),
    "R25": (37.30, 15.60, 270, "B"),
    # ---- back, top edge: test points (reachable with the battery lifted)
    "TP1": (36.50, 2.40, 180, "B"),
    "TP2": (19.50, 24.50, 180, "B"),     # next to the VQI_5V route (review M2)
    "TP3": (30.50, 2.40, 180, "B"),
    "TP4": (27.50, 2.40, 180, "B"),
    "TP5": (24.50, 2.40, 180, "B"),
}
