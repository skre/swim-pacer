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

## Order at JLCPCB (Standard PCBA)

Everything below is for ordering the boards by hand on jlcpcb.com. Nothing has
been uploaded or ordered yet. Read the whole section once before starting, and
work through "Known open risks before ordering" first.

### JLCPCB pages used (all read on the date given)

| Topic | Page | Read |
|---|---|---|
| Gerber and drill settings for KiCad | https://jlcpcb.com/help/article/how-to-generate-gerber-and-drill-files-in-kicad-9 ("Last updated on Nov 10, 2026") | 2026-12-31 |
| BOM and CPL column names for KiCad | https://jlcpcb.com/help/article/how-to-generate-the-bom-and-centroid-file-from-kicad (Nov 10, 2026) | 2026-12-31 |
| CPL fields, units, layer values | https://jlcpcb.com/help/article/pick-place-file-for-pcb-assembly (Sep 09, 2026) | 2026-12-31 |
| BOM fields | https://jlcpcb.com/help/article/bill-of-materials-for-pcb-assembly (Sep 09, 2026) | 2026-12-31 |
| Standard PCBA limits | https://jlcpcb.com/capabilities/pcb-assembly-capabilities | 2026-12-31 |
| Fees | https://jlcpcb.com/help/article/pcb-assembly-price (Oct 22, 2026) | 2026-12-31 |
| Rails, tooling holes, fiducials | https://jlcpcb.com/help/article/specifications-for-adding-process-edges-and-positioning-holes (Sep 09, 2026) | 2026-12-31 |
| Panel by JLCPCB with edge rails | https://jlcpcb.com/help/article/PCB-Panelization (Nov 10, 2026) | 2026-12-31 |
| Ordering a panel (rows × columns, quantity) | https://jlcpcb.com/help/article/how-do-i-order-a-panel (Nov 16, 2026) | 2026-12-31 |
| Panelizing for assembly | https://jlcpcb.com/help/article/Panelizing-your-PCB-for-Assembly (Sep 09, 2026) | 2026-12-31 |
| Mouse bites, customer panels | https://jlcpcb.com/blog/mouse-bite-panelization-guide (updated Nov 10, 2026) | 2026-12-31 |
| Multilayer stack-ups | https://jlcpcb.com/help/article/multi-layer-pcb-standard-laminated-structures (Nov 16, 2026) | 2026-12-31 |
| PCB capabilities (finishes, ENIG for 0.2–0.25 mm BGA pads) | https://jlcpcb.com/capabilities/pcb-capabilities | 2026-12-30 |

### Order settings

| Setting | Value | Why / source |
|---|---|---|
| Service | PCB Assembly, **Standard PCBA** | U4/U8 are 0.4 mm-pitch DSBGAs and U1 is "Standard Only"; Economic PCBA takes neither. Standard PCBA does "single & double sided placement" (capabilities). |
| Layers | 4 | stack-up section below |
| Size | 44 × 30 mm (single board; the panel is larger, see "Panel and tabs") | board outline |
| Thickness | 0.8 mm | `parts.md` constraint 11 |
| Stack-up | JLC04081H-3313 (4 layers, 0.8 mm; prepreg 0.1 / core 0.47 / prepreg 0.1 mm estimated) | name from third-party listings (see "Stack-up"); JLCPCB's own pages show the 0.8 mm stack-ups only as images. **Check on the order form** that this name is offered for 0.8 mm; if the form names another 0.8 mm 4-layer stack-up or other numbers, take the form's offer (the board has no impedance-controlled lines) and write down what was chosen here. |
| Impedance control | no | no controlled-impedance lines |
| Copper | outer 1 oz, inner 0.5 oz | JLCPCB multilayer standard (capabilities, read 2026-12-30) |
| Surface finish | **ENIG** | the 0.23 mm DSBGA lands of U4/U8 need a flat finish; JLCPCB: "0.2–0.25 mm BGA pad diameter requires ENIG" |
| Mask / silkscreen colour | any | nothing depends on the colour |
| Via covering | tented | all vias are tented in the design (Task 7); the Gerber mask layers have no via openings |
| Panel | **2 × 2 boards per panel** (columns X 2, rows Y 2), edge rails, each board joined to the frame only by its two tabs; details and the questions for support in "Panel and tabs" | the smallest array that reaches the 70 × 70 mm minimum; `out/panel-tabs.svg` |
| PCB quantity | **2 panels = 8 boards** (if support confirms that the quantity counts panels and allows 2) | JLCPCB's panel page: with "Panel by JLCPCB" the quantity counts panels ("10 big panels" for a quantity of 10). The plan's 5 boards need 2 panels of 4. |
| Assembly side | **both sides** | front: U1, J1, SW1–SW3, D1, R23, C15, C16; back: all other parts |
| PCBA quantity | all boards of the 2 panels (8), or as support allows; ask whether the PCBA quantity counts panels or boards and whether single boards of a panel can stay unassembled | capabilities page: Standard PCBA "Order volume 2 - 80000 pcs" (unit not stated) |
| Tooling holes / fiducials | "added by JLCPCB" on the rails | the board itself carries none (too small) |
| Files to upload | `out/swim-pacer-rev-a-gerbers.zip` (Gerbers + drill), then `out/bom-jlcpcb.csv` (BOM) and `out/cpl-jlcpcb.csv` (CPL) | settings below |
| Parts to pre-order or consign | **U1 Raytac MDBT50Q-1MV2, LCSC C5118826**: not in JLCPCB stock on 2026-12-29, not in the 2026-12-30 catalogue snapshot (`out/bom-check.md`). Place a parts pre-order for as many as boards are assembled (8 for 2 full panels) or consign the modules; it is listed "Extended", "Standard Only". | `parts.md` U1, constraint 9 |
| Extended parts | 18 part types (17 in `out/bom-check.md` plus U1) | see fees |
| Stock | as recorded on 2026-12-30 in `out/bom-check.md`; recheck in the BOM step of the order (the local catalogue snapshot was not updated on 2026-12-31) | |

