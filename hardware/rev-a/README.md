# Swim Pacer Rev A board

First real Swim Pacer board: a small, sealed, head-worn device that replaces the
M5Stack StickS3 logger as the test platform. nRF52840 module (Raytac
MDBT50Q-1MV2), BMI270 IMU, Qi wireless charging (BQ51013B + BQ25101 at
about 100 mA), 0.96" 128 × 64 OLED on a ZIF connector, three top-actuated
buttons, vibration motor, piezo and status LED. Board outline 30 × 44 mm,
0.8 mm, 2 layers, ordered fully assembled from JLCPCB (Standard PCBA, batch of 5).

- Design spec: [`docs/superpowers/specs/2026-12-29-rev-a-pcb-design.md`](../../docs/superpowers/specs/2026-12-29-rev-a-pcb-design.md)
- Implementation plan: [`docs/superpowers/plans/2026-12-29-rev-a-pcb.md`](../../docs/superpowers/plans/2026-12-29-rev-a-pcb.md)
- Verified part facts (pins, packages, heights, LCSC numbers): [`parts.md`](parts.md)

Licence: CERN-OHL-S v2 (see `docs/licensing-eu.md`).

## Order as JLCPCB Standard PCBA

The charger U4 is a 0.4 mm-pitch DSBGA and the module U1 is listed as
"Standard Only". Economic PCBA does not accept them. U1 was not in JLCPCB
stock on 2026-12-29; it may need a parts pre-order or consignment (see
`parts.md`).

## Before ordering

- Hold a real ER-OLED0.96-1.3W panel against the J1 sketch and confirm pin 1 side and contact face before ordering boards. (J1 sketch and derivation: `parts.md`, section J1, "Orientation"; the schematic maps J1 pad k = flex pin 31 − k for the flex folded under the panel. Frame: front view, buttons at the top; the flex leaves the panel's bottom edge, flex pin 1 on the left, J1 opening facing down, pad 1 on the right.)
- The panel flex is longer than Hirose's recommended FPC (4.5 mm stiffener, about 4 mm exposed fingers, against 2.5 mm / 1.5 mm): try the panel in a sample FH34SRJ connector (`parts.md`, J1).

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

ERC and DRC must finish with 0 errors and 0 warnings. A warning excluded in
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

`out/bom-check.md` records the check of every LCSC number against the JLCPCB
catalogue (2026-12-30).

## Exclusions and deviations

- **U6 reset delay below the plan's 7–12 s window.** TPS3421EG: 6.0 / 7.5 / 9.0 s min/typ/max (TI SBVS211B p.5). Accepted because the only longer option, TPS3420D (12.5 s), holds reset until a button is released and so breaks the "reset on the charger with buttons still held enters the bootloader" gesture. User documentation says "hold LEFT and RIGHT for about 8 s".
- **OLED supply switched.** The panel's charge-pump input (VBAT) is fed through load switch U8 on net `OLED_PWR_EN`, a net not in the plan's fixed-name list. The panel is out of spec below 3.5 V battery; firmware turns the display off below 3.5 V.
- **Piezo protection and drive.** Besides the series resistor the spec asks for (R26 1 kΩ), the piezo node has a bleed resistor (R27 1 MΩ) and a Schottky rail clamp (D4 BAS40-04T, PIEZO_DRV to V3V0 and GND on the disc side of R26), because a knocked disc generates tens of volts; the feedback sheet therefore also takes V3V0. Single-pin 0/3 V drive makes the piezo quiet; vibration is the primary cue (`parts.md`, Piezo disc).
- **Firmware duties the hardware relies on:** QSPI flash U7 in deep power-down before system-off; UICR PSELRESET programmed at first flash so nRESET works; motor PWM duty ≤ 3.0 V / VBAT; PIEZO_PWM in high drive and always driven (low in system-off).

Details in `parts.md`, section "Constraints for later tasks".
