# Swim Pacer Rev A board

First real Swim Pacer board: a small, sealed, head-worn device that replaces the
M5Stack StickS3 logger as the test platform. nRF52840 module (Raytac
MDBT50Q-1MV2), BMI270 IMU, Qi wireless charging (BQ51013B + BQ25101 at
about 100 mA), 0.96" 128 × 64 OLED on a ZIF connector, three top-actuated
buttons, vibration motor, piezo and status LED. Board outline 30 × 44 mm,
0.8 mm, 4 layers, ordered fully assembled from JLCPCB (Standard PCBA, batch of 5).

- Design spec: [`docs/superpowers/specs/2026-12-29-rev-a-pcb-design.md`](../../docs/superpowers/specs/2026-12-29-rev-a-pcb-design.md)
- Implementation plan: [`docs/superpowers/plans/2026-12-29-rev-a-pcb.md`](../../docs/superpowers/plans/2026-12-29-rev-a-pcb.md)
- Verified part facts (pins, packages, heights, LCSC numbers): [`parts.md`](parts.md)

Licence: CERN-OHL-S v2 (see `docs/licensing-eu.md`).

## Order as JLCPCB Standard PCBA

The charger U4 is a 0.4 mm-pitch DSBGA and the module U1 is listed as
"Standard Only". Economic PCBA does not accept them. U1 was not in JLCPCB
stock on 2026-12-29; it may need a parts pre-order or consignment (see
`parts.md`).

## Board setup and design rules (Task 6)

44 × 30 mm, corner radius 6 mm, 0.8 mm FR-4, 4 copper layers. Values from the
JLCPCB capabilities page https://jlcpcb.com/capabilities/pcb-capabilities
(read 2026-12-30; multilayer column, 1 oz outer, 0.5 oz inner; FR-4 thicknesses
"0.4/0.6/0.8/1.0/1.2/1.6/2.0 mm"; finishes "HASL (leaded / lead-free), ENIG, OSP")
with margin:

| Rule (board setup) | Value | JLCPCB figure |
|---|---|---|
| Minimum clearance / track | 0.10 / 0.10 mm | multilayer 0.09 / 0.09 mm |
| Minimum via | 0.40 mm on 0.20 mm drill | multilayer 0.25 / 0.15 mm; "via diameter 0.1 mm (0.15 mm preferred) larger than the hole", "preferred min via hole 0.2 mm" |
| Hole to hole | 0.25 mm | via 0.2 mm |
| Copper to board edge | 0.30 mm | 0.2 mm (routed edge) |
| Silkscreen clearance / text | 0.15 mm, text ≥ 1.0 mm high, 0.15 mm line | pad to silk 0.15 mm, text 1.0 mm, line 0.15 mm |
| Solder mask web | 0.10 mm | 0.10 mm (green) |

Netclasses (track widths from IPC-2221 external layer, 35 µm, +10 K: 0.15 mm ≈ 0.6 A,
0.30 mm ≈ 1.0 A, 0.40 mm ≈ 1.2 A; currents from `parts.md`):

| Class | Nets | Track / clearance / via | Current |
|---|---|---|---|
| Default | all others | 0.15 / 0.15 / 0.45 on 0.30 | signals |
| Power | VBAT, VQI_5V, QI_RECT, V3V0, GND, MOTOR_N | 0.30 / 0.15 / 0.60 on 0.30 | VBAT ≤ 0.35 A, VQI_5V ≤ 0.37 A (ILIM), motor 0.21 A |
| QiAC | QI_AC1, QI_AC2, QI_COIL | 0.40 / 0.20 / 0.60 on 0.30 | ≈ 0.5–0.7 A rms, ≤ 15 V |

Custom rules (`swim-pacer-rev-a.kicad_dru`, written by `scripts/build_board.py`):
U5's X2SON pads sit 0.12 mm from its thermal pad (allowed down to 0.11 mm, JLCPCB
0.10 mm); nothing may come within 0.508 mm (0.020 in, Tag-Connect TC2030-IDC-NL
drawing note 2) of a J3 contact pad. U4/U8 DSBGA (0.4 mm pitch, 0.23 mm NSMD
lands) carry a 0.025 mm mask expansion per side (set in `lib/swim-pacer.pretty`
and on the board): 0.28 mm openings, 0.12 mm mask web, above JLCPCB's 0.10 mm, so
no mask bridge exception is needed. JLCPCB: "0.2–0.25 mm BGA pad diameter
requires ENIG": **order ENIG**.