Fees recorded from the price page (Oct 22, 2026); the quote shown when ordering is
binding: Standard PCBA setup $51.12 for two sides, stencil $16.42 for two sides,
feeder loading $1.53 per Basic or Extended part type (40 part types in the BOM,
about $61.20), $0.0016 per SMT joint, plus the parts themselves, the pre-order for
U1, the 4-layer ENIG board price (only shown by the instant quote) and shipping.
"Panel fee" applies only to more than one design in a panel.

### Files and export settings

All files under `out/` come from `scripts/export_fab.py` (see "Checks"); they are
committed. Upload set = exactly the 13 files in `out/gerbers/` and `out/drill/`,
packed in `out/swim-pacer-rev-a-gerbers.zip` (a test checks the zip against them).

| Item | Setting (JLCPCB KiCad 9 article) |
|---|---|
| Gerber layers | F.Cu, In1.Cu, In2.Cu, B.Cu, F/B.Mask, F/B.Silkscreen, F/B.Paste (both sides are assembled, so both stencils), Edge.Cuts |
| Paste on DNP spares | **B_Paste keeps the paste openings of the unfitted spares C3, C5, R3, R5** (two pads each). KiCad 10's Gerber export has no option to drop them, and the files are not edited by hand. A little reflowed solder on these eight unused pads is harmless and makes fitting a spare later easier. No paste on J3, J4–J7, TP1–TP5 (tested). |
| Names | Protel extensions (`.gtl .g1 .g2 .gbl .gts .gbs .gto .gbo .gtp .gbp .gm1`) |
| Format | 4.6, mm, X2 attributes and netlist attributes on, zones checked before plotting |
| Origin | absolute (KiCad page origin); the article names no other origin, and the CPL uses the same coordinates |
| Subtract mask from silkscreen | off (the article does not mention it; KiCad default) |
| Drill | Excellon, mm, decimal, alternate oval mode, absolute origin, **PTH and NPTH in separate files** (`-PTH.drl`, `-NPTH.drl`), no map |
| Gerber job file | **not produced**: KiCad's job file would claim three equal 0.2133 mm dielectrics, 1 oz inner copper and finish "None", because the board file has no physical stack-up section (see "Stack-up"). Stack-up and finish are set on the order form instead. |
| BOM `out/bom-jlcpcb.csv` | columns `Comment, Designator, Footprint, JLCPCB Part #` (article, method 1), one row per LCSC number, 78 parts |
| CPL `out/cpl-jlcpcb.csv` | columns `Designator, Mid X, Mid Y, Layer, Rotation`; coordinates as plain numbers in mm (`135.0000`), exactly what KiCad's position file gives once its headers are renamed (the article's method 1; "Coordinates should be in millimetres"); Layer `Top` / `Bottom`; both sides in one file; KiCad's rotation, no correction table. Mid Y is negative (KiCad's Y-up output, the same frame as the Gerbers); the placement preview shows whether every part lands on its pads |