### Stack-up: 4 layers, 0.8 mm (deviation from the plan's 2 layers)

| Layer | Use |
|---|---|
| F.Cu | signals, parts (U1, J1, buttons, LED) |
| In1.Cu | solid GND plane (layer type "power"); solid under U1's pad ring up to the antenna keep-out band |
| In2.Cu | power (VBAT, V3V0) and the remaining signals (layer type "mixed") |
| B.Cu | signals, parts |

Why: the 44 × 30 mm board carries 90 parts on both sides, a 0.4 mm-pitch DSBGA
charger, QSPI flash, a 32 MHz crystal and the module antenna; a two-layer board
leaves no continuous ground under the module and the RF/QSPI return paths. Decided
by the controller on 2026-12-30 after the placement review. JLCPCB offers 0.8 mm
FR-4 for multilayer boards with ENIG (capabilities page above). Stack-up family
JLC04081H-3313 (4 layers, 0.8 mm, 1 oz outer, 0.5 oz inner; name and 0.45 mm core
per third-party listings of JLCPCB's impedance table, e.g.
https://pcbneo.com/en/tools/jlcpcb-impedance, read 2026-12-30); JLCPCB itself
publishes the per-layer thicknesses only as images
(https://jlcpcb.com/help/article/multi-layer-pcb-standard-laminated-structures),
so `scripts/geometry.py` `STACKUP` holds estimates (prepreg 0.10, core 0.47,
summing to 0.8 mm) and the stack-up is chosen by name in the order form. Cost: a
4-layer board costs more than a 2-layer one per panel; the exact surcharge is
only shown by JLCPCB's instant quote (not published as a price list) and must be
read off the quote when ordering.

KiCad's Python bindings cannot write the board's physical stack-up table (the
stack-up descriptor is not wrapped in KiCad 10), so `build_board.py` sets 4 copper
layers, their types and the 0.8 mm thickness; the per-layer thickness table in
Board Setup → Physical Stackup still shows KiCad's defaults. It only matters for
impedance calculations (none needed on this board); fill it in from `STACKUP` by
hand in Board Setup before ordering if wanted.

KiCad 10's Python bindings cannot save the project file, so `build_board.py`
writes rules and netclasses into `swim-pacer-rev-a.kicad_pro` with the JSON keys
KiCad uses.

## Routing (Task 7)

All copper (tracks, vias, pours, the `RT_` rule areas) comes from
`scripts/route_board.py`, which reads the tables in `scripts/route_data.py` (grouped
by net group: power, qi, oled, power2, mcu, misc, v3, fix, gnd). The script refuses to run
while a board or schematic lock file exists. It removes the copper it owns and
writes it again, so running it twice gives the same board. `checks/test_routing.py`
runs it on a stripped temp copy and compares the geometry with the committed board.
`scripts/build_board.py` still refuses once tracks exist. To change placement, strip
the copper, run `build_board.py`, then run `route_board.py` again (both need the
board closed in KiCad):

```sh
$KIPY scripts/route_board.py swim-pacer-rev-a.kicad_pcb
```

How the tables were made: the fine fan-outs (module pad escapes, the U4 DSBGA,
the Qi AC loop, the crystal, the J3 stubs, the battery-sense cluster, J1) are
drawn by hand as coordinates. The rest was found by a small self-written grid maze
router (0.05 mm grid, A*, clearances from the netclasses plus a margin). It ran
only as a scratch helper while the board was being designed. Its output is frozen
as plain coordinates in `route_data.py`. No external autorouter was used, and the
helper is not needed to rebuild the board.

| Layer | Use |
|---|---|
| F.Cu | module and button fan-out, VBAT and VQI_5V trunks over the In1 plane, U3's output capacitors C15/C16, GND pour |
| In1.Cu | solid GND plane, broken only by via antipads; no copper in the antenna band x ≤ 4.15 |
| In2.Cu | V3V0 pour, V3V0 tracks, the long VBAT branch to the sense divider, overflow signals; GND pour and no tracks under the Qi switching block (`RT_QI_IN2`) and the crystal (`RT_XTAL_IN2`); the reference plane of the B-side signals |
| B.Cu | parts and short signals, GND pour (none under U2: rule area `RT_U2_NOPOUR`) |

- Vias are through vias only: 0.45/0.30 (signals, fan-out, stitching) and
  0.60/0.30 (VBAT, VQI_5V, Qi). No via sits in an SMD pad, in the J1 flex
  area or in the antenna band. All vias are tented (covered by solder mask on
  both sides).
- U3's thermal pad gets its GND via at the left pad edge, outside the pad (no
  via-in-pad, so no plugging is needed).
- U2 (IMU): no via and no B pour under its courtyard; on B and on In2 only its own
  tracks run there (F above it is the module). Pads 5, 8 and 12 (V3V0) are joined on
  B, and its GND pads escape to corner vias.
- Qi switching block (`geometry.QI_BLOCK`: the AC/BOOT/CLAMP/COMM copper of U3 plus
  1 mm): on In2 a GND pour stitched to In1 and no tracks; on In2 and B only Qi nets.
  QI_PG leaves it at U3's pin straight to R7 (≤ 5 mm, no via). NTC and BTN_RIGHT keep
  ≥ 2 mm from the AC/BOOT/CLAMP/COMM copper on their side of In1.
- Crystal: Y1 and C22/C23 sit right of the module; XL1/XL2 each run F stub → via →
  B through Y1's pad to its load capacitor. Nothing but XL1/XL2/GND copper within
  0.5 mm of that copper on any layer, and GND on In1 and In2 under it.
- U3 output: C16 and C15 sit on the **front** right over OUT's via (pin → C16 and
  C15 ≤ 2 mm, 0.4 mm wide after a 0.24 mm neck at the pin). On the back, pins 3/5
  (BOOT1/CLAMP1) and the AC1 bus to C6–C8 leave no room next to pin 4. Their GND pads
  return on F to U3's thermal-pad via.