Not in BOM and CPL (no part to place): J3 (Tag-Connect pads), J4–J7 (wire pads),
TP1–TP5 (test pads) and the DNP spare positions C3, C5, R3, R5. The mounting holes
H1–H3 are board-only.

### Ordering steps

1. Before anything else: work through "Known open risks before ordering" and send
   the panel questions to JLCPCB support ("Panel and tabs" below). Do not order
   before support has answered.
2. Pre-order U1 (LCSC C5118826) in the JLCPCB parts manager, or arrange consignment;
   wait until the parts are in your JLCPCB parts stock.
3. On jlcpcb.com, start a PCB quote and upload `out/swim-pacer-rev-a-gerbers.zip`.
   Check the outline in the preview: 44 × 30 mm, rounded corners, 4 layers detected.
4. Set the PCB options from the table above (layers 4, 0.8 mm, stack-up, ENIG)
   and the panel as support confirmed: "Panel by JLCPCB" yes, columns (X) 2, rows
   (Y) 2, quantity 2 (panels) — or the customer panel file and its quantity.
5. Switch on "PCB Assembly", choose **Standard**, **both sides**, quantity, tooling
   holes and fiducials added by JLCPCB, and paste the order remark
   ("Panel and tabs"). Attach `out/panel-tabs.svg` (or a PDF/PNG of it) where the
   form or support says.
6. Upload `out/bom-jlcpcb.csv` as BOM and `out/cpl-jlcpcb.csv` as CPL. If the
   upload dialog asks which column is which, map Comment, Designator, Footprint,
   JLCPCB Part # and Designator, Mid X, Mid Y, Layer, Rotation.
7. In the BOM step: every line must be matched to the LCSC number in the file
   (40 numbers); U1 must come from your pre-ordered stock. Nothing may be marked
   "do not place" except what is not in the file anyway.
8. **Placement preview (mandatory, before paying):** check every part in
   `out/placement-check.md` against the preview (pin 1 / cathode position), on
   both sides. Rotate parts in the preview where JLCPCB's library differs, and
   write down every correction in this README. Also check that no part sits on
   J3, J4–J7 or TP1–TP5.
9. Check the quote (fees above), then pay. After JLCPCB's engineering review,
   confirm their panel drawing (if they send one) against `out/panel-tabs.svg`
   before production.

### Panel and tabs

**The requirement.** Each board is joined to the panel frame **only by two 5 mm
break-off tabs (mouse bites)** at the windows recorded in `geometry.TAB_WINDOWS`
(drawn on the board's Cmts.User layer and in `out/panel-tabs.svg`), with a routed
gap everywhere else around the board. Frame and rails may surround the board on
all sides, as the assembler's conveyor needs. No tab, mouse bite or V-cut anywhere
else on the outline.

| Tab | Board-local (front view, origin top-left, y down) | Gerber coordinates (top view, Y up) | In words |
|---|---|---|---|
| top edge | x 16.9–21.9, y 0 | X 116.9 to 121.9 at Y −100.0 | on the long edge at the display end, 16.9 mm from the left (antenna) corner, 22.1 mm from the right corner |
| left edge | x 0, y 18.0–23.0 | X 100.0, Y −118.0 to −123.0 | on the short edge at the antenna end, 7.0–12.0 mm above the bottom edge |

Why nowhere else: the right edge carries the J5/J6 wire-pad copper 0.35 mm from it
and U8 1.4 mm from it; the bottom edge the J4/J7 pad copper 0.45 mm from it; U1's
courtyard overhangs the left edge at y 5–16.5; the top edge right of the window is
the OLED flex fold (x 22.1–37.6), left of it H3. Both windows have no part within
2 mm and no copper within 0.5–1 mm of the edge (Task 7).

**Panel size and quantity** (JLCPCB pages above):

- Standard PCBA needs a single board or panel of at least 70 × 70 mm with edge rails
  and fiducials (capabilities page; panel 70 × 70 to 250 × 250 mm). Recommended
  rails 5 mm, tooling holes 2 mm, fiducials 1 mm placed 3.85 mm from the panel edge
  (process-edge page); typical routed gap 1.6–2 mm, minimum 1.2 mm (mouse-bite
  guide).
- One column is 44 + 2 × 2 (gaps) + 2 × 5 (rails) = 58 mm wide: too narrow, so two
  columns. One row is 30 + 2 × 2 + 2 × 5 = 44 mm high: too low, so two rows. Two rows
  are 2 × 30 + 3 × 2 + 2 × 5 = 76 mm plus any frame strip between them. **The
  smallest panel is therefore 2 × 2 = 4 boards**, roughly 100 × 80 mm (each board
  needs frame at its top and left tab, so frame strips also run between the boards;
  the exact size is JLCPCB's or the panel file's).
- "Panel by JLCPCB" is entered as rows (Y) and columns (X), and the order quantity
  then counts **panels**: "If you set the panel configuration to 2 columns and 3 rows,
  we will merge 6 small PCBs into 1 large panel", and an order of 10 gives "a total
  of 10 big panels" (panel ordering page). The plan's 5 boards therefore mean
  **2 panels = 8 boards**.
- The same page says "For complex board outlines, you will need to panelize them
  yourself"; whether a rounded rectangle with two fixed tab positions counts as
  complex is not stated.

**What the documentation leaves open.** No page describes how a customer chooses the
tab positions in a "Panel by JLCPCB" order, and the remark field is not documented
for this. The mouse-bite guide says: "For panels supplied as gerber files, we follow
the file's specifications"; for text descriptions or outline drawings without
Gerbers JLCPCB "make[s] our own adjustments for non-compliant positions (such as
mouse bites, connection positions, clearances, etc.)". So a remark with a drawing is
**not** guaranteed to be followed; **the only documented way to get exactly these
tabs is a customer-supplied panel Gerber.**

Before ordering, ask JLCPCB support (attach `out/panel-tabs.svg`):

1. "Can 'Panel by JLCPCB' (2 columns × 2 rows) for a two-sided Standard PCBA order
   join each board to the frame only by mouse-bite tabs at the two places in the
   drawing, with a routed gap everywhere else, and will you send the panel drawing
   for approval before production?"
2. "Is a 44 × 30 mm, 0.8 mm board held by only these two 5 mm tabs acceptable for
   two-sided stencil printing and placement? If you need more support, where?"
   (There is no other place for a tab; if they insist on more, stop and ask for a
   board change.)
3. "Does the PCB quantity count panels (2 panels = 8 boards), is 2 panels allowed,
   and does the PCBA quantity count panels or boards? Can single boards of a panel
   stay unassembled?"
4. "Is this rounded outline a 'complex board outline' that I must panelize myself?
   If so, do you accept a customer panel Gerber for Standard PCBA, and in what size?"
5. "Where do I attach the drawing (remark field, file upload, e-mail)?"

If support confirms questions 1 and 4 ("Panel by JLCPCB" is fine), order it with
this remark:

> Panel by JLCPCB, 2 x 2 boards per panel, edge rails as you need them. Each board
> is joined to the frame ONLY by two mouse-bite tabs of 5 mm, with a routed gap
> everywhere else: tab 1 on the long edge at Gerber Y -100.0 from X 116.9 to
> 121.9 mm (16.9 mm from the top-left corner); tab 2 on the short edge at Gerber
> X 100.0 from Y -118.0 to -123.0 mm (7-12 mm above the bottom-left corner). See the
> attached panel-tabs drawing (also on layer Cmts.User). NO other tabs, mouse bites
> or V-cut anywhere on the board outline: pads are 0.35-0.45 mm from the other
> edges and a module overhangs the left edge. Please send the panel drawing for
> approval before production.

If support does not confirm it, a **customer panel Gerber** is needed. It was not
made in Task 8 (no panelising tool is installed); it is a follow-up job. It must
contain, from the JLCPCB pages above: a panel of at least 70 × 70 mm and at most
250 × 250 mm; 5 mm rails with 2 mm tooling holes and 1 mm fiducials 3.85 mm from
the panel edge (or "added by JLCPCB" if support allows); each board joined to the
frame only by the two 5 mm tabs above; mouse bites of 0.60 mm holes, 5–8 per set,
0.35–0.4 mm edge to edge (0.3 mm minimum); routed gaps of 1.6–2 mm (1.2 mm minimum)
everywhere else; all board layers repeated per board. The CPL then needs the
coordinates of every board in the panel (or JLCPCB's confirmation that they step
it themselves).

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
layers, their types and the 0.8 mm thickness. The board file has no
`(stackup ...)` section at all, so KiCad falls back to its defaults (three equal
dielectrics, 1 oz inner copper, finish "None"). Task 8 tried the KiCad MCP stack-up
tools: `get_stackup` answers "Board has no stackup" and `set_stackup_layer` only
edits rows of an existing section, so the stack-up could not be written without
hand-editing the board file. It only matters for impedance (none on this board) and
for the Gerber job file, which is therefore left out of the upload; stack-up and
ENIG are chosen on the order form ("Order settings"). Board Setup → Physical
Stackup in the KiCad GUI can add it later (values in `STACKUP`).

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
  four copper layers (rule areas `RT_TAB1_*`, `RT_TAB2_*`). See "Panel and tabs".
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