- In1 holes: the knock-outs of non-GND vias never merge into a hole longer than
  2.5 mm outside the antenna band (fan-out vias in pairs, staggered).
- Panel tabs: two 5 mm break-off tab windows, `geometry.TAB_WINDOWS`, drawn on
  Cmts.User: top edge x 16.9–21.9, left short edge y 18.0–23.0. Over each window plus
  1 mm either side (top x 15.9–22.9, left y 17.0–24.0): no courtyard within 2 mm, no via
  within 1 mm, no track within 0.5 mm and no pour fill within 1 mm of the edge, on all
  four copper layers (rule areas `RT_TAB1_*`, `RT_TAB2_*`). See "Before ordering".
- The wire pads J4–J7 join the pours through thermal reliefs (custom rule
  "Wire pads thermal relief"; at the board edge one resolved spoke is enough).

Numbers (from the committed board): 212 vias (0.45/0.30: 80 signal, 85 GND,
30 V3V0, 4 power; 0.60/0.30: 13 power). Track length F 271 mm, In2 387 mm,
B 481 mm. QSPI per line 7.8–12.7 mm including the pull-up stubs (spread 4.9 mm,
≤ 2 vias); the B-side QSPI sections reference In2 (V3V0 pour, decoupled to the
In1 GND plane), the F sections In1. XL1 and XL2 each leave U1 on F and drop
through one via to Y1 on B; their lengths match within the test limit.

Voltage drop (copper 35 µm outer, 17.5 µm inner, ρ = 1.72e-8 Ωm, vias ignored):