## Known open risks before ordering

All in one place; each one costs a re-spin if it is wrong.

1. **OLED panel against the J1 sketch.** Hold a real ER-OLED0.96-1.3W panel against the J1 sketch and confirm pin 1 side and contact face before ordering boards. (J1 sketch and derivation: `parts.md`, section J1, "Orientation"; the schematic maps J1 pad k = flex pin 31 − k for the flex folded under the panel. Frame: front view as the user sees it, display at the top, buttons at the bottom; the panel is mounted rotated by 180°, its flex leaves the panel's TOP edge, flex pin 1 on the right, J1 opening facing up, pad 1 on the left.) The rotated panel shows its image upside down until the firmware flips it (firmware duties below).
2. **Flex in a sample connector.** The panel flex is longer than Hirose's recommended FPC (4.5 mm stiffener, about 4 mm exposed fingers, against 2.5 mm / 1.5 mm): try the panel in a sample FH34SRJ-30S-0.5SH connector (LCSC C324727, `parts.md` J1).
3. **Cover-glass thickness unknown.** The fit model (`checks/fit_model.py`) stops at the panel's polarizer (z 2.70–2.80); the enclosure's display window/cover glass is not in it yet, nor is the button stem height (3.4 mm, 0.6 mm above the polarizer) checked against it.
4. **Qi tuning on the bench.** The coil tuning capacitors are fitted for the TDK WR222230 (Ls 27 µH) with Ls' assumed equal to Ls until measured in the final stack (ferrite sheet, battery); RECT capacitance (C12, C13, 2 × 10 µF X5R 0603 + 100 nF) and the resonance must be checked on the bench (`parts.md`, "Qi receiver coil"). The spare positions C3, C5 (DNP) are there for retuning.
5. **X7R instead of C0G on the Qi capacitors.** TI recommends C0G; X7R was accepted because C0G at 47 nF only exists in packages taller than the 1.0 mm back-side limit. X7R loses capacitance with DC bias and temperature (`parts.md`).
6. **Single OUT via at U3.** VQI_5V leaves U3 through one via to C15/C16 on the front; add a second via in a later revision if VQI_5V rings on the bench (Task 7 review).
7. **Crystal and antenna untested.** Y1 (32.768 kHz) with its 20 pF load capacitors and the module antenna near the left edge (tab rest at y 18–23) are not verified on hardware; check LFXO start-up and BLE range on the first board.
8. **Panel tabs and quantity** ("Panel and tabs"): JLCPCB's documentation does not promise tab positions for its own panelisation, and the panel quantity rules need support's confirmation; get support's answer first.
9. **U1 availability:** pre-order or consignment ("Order settings").
10. **Stack-up name** JLC04081H-3313 is not on a JLCPCB text page; confirm it on the order form ("Order settings", "Stack-up").
11. **Placement preview is mandatory before paying** ("Ordering steps", step 8; `out/placement-check.md`): JLCPCB does not document how it reads KiCad's rotations (bottom side included) or the CPL frame; only the preview shows whether every part sits right.
12. **Paste on the DNP spares** C3, C5, R3, R5 is in the stencil on purpose ("Files and export settings").
13. **Enclosure must back the board behind the button row**, or C15/C16 next to SW2/SW3 can crack ("Battery and mechanical requirements").
14. **Battery insulating sheet and spacer frame are mandatory** ("Battery and mechanical requirements").
15. **Independent review.** The schematic and layout were made and reviewed with automated checks and AI-assisted reviews only. Have someone with PCB design experience review the schematic (`out/swim-pacer-rev-a-schematic.pdf`) and the layout (`out/routed-*.svg`, `out/board-*.png`) before money is spent.

## Battery and mechanical requirements

- The cell lies on the back over `BATTERY_AREA` (27 × 22 mm, x 13.3–40.3, y 1.0–23.0). The IMU U2 and the DSBGAs U4 and U8 are outside it. Parts that stay under the cell are ≤ 1.0 mm high (checked). **Mandatory:** an insulating sheet (e.g. 0.1 mm polyimide or fish paper) between cell and board, and a 0.2–0.3 mm compliant spacer frame (foam tape around the edge of the area) so the cell does not bear on the parts under it; no part may carry the cell's weight or swelling pressure.
- The IMU U2 is mounted without stress: no potting, glue or foam on it or over it, and no enclosure rib bearing on the board within 5 mm of it (it sits ≥ 5 mm from every edge and hole).
- **Support behind the button row:** the enclosure must back the board from behind along the button row (a rib or posts on the back side behind SW1–SW3, y ≈ 23–30), so pressing a button (≈ 4 N) does not bend the 0.8 mm board. U3's output capacitors C15 (10 µF 0603) and C16 (100 nF 0402) sit on the front between SW2 and SW3 (courtyards x 26.5–29.1, y 24.5–27.5, ≥ 0.1 mm from the switch courtyards); board flex there could crack them (a cracked C15/C16 shorts VQI_5V and stops charging).
- The OLED panel rests on rigid spacers 1.1–1.2 mm high under its cap only (positions in `parts.md`, "Mechanical interface"); it must never rest on J1 (Hirose FH34SRJ p.9: "Do not press down on the actuator or housing").

## Bought separately (not assembled)

| Item | Notes |
|---|---|
| OLED panel EastRising ER-OLED0.96-1.3W | plugs into J1; buydisplay.com, not stocked by LCSC (`parts.md`, OLED panel) |
| 1S LiPo 150–250 mAh with protection PCB and a JST SH 2-pin plug | J2; housing SHR-02V-S(-B), contacts SSH-003T-P0.2 (`parts.md`, battery connector). **Check polarity**: J2 pad 1 = VBAT (+) is the contact nearer the display edge (y 26.2, pad 2 at y 27.2). The "+" / "−" marks on the back silkscreen lie inside the connector body outline and are hidden once J2 is fitted; only "VBAT" beside it stays visible. Confirm with a continuity check from TP1 (VBAT) to the J2 contact before plugging in |
| 10 kΩ NTC, β 3370 (Semitec 103AT-2 or Mitsubishi TH05-3H103F) | wired to J7 and taped to the cell; without it the charger does not charge (by design) |
| Qi receiver coil 22–25 mm with ferrite | wired to J4; reference TDK WR222230-26M8-G (LCSC C3606555), candidates in `parts.md` |
| Ferrite sheet covering the whole cavity floor | between coil and battery (spec, "Nothing conductive between the Qi coil and the charging pad") |
| Coin ERM motor 8–10 mm, 3 V | J5 (`+` on pad 1); start current ≤ 200 mA at 3 V |
| Piezo disc 12–15 mm, bare | J6, glued to the housing wall |
| Insulating sheet (e.g. 0.1 mm polyimide or fish paper) and 0.2–0.3 mm foam spacer tape | between cell and board, mandatory ("Battery and mechanical requirements") |
| Qi charging pad (any Qi transmitter) | for testing |
| Sample FH34SRJ-30S-0.5SH connector | to try the panel flex before ordering (risk 2) |

## Tools to buy with the first boards

- SWD programmer: Nordic nRF52840 DK or SEGGER J-Link EDU Mini. Needed once to flash the bootloader; every later update goes over Bluetooth.
- Tag-Connect TC2030-NL cable with adapter for the programmer (TC2030-CTX-NL for the 10-pin Cortex debug header). It presses onto the J3 footprint on the back; nothing is soldered. Its guide pins come through to the front between U1 and SW1.
- A multimeter with a µA range (sleep current) and a bench supply with current limit, set to 3.7–4.0 V, as a battery stand-in for the first power-up.

## Bring-up order

Test points on the back: TP1 VBAT, TP2 VQI_5V, TP3 V3V0, TP4 I2C_SDA, TP5 I2C_SCL
(TP1 and TP3–TP5 at the top edge, y 2.4; TP2 at (19.5, 24.5)); reachable before the
cell is fitted.

1. **Visual check** under a magnifier: every part present and turned as in
   `out/placement-check.md`, no bridges on U4/U8 (DSBGA), U3 and J1.
2. **No shorts, unpowered:** resistance TP1 (VBAT) to GND, TP3 (V3V0) to GND and
   TP1 to TP3 must not be near 0 Ω (GND: J2 pad 2).
3. **Never power it from Qi without a battery.** The 3.0 V LDO U5 takes its input
   only from VBAT (EN tied to IN = VBAT, `parts.md` U5), and without a cell VBAT is
   only the charger's output with 1 µF on it; with no NTC fitted the charger also
   stays off by design (cold pending, `parts.md` U4). The design does not support
   running from the pad alone (plan, Review Focus 4).
4. **Battery in:** first find J2's + contact (the one nearer the display edge; it
   beeps to TP1 on the continuity tester) and check the cell lead order in the plug
   against it; do not rely on the silkscreen "+" (hidden under the connector); ideally
   use a current-limited supply (3.7 V, limit 50 mA) on J2 for the first power-up.
5. **3.0 V rail** at TP3: about 3.0 V (U5, TPS7A0230; the output tolerance is in its datasheet, SBVS277C).
6. **SWD flash** through J3 with the TC2030-NL cable. The first flash must also
   program UICR PSELRESET[0] and [1] with P0.18; only then do nRESET, the J3 reset
   pad and the LEFT+RIGHT hardware reset (U6, hold about 8 s) work
   (`parts.md` constraint 7).
7. **Sleep current** with firmware in system-off (flash U7 in deep power-down,
   panel in sleep, OLED_PWR_EN low, MOTOR_EN and PIEZO_PWM driven low): expected
   about 5.3 µA typical, 11.65 µA worst case, target below 15 µA (`parts.md`
   constraint 12). Measure in series with the battery.
8. **I2C devices:** BMI270 at 0x68, OLED at 0x3C (`parts.md` U2, sensors_ui).
   Plug the panel in with the board unpowered; close the J1 actuator before
   laying the panel down.
9. **Buttons** LEFT, MID, RIGHT (idle high, low when pressed).
10. **Motor** with PWM duty ≤ 3.0 V / VBAT from the start (constraint 20), never
    100 % on a full cell.
11. **Piezo** (high drive on P0.24, quiet by design).
12. **Qi charging** with coil, ferrite sheet and NTC fitted: TP2 (VQI_5V) present on
    the pad, CHG_STAT low while charging (U4 CHG, `parts.md`), about 90 mA charge current; check the coil
    tuning (risk 4).