| Path | Length | Width / layer | Current | Drop |
|---|---|---|---|---|
| VBAT J2 → U4 / U5 | 8.8 / 10.4 mm | 0.5 F, 0.4 B | 0.35 A | ≈ 4 mV |
| VBAT J2 → J5 (motor) | 49 mm | 0.4 F / In2 | 0.21 A | ≤ 15 mV |
| VBAT J2 → U8 (OLED) | 55 mm | 0.4 F / In2 | ≈ 0.03 A | < 3 mV |
| VQI_5V U3 → U4 | 35 mm | 0.4 F | ≈ 0.1 A (90 mA charge current; 0.37 A is U3's ILIM ceiling) | ≈ 4 mV (16 mV at ILIM) |
| QI_AC1 / QI_AC2 | 20 / 21 mm | 0.4–0.5 B / F | 0.7 A rms | ≈ 15 mV rms, ≈ 11 mW |
| MOTOR_N J5 → Q1 | 1.3 mm | 0.4 B | 0.21 A | < 1 mV |
| V3V0 U5 → U1 | 42 mm | 0.25 In2 / B / F (+ In2 pour) | ≤ 0.02 A | < 4 mV |

All widths stay far below the IPC-2221 limits of the netclass table above (10 K rise).

Deviations from the routing rulings:

- C29 (OLED_VBAT decoupling at U8) shares U8's B1 GND via instead of having
  its own: the 0.4 mm DSBGA leaves no room for a second via; the shared via
  is 1.3 mm from C29's GND pad.
- (Review round: SWDIO is now 21 mm, so the earlier long-SWDIO deviation is gone.)

## Assembly: both sides, panel with rails

Parts are on both sides (front: U1, J1, SW1–SW3, D1, R23, C15, C16; back: everything else).
JLCPCB Standard PCBA does "single & double sided placement"
(https://jlcpcb.com/capabilities/pcb-assembly-capabilities, read 2026-12-30), but
needs a board of at least 70 × 70 mm with edge rails and fiducials. The 44 × 30 mm
board therefore has no fiducials of its own: order it panelised by JLCPCB with
5 mm process edges, 2 mm tooling holes and 1 mm fiducials on the rails (JLCPCB,
"Specifications for adding process edges and positioning holes", updated
2026-09-09). Cost (JLCPCB "PCB Assembly Price", updated 2026-10-22): Standard
PCBA setup $25.56 per side, i.e. $51.12 for two sides, stencil $8.21 per side
($16.42), $1.53 feeder loading per Basic/Extended part type.

## Before ordering

- Hold a real ER-OLED0.96-1.3W panel against the J1 sketch and confirm pin 1 side and contact face before ordering boards. (J1 sketch and derivation: `parts.md`, section J1, "Orientation"; the schematic maps J1 pad k = flex pin 31 − k for the flex folded under the panel. Frame: front view as the user sees it, display at the top, buttons at the bottom; the panel is mounted rotated by 180°, its flex leaves the panel's TOP edge, flex pin 1 on the right, J1 opening facing up, pad 1 on the left.)
- The rotated panel shows its image upside down until the firmware flips it: SSD1306 segment remap (command 0xA1 instead of 0xA0) and COM scan direction (0xC8 instead of 0xC0). Firmware duty, see below.
- Panel breakouts: the board edge next to U1 (left short edge) carries U1's courtyard overhang (0.19 mm past the edge, the module itself is 0.35 mm inside) and the wire pads J5/J6 (right edge) and J4/J7 (bottom edge) sit with their pad copper 0.35 mm (J5/J6) and 0.45 mm (J4/J7) from the edge (JLCPCB copper to routed edge ≥ 0.2 mm; the wires leave over the edge). **No mouse bites or V-cut on the right short edge, on the bottom edge, or on the left edge at y 5–16.5 where U1 overhangs.** Break-off tabs (5 mm, mouse bites) **exactly at the two windows** drawn on Cmts.User (`geometry.TAB_WINDOWS`):
  - **top edge, x 16.9–21.9.** Only one 5 mm window fits on the top edge: the flex-fold area x 22.1–37.6 stays free, the corners have 6 mm radii, and H3 (x 7.8–11.8 with its keep-out) leaves x 11.8–22.1, i.e. 10.3 mm for a 5 mm window plus 1 mm either side.
  - **left short edge, y 18.0–23.0**, inside the antenna band (no copper at x ≤ 4.15), below U1's courtyard (ends y 16.55) and above J2 (from y 23.75) and the corner arc (from y 24.0). The FR-4 nub left after breaking does not detune the antenna noticeably; sand it flush.
  - The panel therefore needs a **rail or frame on the top and on the left side** of each board. The right edge is out because U8 (0.4 mm DSBGA) sits 1.4 mm from it and cannot move inward far enough, and a single-tab panel would let the board sag during printing and placement. The panel drawing (Task 8) places the tabs at exactly these two windows.
- The panel flex is longer than Hirose's recommended FPC (4.5 mm stiffener, about 4 mm exposed fingers, against 2.5 mm / 1.5 mm): try the panel in a sample FH34SRJ connector (`parts.md`, J1).

## Battery and mechanical requirements

- The cell lies on the back over `BATTERY_AREA` (27 × 22 mm, x 13.3–40.3, y 1.0–23.0). The IMU U2 and the DSBGAs U4 and U8 are outside it. Parts that stay under the cell are ≤ 1.0 mm high (checked). **Mandatory:** an insulating sheet (e.g. 0.1 mm polyimide or fish paper) between cell and board, and a 0.2–0.3 mm compliant spacer frame (foam tape around the edge of the area) so the cell does not bear on the parts under it; no part may carry the cell's weight or swelling pressure.
- The IMU U2 is mounted without stress: no potting, glue or foam on it or over it, and no enclosure rib bearing on the board within 5 mm of it (it sits ≥ 5 mm from every edge and hole).
- **Support behind the button row:** the enclosure must back the board from behind along the button row (a rib or posts on the back side behind SW1–SW3, y ≈ 23–30), so pressing a button (≈ 4 N) does not bend the 0.8 mm board. U3's output capacitors C15 (10 µF 0603) and C16 (100 nF 0402) sit on the front between SW2 and SW3 (courtyards x 26.5–29.1, y 24.5–27.5, ≥ 0.1 mm from the switch courtyards); board flex there could crack them (a cracked C15/C16 shorts VQI_5V and stops charging).
- The OLED panel rests on rigid spacers 1.1–1.2 mm high under its cap only (positions in `parts.md`, "Mechanical interface"); it must never rest on J1 (Hirose FH34SRJ p.9: "Do not press down on the actuator or housing").

## Bought separately (not assembled)

- OLED panel EastRising ER-OLED0.96-1.3W (plugs into J1)
- 1S LiPo 150–250 mAh with protection PCB and a JST SH 2-pin plug (J2); check polarity
- 10 kΩ NTC, β 3370 (Semitec 103AT-2 type), wired to J7 and taped to the cell
- Qi receiver coil 22–25 mm with ferrite (candidates in `parts.md`), wired to J4
- Coin ERM motor 8–10 mm (J5) and piezo disc 12–15 mm (J6)

## Tools to buy with the first boards

- SWD programmer: Nordic nRF52840 DK or SEGGER J-Link EDU Mini. Needed once to flash the bootloader; every later update goes over Bluetooth.
- Tag-Connect TC2030-NL cable with adapter for the programmer (TC2030-CTX-NL for the 10-pin Cortex debug header). It presses onto the J3 footprint; nothing is soldered.

## Checks

```bash
KCLI=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
KIPY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
cd hardware/rev-a

# all Python checks (parts facts, netlist, board)
$KIPY -m unittest discover -s checks -p "test_*.py"

# electrical rules
$KCLI sch erc --severity-all --exit-code-violations -o build/erc.rpt swim-pacer-rev-a.kicad_sch

# design rules with schematic parity
$KCLI pcb drc --schematic-parity --severity-all --exit-code-violations -o build/drc.rpt swim-pacer-rev-a.kicad_pcb
```

ERC and DRC must finish with 0 errors and 0 warnings, 0 unconnected items and
0 schematic parity issues (`checks/test_placement.py`, class `Drc`; routing
checks in `checks/test_routing.py`). No DRC check is excluded. A warning excluded in
KiCad needs a one-line justification here. No ERC warning is excluded (Task 5);
the four checks the ERC report lists as "ignored" are KiCad's default
severities, not project settings.

```bash
# DNP / not-assembled symbol attributes (idempotent; refuses while a sheet is open in KiCad)
$KIPY checks/set_flags.py
# title block of all five sheets (title, rev, date, licence, sheet name; same rules)
$KIPY checks/set_title_block.py

# BOM for JLCPCB (fitted parts only) and schematic PDF
$KCLI sch export bom --fields 'Reference,Value,Footprint,LCSC,${QUANTITY}' \
  --labels "Reference,Value,Footprint,LCSC,Qty" --group-by "Value,Footprint,LCSC" \
  --exclude-dnp --ref-range-delimiter "" -o out/bom.csv swim-pacer-rev-a.kicad_sch
$KCLI sch export pdf -o out/swim-pacer-rev-a-schematic.pdf swim-pacer-rev-a.kicad_sch
```

```bash
# board outline, rules, netclasses, placement, holes, rule areas, silkscreen (Task 6;
# run after "Update PCB from schematic"; nothing hand-edited). Refuses while the
# board or a sheet is open in KiCad, and once the board has tracks (placing would
# tear them up; --force overrides)
$KIPY scripts/build_board.py
# OLED fold / stack-height model (OK / FAIL / UNDETERMINED per check, exit 1 on FAIL)
$KIPY checks/fit_model.py
# all copper (tracks, vias, pours) from scripts/route_data.py; refuses while locked
$KIPY scripts/route_board.py swim-pacer-rev-a.kicad_pcb
# drawings for the enclosure, placement plots, Fab-layer PDFs and the routed
# layer plots (out/routed-*.svg) into out/
$KIPY scripts/draw_views.py
```

Known noise: pcbnew-based scripts may print `swig/python detected a memory leak of
type 'ZONE *'` at exit (SWIG bookkeeping of removed rule areas; harmless). The
wxWidgets message `assert "traits" failed in Get(): create wxApp before calling
this` is suppressed by `checks/kicad_env.py`, which every pcbnew script imports.

`scripts/geometry.py` holds every mechanical number the three scripts share
(board, panel, holes, keep-outs, placement table).

`out/bom-check.md` records the check of every LCSC number against the JLCPCB
catalogue (2026-12-30).

## Exclusions and deviations

- **U6 reset delay below the plan's 7–12 s window.** TPS3421EG: 6.0 / 7.5 / 9.0 s min/typ/max (TI SBVS211B p.5). Accepted because the only longer option, TPS3420D (12.5 s), holds reset until a button is released and so breaks the "reset on the charger with buttons still held enters the bootloader" gesture. User documentation says "hold LEFT and RIGHT for about 8 s".
- **OLED supply switched.** The panel's charge-pump input (VBAT) is fed through load switch U8 on net `OLED_PWR_EN`, a net not in the plan's fixed-name list. The panel is out of spec below 3.5 V battery; firmware turns the display off below 3.5 V.
- **Piezo protection and drive.** Besides the series resistor the spec asks for (R26 1 kΩ), the piezo node has a bleed resistor (R27 1 MΩ) and a Schottky rail clamp (D4 BAS40-04T, PIEZO_DRV to V3V0 and GND on the disc side of R26), because a knocked disc generates tens of volts; the feedback sheet therefore also takes V3V0. Single-pin 0/3 V drive makes the piezo quiet; vibration is the primary cue (`parts.md`, Piezo disc).
- **Firmware duties the hardware relies on:** QSPI flash U7 in deep power-down before system-off; UICR PSELRESET programmed at first flash so nRESET works; motor PWM duty ≤ 3.0 V / VBAT; PIEZO_PWM in high drive and always driven (low in system-off); OLED image flipped (SSD1306 segment remap 0xA1 and COM scan direction 0xC8) because the panel is mounted rotated by 180°.
- **4 copper layers instead of 2** (see "Stack-up").
- **IMU not at the board centre.** The plan asks for U2 "near the board centre"; it sits at (9.8, 10.4) mm under U1, out from under the battery (review 2026-12-30: the cell must not press on the IMU). The requirement is relaxed to "≥ 5 mm from any edge and hole" (checked); firmware remaps the axes anyway.

Details in `parts.md`, section "Constraints for later tasks".