13. **Battery divider:** VBAT_SENSE_EN high, compare the ADC reading with TP1.

## Checks

```bash
KCLI=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
KIPY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
cd hardware/rev-a

# all Python checks (parts facts, netlist, board, fabrication outputs); output must be
# only dots and "OK"
$KIPY -W error -m unittest discover -s checks -p "test_*.py"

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

```bash
# fabrication outputs (Task 8): Gerbers, drill, upload zip, bom.csv, positions.csv,
# JLCPCB BOM/CPL, placement-check.md, panel-tabs.svg, renders. Refuses while the board
# or a sheet is open in KiCad; --no-render skips the two PNGs (the slow part)
$KIPY scripts/export_fab.py
```

The suite exports the schematic netlist to `build/netlist.xml` inside the checkout
(`build/` is git-ignored) and reads it for the netlist checks.

`checks/test_outputs.py` checks these files: all 11 Gerber layers and both drill
files present, no job file, the zip equal to the files on disk, no timestamps,
BOM / CPL / position file against the netlist's fitted set (78 parts) and the board
(side, position, rotation from pcbnew; CPL values plain numbers), every BOM line
with an LCSC number, every placement-check row against pcbnew (pin-1 pad, net,
position, direction, rotation), the paste layers (fitted parts per side plus the
DNP spares C3, C5, R3, R5; nothing on J3, J4–J7, TP1–TP5), the panel drawing and
the README remark (tabs in Gerber coordinates, "only by two" tabs), and a Gerber
sanity pass: outline 44 × 30 mm at the absolute origin, drill hits = vias + pad
holes on the board (212 vias + 6 non-plated holes: H1–H3 and J3's three guide
holes; no plated pad holes), vias tented (no via inside a mask opening), the U4/U8
DSBGA mask openings 0.27–0.29 mm on 0.23 mm lands, all four copper layers not
empty and with no coordinate at x < 4.15 (antenna band). Running `export_fab.py`
twice gives byte-identical files except the two PNG renders (KiCad's ray tracer
does not give identical bytes; the test only checks their size). The B_Cu Gerber
comes from KiCad's zone check before plotting and can differ from the stored fill
by a few polygon vertices (the reviewer saw 3); the stored fill passes DRC.

### What is in out/

| File | What | Made by |
|---|---|---|
| `swim-pacer-rev-a-gerbers.zip` | **upload to JLCPCB**: the 11 Gerbers and 2 drill files | `export_fab.py` |
| `gerbers/`, `drill/` | the same files unpacked | `export_fab.py` |
| `bom-jlcpcb.csv`, `cpl-jlcpcb.csv` | **upload to JLCPCB**: BOM and placement in JLCPCB's column names | `export_fab.py` |
| `bom.csv`, `positions.csv` | KiCad BOM (fitted parts) and position file (CSV, mm, both sides) | `export_fab.py` (Task 5 BOM procedure) |
| `placement-check.md` | pin 1 / cathode of every orientation-critical part, for the placement preview; parts without 3D model | `export_fab.py` |
| `panel-tabs.svg` | outline with the two tab windows and the no-tab edges, for the order | `export_fab.py` |
| `board-front.png`, `board-back.png` | 3D renders | `export_fab.py` |
| `bom-check.md` | LCSC numbers checked against the JLCPCB catalogue (2026-12-30) | Task 5, by hand |
| `swim-pacer-rev-a-schematic.pdf` | schematic | kicad-cli (above) |
| `fit-plan.svg`, `fit-side.svg` | dimensioned drawings for the enclosure | `draw_views.py` |
| `placement-front.svg`, `placement-back.svg`, `fab-front.pdf`, `fab-back.pdf` | placement plots and Fab-layer assembly drawings (back mirrored) | `draw_views.py` |
| `routed-*.svg` | one plot per copper layer, and copper/silk/mask per side | `draw_views.py` |

`scripts/geometry.py` holds every mechanical number the scripts share
(board, panel, holes, keep-outs, placement table).

`out/bom-check.md` records the check of every LCSC number against the JLCPCB
catalogue (2026-12-30).

## Exclusions and deviations

- **U6 reset delay below the plan's 7–12 s window.** TPS3421EG: 6.0 / 7.5 / 9.0 s min/typ/max (TI SBVS211B p.5). Accepted because the only longer option, TPS3420D (12.5 s), holds reset until a button is released and so breaks the "reset on the charger with buttons still held enters the bootloader" gesture. User documentation says "hold LEFT and RIGHT for about 8 s".
- **OLED supply switched.** The panel's charge-pump input (VBAT) is fed through load switch U8 on net `OLED_PWR_EN`, a net not in the plan's fixed-name list. The panel is out of spec below 3.5 V battery; firmware turns the display off below 3.5 V.
- **Piezo protection and drive.** Besides the series resistor the spec asks for (R26 1 kΩ), the piezo node has a bleed resistor (R27 1 MΩ) and a Schottky rail clamp (D4 BAS40-04T, PIEZO_DRV to V3V0 and GND on the disc side of R26), because a knocked disc generates tens of volts; the feedback sheet therefore also takes V3V0. Single-pin 0/3 V drive makes the piezo quiet; vibration is the primary cue (`parts.md`, Piezo disc).
- **Firmware duties the hardware relies on** (`parts.md`, constraints 3, 4, 7, 12, 15, 18, 20, 21):
  - UICR PSELRESET[0] and [1] programmed with P0.18 at the first SWD flash, so nRESET and the LEFT+RIGHT reset work.
  - QSPI flash U7 in deep power-down (B9h) before system-off; QSPI_CS kept high, WP# (P0.22) driven or pulled up; QSPI pins in high drive.
  - OLED: image flipped (SSD1306 segment remap 0xA1 and COM scan direction 0xC8) because the panel is mounted rotated by 180°; power sequence: OLED_PWR_EN low until VDD is up and OLED_RES has been low ≥ 3 µs; AEh before OLED_PWR_EN goes low; panel in sleep (AEh) whenever the display is off (VDD is never switched); OLED_RES driven low before system-off; display off below 3.5 V battery.
  - Motor: PWM duty ≤ 3.0 V / VBAT, at ≥ 20 kHz or ≤ 1 kHz; MOTOR_EN driven low in system-off.
  - Piezo: PIEZO_PWM (P0.24) in high drive and always driven after boot (low in system-off).
  - Battery sense: VBAT_SENSE_EN high only while measuring (the divider draws about 63 µA while on).
  - IMU BMI270 suspended in sleep (the sleep budget counts 3.5 µA for it).
- **4 copper layers instead of 2** (see "Stack-up").
- **Solder paste on the DNP spares C3, C5, R3, R5.** The back stencil prints paste on their pads (KiCad 10's Gerber export cannot leave it out; the Gerbers are not edited by hand). Harmless, and it eases fitting a spare later ("Files and export settings").
- **IMU not at the board centre.** The plan asks for U2 "near the board centre"; it sits at (9.8, 10.4) mm under U1, out from under the battery (review 2026-12-30: the cell must not press on the IMU). The requirement is relaxed to "≥ 5 mm from any edge and hole" (checked); firmware remaps the axes anyway.

Details in `parts.md`, section "Constraints for later tasks".
