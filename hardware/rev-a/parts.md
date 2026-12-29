# Swim Pacer Rev A: verified part facts

Source of truth for pin numbers, packages, heights and LCSC numbers used by the
schematic and layout tasks. Every fact carries its source as
`(<datasheet>, p.<page>)`; page numbers are PDF page numbers of the document
named in the section's `Datasheet:` line. Facts that could not be checked
against a datasheet are marked **UNVERIFIED**.

Stock figures are from the JLCPCB in-stock catalogue snapshot of 2026-12-29
(kicad-mcp JLCPCB database, source "cdfer"). A batch of 5 boards needs only
single-digit quantities per part.

Assembly service: the board must be ordered as **JLCPCB Standard PCBA**.
Economic PCBA allows BGA pitch down to 0.5 mm only; Standard allows 0.3 mm,
which U4 and U8 (0.4 mm DSBGA) need, and JLCPCB lists U1 (C356849) as
"PCBA Type: Standard Only" (jlcpcb.com/capabilities/pcb-assembly-capabilities
and the jlcpcb.com/partdetail/C356849 page, read 2026-12-29).

## Open questions answered

- LF crystal on module: no. The datasheet's parameter table says "32MHz/32.768KHz – 32.768KHz晶振需外接" ("the 32.768 kHz crystal must be connected externally") (Ebyte E73-2G4M08S1C datasheet p.6), and the module schematic shows only the 32 MHz crystal XT1 on XC1/XC2 (p.8). XL1 = P0.00 is pad 11 and XL2 = P0.01 is pad 13 (p.7), so Y1 is fitted on pads 11 and 13.
- DC/DC inductors on module: REG1 (DCC, 1.3 V core) LC filter yes: the module schematic shows DCC (ball B3) → L2 10 µH → L1 15 nH → DEC4 (ball B5) with C1 1 µF and C2 47 nF, all inside the module (Ebyte datasheet p.8; low-resolution schematic image, values read off it). REG0 (DCCH, high-voltage stage) inductor no: DCCH is brought out unfiltered on pad 25 ("DCH", "DC/DC 转换器输出", p.7) and nothing on the module connects to it (p.8). Rev A runs in normal-voltage mode (3.0 V on VDD and VDDH tied), in which REG0 is disabled automatically (nRF52840 PS v1.1 p.61), so REG0 needs no inductor and pad 25 stays open (PS v1.1 p.595, configuration 6: DCCH unconnected). Firmware may enable the REG1 DC/DC (DCDCEN = 1); it must never enable DCDCEN0. The Ebyte datasheet itself does not state DC/DC usage in words; its current figures are all quoted "DC/DC, 3 V" (p.5).
- U4 charge current range: 10 mA to 250 mA, set by RISET = KISET / IOUT with KISET = 135 AΩ typ, so 100 mA needs RISET = 1.35 kΩ (bq2510x SLUSBV8C p.5, p.6).
- U3 package pitch: 0.5 mm (VQFN-20 RHL, 3.5 × 4.5 mm, 1 mm max height) (BQ51013B SLUSB62D p.46).
- J1 pin count and pitch: 30 pins, 0.5 mm pitch, FPC 0.3 ± 0.03 mm thick with stiffener (ER-OLED0.96-1 datasheet p.8; Hirose FH34SRJ p.2).
- SW1 actuation force: 3.92 N (Alps SKRAALE010 product sheet p.1).

## U1

Ebyte nRF52840 module with ceramic antenna (variant S1C; not S1CX = IPEX
connector, not S1E = nRF52833) (Ebyte datasheet p.4, p.12). Front side.

- Part: Ebyte (Chengdu Ebyte Elec Tech) E73-2G4M08S1C, nRF52840-QIAAC0 (aQFN73) inside (Ebyte datasheet p.6)
- LCSC: C356849 (stock 1178, Extended; JLCPCB part page: "PCBA Type: Standard Only", read 2026-12-29)
- Package: SMD module 13.0 × 18.0 mm (± 0.1), 43 pads at 1.27 mm pitch (Ebyte datasheet p.6, "Pad quantity: 43"). 28 castellated edge pads (half-holes): pads 1–10 down one long side, the odd pads 11–25 along the short edge opposite the antenna, pads 26, 27 and the odd pads 29–43 down the other long side. **Plus 15 pads under the body** (not castellated, 0.80 × 0.80 mm): the even pads 12–24 in a row parallel to the short edge, and the even pads 28–42 in a column parallel to the long side (p.6). Edge pad lands: 1.00 × 0.80 mm on the underside, 0.50 × 0.80 mm visible on top, half-hole 0.65 mm (p.6, dimension reading of the drawing). The datasheet gives no recommended PCB land pattern.
- Height: 3.0 mm (3.00 ± 0.1 mm overall, module PCB plus shield, side view) (Ebyte datasheet p.6)
- Datasheet: https://jlcpcb.com/api/file/downloadByFileSystemAccessId/8757809255427002368 (Ebyte "E73-2G4M08S1C 产品规格书", Chinese, revision 2.4 of 2025-06-09 per the revision table on p.13–14; linked from the C356849 part page). An English edition exists on ebyte.com but was not read; facts below are from the Chinese edition.
- Supply: 1.7–5.5 V, typ 3.3 V, absolute max 5.5 V; "≥ 3.3 V 可保证输出功率" ("≥ 3.3 V guarantees the output power"); I/O level 3.3 V, 5 V TTL risks damage (Ebyte datasheet p.4, p.5). Rev A feeds 3.0 V: inside the range; the module's own current table is measured at "DC/DC, 3 V" incl. +8 dBm TX 17.05 mA (p.5). Output power at 3.0 V vs 3.3 V is not stated (**UNVERIFIED** whether the full +8 dBm is reached at 3.0 V).
- Module-level sleep current: not stated by Ebyte. The chip's System OFF current is 0.4 µA at 3 V without RAM retention (nRF52840 PS v1.1 p.56); any extra module leakage is **UNVERIFIED**.
- On-module parts (Ebyte datasheet p.8): 32 MHz crystal with 12 pF caps, REG1 DC/DC LC filter (see Open questions), 100 nF decoupling at the VDD balls (C4, C23, C25), three 4.7 µF capacitors on the VDD/VDDH/DECUSB side (C11, C12, C22), DEC1/DEC3 decoupling, RF match and ceramic antenna (values read from a low-resolution image). No 32.768 kHz crystal.
- Programming: SWD with a J-Link or equivalent; the module ships blank ("出厂无程序") (Ebyte datasheet p.4, p.8).

Mechanical drawing orientation (Ebyte datasheet p.6). The left drawing is the
top view (shield up): pad 1 bottom right, pads 25 … 11 along the top edge from
left to right, antenna at the bottom end. The right drawing is the
**underside view (mirrored)**: pad 1 bottom left, pads 11 … 25 from left to
right; only this view shows the under-body pads. The footprint must be drawn
as seen from the top, i.e. mirrored from the right-hand drawing. Positions read
from the underside drawing (mm, from the module outline):

- Short edge row (pads 11, 13, … 25): centres 2.06 mm from each long side, pitch 1.27 mm.
- Inner row (pads 12, 14, … 24): centres offset by half a pitch from the edge row (first one 2.69 mm from the side), 2.1 mm from the short edge (dimension read as pad-centre distance; check).
- Long sides: pad 10 and pad 26 centres 2.60 mm from the short edge (the edge with pads 11–25); pads 10 … 1 and 26, 27, 29 … 43 at 1.27 mm pitch, so pad 1 and pad 43 centres are 3.97 mm from the antenna end.
- Inner column (pads 28, 30, … 42): centres 2.1 mm in from the long side carrying pads 26–43, at half-pitch offsets (pad 28 centre 4.505 mm, pad 42 centre 4.605 mm from the respective short edges).

These coordinates are a reading of a dimensioned raster drawing, not a land
pattern: Task 3 must cross-check them (13.0 = 2 × 2.06 + 7 × 1.27 ✓;
18.0 = 2.60 + 9 × 1.27 + 3.97 ✓).

Antenna and keep-out (Ebyte datasheet p.6, p.9):

- The ceramic antenna sits at the short end opposite pads 11–25, in the strip between the pad 1 / pad 43 row and the module edge (≈ 4 mm × 13 mm; the drawing shows the antenna there, p.6).
- The datasheet gives **no dimensioned keep-out**. Its layout text (p.9): no high-frequency digital, high-frequency analog or power traces under the module; if a trace must pass under it, fill the top layer under the module with well-grounded copper and route on the bottom layer near the module's digital part; keep the module away from switching supplies, transformers and other noise sources; keep the antenna exposed, never inside metal.
- Rev A rule (spec: "No copper under the module antenna"): no copper, on any layer, under the antenna strip, i.e. from 0.5 mm beyond the pad 1 / pad 43 row to the module end and across the full 13 mm width; place that end at the board edge (antenna strip on or slightly over the edge). The 0.5 mm margin and the exact strip boundary are a design choice, **UNVERIFIED** against an Ebyte recommendation.

Pin table (Ebyte datasheet p.7; port names and drive class from nRF52840 PS
v1.1 p.576–578 using the chip ball given by Ebyte). "Edge" = castellated,
"inner" = pad under the body. "LF" = "standard drive, low frequency I/O only"
(nRF52840 PS v1.1 p.576–578): not for I²C, SPI/QSPI or fast PWM.

| Pad | Ebyte name | nRF52840 ball / port | Where | Class | Use on Rev A |
|---|---|---|---|---|---|
| 1 | P1.11 | B19 P1.11 | edge | LF | spare / slow GPIO |
| 2 | P1.10 | A20 P1.10 | edge | LF | spare / slow GPIO |
| 3 | P0.03 | B13 P0.03/AIN1 | edge | LF, analog | VBAT_SENSE candidate |
| 4 | AI4 | B11 P0.28/AIN4 | edge | LF, analog | slow input |
| 5 | GND | – | edge | – | GND |
| 6 | P1.13 | A16 P1.13 | edge | LF | slow GPIO |
| 7 | AI0 | A12 P0.02/AIN0 | edge | LF, analog | slow input |
| 8 | AI5 | A10 P0.29/AIN5 | edge | LF, analog | slow input |
| 9 | AI7 | A8 P0.31/AIN7 | edge | LF, analog | slow input |
| 10 | AI6 | B9 P0.30/AIN6 | edge | LF, analog | slow input |
| 11 | XL1 | D2 P0.00/XL1 | edge | – | Y1 (XL1) |
| 12 | P0.26 | G1 P0.26 | inner | full | GPIO |
| 13 | XL2 | F2 P0.01/XL2 | edge | – | Y1 (XL2) |
| 14 | P0.06 | L1 P0.06 | inner | full | GPIO |
| 15 | AI3 | K2 P0.05/AIN3 | edge | full, analog | GPIO |
| 16 | P0.08 | N1 P0.08 | inner | full | GPIO |
| 17 | P1.09 | R1 P1.09 | edge | full | GPIO |
| 18 | AI2 | J1 P0.04/AIN2 | inner | full, analog | GPIO |
| 19 | VCC | VDD | edge | power | V3V0 |
| 20 | P0.12 | U1 P0.12 | inner | full | GPIO |
| 21 | GND | – | edge | – | GND |
| 22 | P0.07 | M2 P0.07 | inner | full | GPIO |
| 23 | VDH | VDDH (Y2) | edge | power | V3V0 (tied to VDD: normal-voltage mode, PS v1.1 p.61) |
| 24 | GND | – | inner | – | GND |
| 25 | DCH | DCCH (AB2) | edge | power | not connected (PS v1.1 p.595, config. 6) |
| 26 | RST | AC13 P0.18/nRESET | edge | full | NRESET (works only after UICR PSELRESET is written, PS v1.1 p.45, p.69) |
| 27 | VBS | VBUS (AD2) | edge | power | GND (USB unused; PS v1.1 p.595, config. 6 ties VBUS to ground) |
| 28 | P15 | AD10 P0.15 | inner | full | GPIO |
| 29 | – (D−) | AD4 D− | edge | USB | not connected (config. 6) |
| 30 | P17 | AD12 P0.17 | inner | full | GPIO |
| 31 | D+ | AD6 D+ | edge | USB | not connected (config. 6) |
| 32 | P0.20 | AD16 P0.20 | inner | full | GPIO |
| 33 | P0.13 | AD8 P0.13 | edge | full | GPIO |
| 34 | P0.22 | AD18 P0.22 | inner | full | GPIO (one of Nordic's QSPI pins) |
| 35 | P0.24 | AD20 P0.24 | edge | full | GPIO |
| 36 | P1.00 | AD22 P1.00 | inner | full | GPIO (TRACEDATA0 / SWO) |
| 37 | SWD | AC24 SWDIO | edge | debug | SWDIO |
| 38 | P1.02 | W24 P1.02 | inner | LF | slow GPIO |
| 39 | SWC | AA24 SWDCLK | edge | debug | SWDCLK (Ebyte lists ball "AC24" here, a typo: AC24 is SWDIO, PS v1.1 p.577) |
| 40 | P1.04 | U24 P1.04 | inner | LF | slow GPIO |
| 41 | NF1 | L24 P0.09/NFC1 | edge | LF | avoid (GPIO only after UICR NFCPINS is changed, PS v1.1 p.44) |
| 42 | P1.06 | R24 P1.06 | inner | LF | slow GPIO |
| 43 | NF2 | J24 P0.10/NFC2 | edge | LF | avoid (as pad 41) |

Not brought out (module schematic p.8 marks them "×"): P0.11, P0.14, P0.16,
P0.19, P0.21, P0.23, P0.25, P0.27, P1.01, P1.03, P1.05, P1.07, P1.08, P1.12,
P1.14, P1.15.

Full-drive GPIOs available: edge pads 15 (P0.05), 17 (P1.09), 33 (P0.13),
35 (P0.24); inner pads 12, 14, 16, 18, 20, 22, 28, 30, 32, 34, 36
(P0.26, P0.06, P0.08, P0.04, P0.12, P0.07, P0.15, P0.17, P0.20, P0.22, P1.00).
I²C (2) and QSPI (6) need 8 of these 15.

QSPI: the nRF52840 marks P0.18 (QSPI/CSN), P0.19 (QSPI/SCK), P0.21, P0.22
and P0.23 (QSPI) as the recommended QSPI pins (PS v1.1 p.577–578). On this
module only P0.22 (pad 34) is free: P0.18 is nRESET and P0.19/P0.21/P0.23 are
not brought out. QSPI pins are freely assignable through the PSEL registers
(nRF52840 PS v1.1 p.287), so U7 runs on general full-drive pins (proposal for
Task 2: inner pads 28–36 group P0.15, P0.17, P0.20, P0.22, P1.00 plus one
more); firmware should start with a low QSPI clock and raise it only after
testing (**UNVERIFIED**: no datasheet figure for the maximum QSPI clock on
non-recommended pins).

## U2

- Part: Bosch Sensortec BMI270 (6-axis IMU)
- LCSC: C2836813 (stock 4197, Extended)
- Package: LGA-14, 3.0 × 2.5 mm, 0.5 mm pitch; pads 1–3 and 8–10 are 0.25 × 0.475 mm, pads 4–7 and 11–14 are 0.475 × 0.25 mm (BMI270 DS p.143)
- Height: 0.87 mm max (0.83 nom) (BMI270 DS p.143, p.2)
- Datasheet: https://www.bosch-sensortec.com/media/boschsensortec/downloads/datasheets/bst-bmi270-ds000.pdf (BST-BMI270-DS000-08, rev 1.6, March 2026)
- Supplies: VDD 1.71–3.6 V, VDDIO 1.2–3.6 V; 100 nF at pin 5 and at pin 8 (BMI270 DS p.11, p.136)
- I²C: CSB hard-wired to VDDIO selects I²C; SDO to GND gives address 0x68, to VDDIO 0x69 (BMI270 DS p.123, p.128, p.135)

| Pin | Name | Rev A connection (I²C mode, BMI270 DS p.135) |
|---|---|---|
| 1 | SDO | GND (address 0x68) |
| 2 | ASDx | VDDIO or open; never GND |
| 3 | ASCx | VDDIO or open; never GND |
| 4 | INT1 | IMU_INT1 |
| 5 | VDDIO | V3V0 |
| 6 | GNDIO | GND |
| 7 | GND | GND |
| 8 | VDD | V3V0 |
| 9 | INT2 | not connected (DNC if unused) |
| 10 | OCSB | not connected (or GND only if OIS disabled) |
| 11 | OSDO | not connected (or GND only if OIS disabled) |
| 12 | CSB | V3V0 (VDDIO) |
| 13 | SCx | I2C_SCL |
| 14 | SDx | I2C_SDA |

## U3

- Part: Texas Instruments BQ51013BRHLR (Qi v1.2 receiver, 5 V regulated output)
- LCSC: C55663 (stock 467, Extended); alternative reel size BQ51013BRHLT C2650154
- Package: VQFN-20 (RHL0020A), 3.5 × 4.5 mm, 0.5 mm pitch, exposed pad 2.05 × 3.05 mm (BQ51013B SLUSB62D p.1, p.46)
- Height: 1.0 mm max (BQ51013B SLUSB62D p.46). Exactly at the 1.0 mm back-side limit.
- Datasheet: https://www.ti.com/lit/ds/symlink/bq51013b.pdf (SLUSB62D, Sept. 2020)
- Output: VOUT-REG 4.95–5.04 V at 1 A, 4.96–5.06 V at 10 mA (SLUSB62D p.8)
- Output current limit: IIMAX = KIMAX / RILIM with KIMAX = 262 AΩ; RILIM = R1 + RFOD (SLUSB62D p.8, p.34)
- TS/CTRL: needs an NTC to PGND, or a 10 kΩ resistor to PGND if the receiver's own NTC function is not used; internal 20 kΩ pull-up to a 2.2 V bias, cold threshold 58.7 %, hot 19.6 % of bias (SLUSB62D p.6, p.8)
- CHG: open-drain, active (low) while OUT is enabled → use as QI_PG with a pull-up to V3V0 (SLUSB62D p.5)

Reference values (SLUSB62D p.32–34): C1 (series, coil) and C2 (parallel) from
fS = 100 kHz and fD = 1 MHz with the measured coil Ls/Ls' (Eq. 6, ≥ 25 V);
CBOOT 10 nF 25 V AC1–BOOT1 and AC2–BOOT2; CCLAMP 0.47 µF 25 V AC1–CLAMP1 and
AC2–CLAMP2; CCOMM 22 nF 25 V (47 nF if communication is weak) AC1–COMM1 and
AC2–COMM2; RECT 2 × 10 µF + 0.1 µF 16 V; OUT 10 µF + 0.1 µF; ROS 20 kΩ and
RFOD 196 Ω defaults until FOD calibration (layout two resistors each);
AD tied to PGND when unused, AD-EN floating; EN1/EN2 have internal pull-downs
(both low = wireless power enabled).

| Pin | Name | Rev A connection |
|---|---|---|
| 1, 20 | PGND | GND |
| 2 | AC1 | QI_AC1 (coil via C1) |
| 3 | BOOT1 | 10 nF to AC1 |
| 4 | OUT | VQI_5V |
| 5 | CLAMP1 | 0.47 µF to AC1 |
| 6 | COMM1 | 22 nF to AC1 |
| 7 | CHG | QI_PG (open-drain, pull-up to V3V0) |
| 8 | AD-EN | not connected |
| 9 | AD | GND |
| 10 | EN1 | GND or GPIO (internal pull-down) |
| 11 | EN2 | GND or GPIO (internal pull-down) |
| 12 | ILIM | R1 + RFOD to GND |
| 13 | TS/CTRL | NTC network or 10 kΩ to GND (decision for Task 2) |
| 14 | FOD | ROS to GND |
| 15 | COMM2 | 22 nF to AC2 |
| 16 | CLAMP2 | 0.47 µF to AC2 |
| 17 | BOOT2 | 10 nF to AC2 |
| 18 | RECT | rectifier capacitors |
| 19 | AC2 | QI_AC2 (coil) |
| 21 (EP) | thermal pad | GND (PGND) |

(Pinout: SLUSB62D p.5–6.)

## U4

- Part: Texas Instruments BQ25101YFPR (1-cell Li-ion linear charger, 4.20 V, /CHG output, TS input with JEITA)
- LCSC: C478468 (stock 5331, Extended)
- Package: DSBGA-6 (YFP0006), 0.9 × 1.6 mm, 0.4 mm ball pitch, perimeter balls only; land 0.23 mm (bq2510x SLUSBV8C p.31, p.32)
- Height: 0.5 mm max (SLUSBV8C p.31)
- Datasheet: https://www.ti.com/lit/ds/symlink/bq25100.pdf (SLUSBV8C, Nov. 2014, covers bq25100/bq25101)
- Input: 4.45–6.45 V operating, 30 V abs. max, OVP 6.67 V (SLUSBV8C p.4, p.5)
- Charge current: 10–250 mA, RISET = 135 AΩ / IOUT → 1.35 kΩ for 100 mA. Pre-charge 20 % and termination 10 % of fast charge are fixed on the bq25101 (no PRE-TERM pin) (SLUSBV8C p.3, p.5, p.6)
- Battery drain: 75 nA max into OUT with no input (SLUSBV8C p.5)
- Timers: 30 min pre-charge, 10 h fast charge (SLUSBV8C p.18)
- NTC: designed for a 10 kΩ NTC, β = 3370 (Semitec 103AT-2); no other value possible. Charge stops below 0 °C and above 60 °C; half current 0–10 °C; 4.06 V regulation 45–60 °C (SLUSBV8C p.7, p.17, p.18)
- TS pin traps: TS floating or high enters TTDM ("charger mode", TS monitoring, timers and termination off); TS low disables the IC. **A 250 kΩ resistor from TS to GND keeps the IC out of TTDM when the NTC is missing** (SLUSBV8C p.3). With the NTC unplugged the pin then reads as "too cold" and charging stays off, which is the Review Focus 1 behaviour. 250 kΩ in parallel with the 10 kΩ NTC shifts the reading by about 4 % (≈ 1 °C). It is not a substitute NTC, and no 10 kΩ fixed resistor may be fitted.
- CHG: open-drain, low while charging, high-Z when done or not charging (SLUSBV8C p.3); pull-up to V3V0 → CHG_STAT

| Ball | Name | Rev A connection (SLUSBV8C p.3) |
|---|---|---|
| A1 | OUT | VBAT |
| A2 | IN | VQI_5V (1–10 µF to VSS) |
| B1 | TS | NTC (J7) + 250 kΩ to GND |
| B2 | ISET | 1.35 kΩ to GND (100 mA) |
| C1 | CHG | CHG_STAT (pull-up to V3V0) |
| C2 | VSS | GND |

Spec note: the spec's candidate was the BQ25100 family in 0.4 mm WCSP. JLCPCB Standard
PCBA accepts BGA down to 0.3 mm pitch, and the part is stocked, so no DFN/SOT fallback is
needed. The bq25101 is chosen over the bq25100 because it has the CHG status
output the spec asks for (the bq25100 has PRE-TERM on that ball).

## U5

- Part: Texas Instruments TPS7A0230PDQNR (3.0 V, 200 mA LDO with active discharge)
- LCSC: C2867950 (stock 401, Extended)
- Package: X2SON-4 (DQN0004A), 1.0 × 1.0 mm, with thermal pad (TPS7A02 SBVS277C p.1, p.3, p.39)
- Height: 0.4 mm max (SBVS277C p.39)
- Datasheet: https://www.ti.com/lit/ds/symlink/tps7a02.pdf (SBVS277C, Sept. 2022)
- IQ: 25 nA typ, also in dropout (SBVS277C p.1, p.6). VIN 1.5–6.0 V (SBVS277C p.5)
- Output capacitor ≥ 0.5 µF effective, 1 µF or more recommended; input capacitor close to IN (SBVS277C p.3)
- EN has an internal pull-down, released once EN is driven high and the device has started (SBVS277C p.3): tie EN to IN (VBAT).

| Pin | Name | Rev A connection (SBVS277C p.3) |
|---|---|---|
| 1 | OUT | V3V0 |
| 2 | GND | GND |
| 3 | EN | VBAT |
| 4 | IN | VBAT |
| pad | thermal pad | GND |

## U6

- Part: Texas Instruments TPS3421EGDRYR (dual push-button reset timer)
- LCSC: C2067262 (stock 25601, Extended)
- Package: USON-6 (DRY0006A), 1.0 × 1.45 mm, 0.5 mm pitch (TPS342x SBVS211B p.1, p.26)
- Height: 0.6 mm max (SBVS211B p.25, p.26)
- Datasheet: https://www.ti.com/lit/ds/symlink/tps3421.pdf (SBVS211B, April 2015)
- Function: RST (open-drain, active low) asserts when PB1 and PB2 are both low for tTIMER, then stays low for a fixed tRST and releases even if the buttons are still held (SBVS211B p.1, p.3)
- Timing: TPS3421EG with TS = GND: tTIMER 7.5 s typ (6.0 s min, 9.0 s max); TS = VCC selects 0 s, factory test only. tRST 400 ms typ (320–480 ms) (SBVS211B p.5, p.11)
- **Deviation (accepted by the controller):** the plan asks for a 7–12 s delay; the 6.0 s minimum is below 7 s. Accepted because no TPS342x option combines a longer delay with a fixed reset pulse: TPS3420D (12.5 s) holds RST until a button is released, which breaks the "reset with buttons still held enters the bootloader" gesture (see "Parts not used"). User documentation says "hold LEFT and RIGHT for about 8 s", not 10 s. Also listed in README "Exclusions and deviations".
- Inputs: no internal pull-ups; external pull-ups to VCC are required; VIH 0.7 × VCC, VIL 0.3 × VCC, input current ±50 nA (SBVS211B p.5, p.9)
- Supply: 1.6–6.5 V, 250 nA typ at 3.3 V, 1 µA max to 85 °C at 6.5 V; 0.1 µF at VCC (SBVS211B p.3, p.5)

| Pin | Name | Rev A connection (SBVS211B p.3) |
|---|---|---|
| 1 | RST | NRESET |
| 2 | GND | GND |
| 3 | PB1 | BTN_LEFT |
| 4 | VCC | V3V0 |
| 5 | TS | GND (7.5 s) |
| 6 | PB2 | BTN_RIGHT |

## U7

- Part: Macronix MX25R6435FZNIL0 (64 Mbit = 8 MB QSPI NOR, 1.65–3.6 V, pin 7 = RESET#/SIO3 option)
- LCSC: C2802849 (stock 814, Extended)
- Package: WSON-8 6 × 5 mm, 1.27 mm pitch, exposed pad 3.4 × 4.0 mm (MX25R6435F rev 1.6 p.77, p.80)
- Height: 0.80 mm max (MX25R6435F p.80)
- Datasheet: https://datasheet.lcsc.com/datasheet/pdf/e3048b9e019671e5d30757233423ec8e.pdf (Macronix MX25R6435F, P/N PM2138 rev 1.6, Aug. 2022, LCSC copy)
- Currents: deep power-down 0.007 µA typ, 0.35 µA max; standby 5 µA typ, 24 µA max (MX25R6435F p.66)
- Exposed pad: leave floating or tie to GND, nothing else; no vias or traces under it (MX25R6435F p.80)
- WP#/SIO2 and RESET#/SIO3 have internal pull-ups only while not connected externally (MX25R6435F p.8)
- This is the flash used on Nordic's nRF52840 DK (**UNVERIFIED**, from memory, not used for any decision)

| Pin | Name | Rev A connection (MX25R6435F p.8) |
|---|---|---|
| 1 | CS# | QSPI_CS (pull-up to V3V0, Review Focus 3) |
| 2 | SO/SIO1 | QSPI_IO1 |
| 3 | WP#/SIO2 | QSPI_IO2 |
| 4 | GND | GND |
| 5 | SI/SIO0 | QSPI_IO0 |
| 6 | SCLK | QSPI_CLK |
| 7 | RESET#/SIO3 | QSPI_IO3 |
| 8 | VCC | V3V0 |
| EP | exposed pad | GND or floating |

## Y1

Needed: the module has no 32.768 kHz crystal (see Open questions). Connects to U1 pad 11 (XL1 = P0.00) and pad 13 (XL2 = P0.01) (Ebyte datasheet p.7); keep Y1 and its caps right at those two pads, which are on the short edge opposite the antenna.

- Part: Seiko Epson FC-12M 32.768 kHz, CL 12.5 pF, ±20 ppm, order no. X1A0000610002
- LCSC: C55208 (stock 13816, Extended)
- Package: SMD 2012, 2.05 × 1.2 mm, 2 terminals (#1, #2, no polarity); use the recommended footprint drawn on the datasheet; no copper in the hatched area between the pads (FC-12M datasheet p.1)
- Height: 0.6 mm max (FC-12M datasheet p.1)
- Datasheet: https://jlcpcb.com/api/file/downloadByFileSystemAccessId/8588894242030686208 (Epson "FC-12D / FC-12M" sheet, the copy actually read; JLCPCB links it from C96341, the 9 pF variant). LCSC lists C55208 as 12.5 pF, consistent with the datasheet.
- Crystal: CL 12.5 pF (the only FC-12M value), ESR 90 kΩ max, C0 1.3 pF typ, drive level 0.5 µW max (FC-12M datasheet p.1)
- nRF52840 LFXO limits: CL 12.5 pF max, C0 2 pF, ESR 100 kΩ, drive level 0.5 µW, Cpin 4 pF (nRF52840 PS v1.1 p.97). The crystal meets all of them.
- Load capacitors: **20 pF NP0 (C0G), 0402, one from XL1 to GND and one from XL2 to GND.** Computed from the crystal's specified CL = 12.5 pF (FC-12M datasheet p.1). The crystal sees the two load branches in series: CL = C1'·C2' / (C1' + C2'), with C1' = C1 + Cpin + Cpcb and C2' likewise. With C1 = C2 = C this gives CL = (C + Cpin + Cpcb) / 2, so C = 2·CL − Cpin − Cpcb = 2·12.5 − 4 − 1 = 20 pF. Cpin = 4 pF is the nRF52840 XL1/XL2 input capacitance (nRF52840 PS v1.1 p.97); Cpcb = 1 pF per pin is an assumed trace capacitance for a short layout (not a datasheet value). If Cpcb turns out 0–2 pF, the result is 19–21 pF, so 20 pF stands. The 12 pF caps in the module schematic (Ebyte datasheet p.8) belong to the on-module 32 MHz crystal and do not apply to Y1.

## J1

ZIF connector for the OLED flex. Front side.

- Part: Hirose FH34SRJ-30S-0.5SH(50) (30 pins, 0.5 mm, back-flip, top-and-bottom contact)
- LCSC: C324727 (stock 11123, Extended)
- Package: SMD right-angle, 30 contacts at 0.5 mm, 1.0 mm above board (Hirose FH34SRJ catalogue p.1–3)
- Height: 1.0 mm (Hirose FH34SRJ p.1)
- Datasheet: https://jlcpcb.com/api/file/downloadByFileSystemAccessId/8588894218261024768 (Hirose FH34SRJ series catalogue, 12 pages, copy linked from C324727)
- Accepts FPC 0.3 ± 0.03 mm with gold-plated pads; recommended FPC width for 30 contacts 15.5 mm (Hirose FH34SRJ p.2, p.4). The chosen panel's flex is 0.3 ± 0.03 mm thick and 15.5 ± 0.1 mm wide with 0.30 ± 0.03 mm fingers at 0.5 mm (ER-OLED0.96-1 datasheet p.8): match.
- Top-and-bottom contact, so the panel's "top contact" flex (ER-OLED0.96-1.3W) and its "bottom contact" twin (ER-OLED0.96-1.1W) both fit; the flex fold direction decides which side faces the contacts.
- Connector pin n = OLED flex pin n (one-to-one); panel pinout is in "OLED panel" below.

## J2

Battery connector, back side, outside the battery area.

- Part: JST SH, SM02B-SRSS-TB(LF)(SN) (2 pins, 1.0 mm pitch, side entry)
- LCSC: C160402 (stock 63871, Extended)
- Package: SMD right-angle; land per JST: signal pads 0.6 × 1.55 mm at 1.0 mm pitch, two 1.2 × 1.8 mm retention pads (JST SH catalogue p.1)
- Height: 2.95 mm (JST SH catalogue p.1)
- Datasheet: https://www.jst-mfg.com/product/pdf/eng/eSH.pdf (blocked for automated download; copy read via LCSC: https://datasheet.lcsc.com/datasheet/pdf/40c649e22fa9bda892cfec952005fd51.pdf)
- Rating: 1.0 A (AWG 28), 50 V, −25 to +85 °C (JST SH catalogue p.1)
- Pin 1 = VBAT, pin 2 = GND (board convention, to be printed on the silkscreen). Battery leads on ready-made cells are not standardised; the cell must be ordered with a JST SH 2-pin plug and its polarity checked before plugging in.

## J3

- Part: Tag-Connect TC2030-NL footprint (no part; cable TC2030-CTX-NL is bought separately)
- LCSC: none, footprint only, nothing assembled; excluded from BOM and position file
- Package: TC2030 6-pad footprint with 3 locating holes ("NL" = no-legs version) (**UNVERIFIED** dimensions: the TC2030-IDC-NL footprint drawing was not obtained; use KiCad's `Connector:Tag-Connect_TC2030-IDC-NL_2x03_P1.27mm_Vertical` and check it against Tag-Connect's drawing before ordering)
- Height: 0 mm (pads only)
- Datasheet: https://www.tag-connect.com/wp-content/uploads/bsk-pdf-manager/TC2030-CTX_1.pdf (TC2030-CTX cable pinout)

| Pad | Signal (TC2030-CTX p.1) | Net |
|---|---|---|
| 1 | VCC | V3V0 (target reference) |
| 2 | SWDIO | SWDIO |
| 3 | nRESET | NRESET |
| 4 | SWCLK | SWDCLK |
| 5 | GND | GND |
| 6 | SWO | not connected (or a spare GPIO) |

## J4, J5, J6, J7

Wire pads, back side, no part.

- J4: Qi coil (QI_AC1, QI_AC2); J5: motor (VBAT, MOTOR_N); J6: piezo (PIEZO_PWM side, GND); J7: NTC (NTC, GND)
- Part: none (solder pads for wires)
- LCSC: none, excluded from BOM and position file
- Package: 2 SMD pads each, at least 2 × 3 mm per pad (Global Constraints)
- Height: 0 mm on the board; solder joint plus wire ≈ 1 mm (estimate, not from a datasheet)
- The joint is at the 1.0 mm back-side limit, so every wire must leave its pad along the board plane (pads oriented so the wire runs flat to the board edge or to its part), never bent up towards the battery.
- Datasheet: n/a

## TP1–TP5

- TP1 `VBAT`, TP2 `VQI_5V`, TP3 `V3V0`, TP4 `I2C_SDA`, TP5 `I2C_SCL`; back side
- Part: none (bare SMD test pads, e.g. 1.0–1.5 mm round)
- LCSC: none, excluded from BOM
- Height: 0 mm
- Datasheet: n/a

## SW1

Same part for SW1 (LEFT), SW2 (MID), SW3 (RIGHT). Front side.

- Part: Alps Alpine SKRAALE010 (6.2 mm square, top push, IP67 equivalent)
- LCSC: C84365 (stock 9465, Extended)
- Package: SMD 4 terminals, body 6.2 × 6.2 mm, 6.8 mm over terminals; land pattern 4 pads at 8.5 mm × 5 mm outer, 3 mm × 3 mm inner spacing (SKRAALE010 sheet p.2, p.3)
- Height: 3.4 mm to top of stem, body 2.5 mm, stem Ø 2.9 mm (SKRAALE010 sheet p.2)
- Datasheet: https://jlcpcb.com/api/file/downloadByFileSystemAccessId/8588907224005951488 (print of Alps' SKRAALE010 product page, 2017-06-19, 5 pages)
- Operating force 3.92 N; travel 0.35 mm; IP67 equivalent; 100 000 cycles; 50 mA 12 V DC max (SKRAALE010 sheet p.1). Within the spec's 3.5–5 N window.
- Contacts: terminals 1–2 are one side, 3–4 the other (SKRAALE010 sheet p.3). Wiring: 1/2 to the button net, 3/4 to GND.

## SW2, SW3

Same part as SW1 (Alps SKRAALE010, C84365), see SW1.

## D1

Status LED, front side next to the display.

- Part: Hubei KENTO KT-0603R (red, 615–630 nm)
- LCSC: C2286 (Basic part, stock 7 858 146)
- Package: 0603 (1.6 × 0.8 mm) (KT-0603R datasheet p.2)
- Height: 0.6 mm (KT-0603R datasheet p.2)
- Datasheet: https://jlcpcb.com/api/file/downloadByFileSystemAccessId/8763907065070653440
- VF 1.8–2.4 V at 20 mA; IF 25 mA DC max (KT-0603R datasheet p.3); reverse voltage must stay ≤ 5 V (p.10). Polarity mark: see datasheet drawing (p.2); check at footprint stage.

## D2

Motor flyback diode, back side.

- Part: Nexperia PMEG3002AEL,315 (Schottky, 30 V, 0.2 A)
- LCSC: C478015 (stock 47817, Extended)
- Package: SOD882 (DFN1006-2), 1.0 × 0.6 mm (PMEG3002AEL datasheet p.5)
- Height: 0.50 mm max (PMEG3002AEL datasheet p.5)
- Datasheet: https://assets.nexperia.com/documents/data-sheet/PMEG3002AEL.pdf (blocked for automated download; copy read via https://jlcpcb.com/api/file/downloadByFileSystemAccessId/8590226850623754240)
- IF 0.2 A, VR 30 V, IR 10 µA typ at 30 V; pin 1 cathode (marking bar), pin 2 anode (PMEG3002AEL datasheet p.1–3)
- Connection: cathode to VBAT, anode to MOTOR_N. With the FET off both ends sit at VBAT, so no leakage path in sleep.

## Q1

Motor low-side switch, back side.

- Part: Nexperia PMZB290UNE2YL (N-channel, 20 V, 1.2 A)
- LCSC: C547294 (stock 19980, Extended)
- Package: DFN1006B-3 (SOT883B), 1.0 × 0.6 mm (PMZB290UNE2 datasheet p.2, p.11)
- Height: 0.50 mm max (PMZB290UNE2 datasheet p.11)
- Datasheet: https://assets.nexperia.com/documents/data-sheet/PMZB290UNE2.pdf (copy read via https://jlcpcb.com/api/file/downloadByFileSystemAccessId/8588914489488257024)
- VGSth 0.45–0.95 V; RDSon 360 mΩ typ / 480 mΩ max at VGS 2.5 V; IDSS 1 µA max at 20 V; ESD > 2 kV (PMZB290UNE2 datasheet p.1, p.6). Fully on from a 3.0 V GPIO.

| Pin | Name (PMZB290UNE2 p.2) | Net |
|---|---|---|
| 1 | G | MOTOR_EN (series R and pull-down later) |
| 2 | S | GND |
| 3 | D | MOTOR_N |

## Q2

Battery-sense high-side switch, back side.

- Part: Nexperia PMZB1200UPEYL (P-channel, −30 V, −410 mA)
- LCSC: C547290 (stock 8386, Extended)
- Package: DFN1006B-3 (SOT883B), 1.0 × 0.6 mm (PMZB1200UPE datasheet p.2, p.10)
- Height: 0.50 mm max (PMZB1200UPE datasheet p.10)
- Datasheet: https://assets.nexperia.com/documents/data-sheet/PMZB1200UPE.pdf (copy read via https://jlcpcb.com/api/file/downloadByFileSystemAccessId/8588913558852161536)
- VGSth −0.45 to −0.95 V; RDSon 2.3 Ω max at VGS −2.5 V; IDSS −1 µA max at −30 V (PMZB1200UPE datasheet p.6)

| Pin | Name (PMZB1200UPE p.2) | Net |
|---|---|---|
| 1 | G | gate node: pull-up to VBAT, pulled low by Q3 |
| 2 | S | VBAT |
| 3 | D | top of the divider (VBAT_SENSE via R_top) |

Recommended arrangement (decision of this task): a P-FET cannot be driven
directly from a 3.0 V GPIO, because with VBAT at 4.2 V a "high" GPIO still
leaves VGS ≈ −1.2 V, beyond the −0.95 V max threshold, and the FET stays
partly on. A low-side N-FET under the divider is rejected because the ADC tap
would then sit at VBAT (up to 4.2 V, above VDD + 0.3 V) while the switch is off.
So: VBAT → Q2 source; Q2 drain → R_top → VBAT_SENSE (ADC) → R_bottom → GND;
Q2 gate → ~1 MΩ to VBAT and → Q3 drain; Q3 source → GND; Q3 gate ←
VBAT_SENSE_EN (GPIO) with a pull-down so the default is off. Off: no divider
current and no gate current; leakage limited to the two IDSS values (≤ 1 µA
each at 20–30 V rating, far less at 4.2 V). The body diode of Q2 (drain →
source) is reverse-biased in this orientation.

## Q3

Gate driver for Q2, back side. Same part as Q1.

- Part: Nexperia PMZB290UNE2YL (N-channel)
- LCSC: C547294 (stock 19980, Extended)
- Package: DFN1006B-3 (SOT883B)
- Height: 0.50 mm max (PMZB290UNE2 datasheet p.11)
- Datasheet: https://assets.nexperia.com/documents/data-sheet/PMZB290UNE2.pdf
- Pins: 1 G = VBAT_SENSE_EN, 2 S = GND, 3 D = Q2 gate node (PMZB290UNE2 datasheet p.2)

## U8

OLED VBAT load switch (controller ruling: panel VBAT pin fed from VBAT through a switch on new net `OLED_PWR_EN`). Back side.

- Part: Texas Instruments TPS22916CYFPR (1–5.5 V, 2 A, 60 mΩ load switch; "C" = slow turn-on, quick output discharge, active-high ON) (TPS22916 SLVSDO5F p.1)
- LCSC: C2680319 (stock 595, Extended)
- Package: DSBGA-4 (YFP0004), 0.78 × 0.78 mm, 0.4 mm ball pitch (SLVSDO5F p.1, p.24); needs Standard PCBA like U4
- Height: 0.5 mm max (SLVSDO5F p.24)
- Datasheet: https://www.ti.com/lit/ds/symlink/tps22916.pdf (SLVSDO5F, Dec. 2021)
- Off-state leakage: ISD,VIN 10 nA typ, 100 nA max (−40 to +85 °C, TPS22916B/C/CN, disabled, VOUT = GND) (SLVSDO5F p.5)
- On: IQ 0.5 µA typ / 1.0 µA max; RON 70 mΩ typ / 90 mΩ max at VIN 3.6 V, 25 °C (SLVSDO5F p.5)
- ON pin: VIH ≥ 1.0 V, VIL ≤ 0.35 V (a 3.0 V GPIO drives it directly, no driver transistor); smart pull-down 750 kΩ typ while ON is low, disconnected once ON is driven high, ON leakage ±10 nA (SLVSDO5F p.1, p.4, p.5). The switch therefore stays off while U1 is in reset or its GPIO is floating, and no external pull-down is needed.
- Quick output discharge 150 Ω when disabled; reverse-current blocking when enabled (SLVSDO5F p.1, p.5)
- Why not discrete P-FET + N-FET: datasheet-specified off leakage at the operating voltage (100 nA max) and one part instead of two; Q4/Q5 are not used.

| Ball | Name (SLVSDO5F p.3) | Net |
|---|---|---|
| A1 | VOUT | OLED_VBAT (J1 pin 6) |
| A2 | VIN | VBAT |
| B1 | GND | GND |
| B2 | ON | OLED_PWR_EN (GPIO of U1) |

## Constraints for later tasks

Decisions recorded from the Task 1 review (controller rulings). Later tasks must follow them.

1. **U6 reset delay (deviation, accepted).** TPS3421EG tTIMER is 6.0 / 7.5 / 9.0 s min/typ/max, below the plan's 7 s minimum. Accepted; documentation says "about 8 s", not 10 s. See U6 and README.
2. **OLED supply.** The panel's VBAT pin (J1 pin 6) is fed from VBAT through U8, controlled by net `OLED_PWR_EN` from a full-drive GPIO of U1. Switch off = no charge-pump supply, removing the panel's VBAT/VCC sleep current (ICC,SLEEP up to 5 µA max, ER-OLED0.96-1 datasheet p.14). Note: the panel's logic supply VDD (J1 pin 9) stays on V3V0 per this ruling, so the VDD sleep current (IDD,SLEEP 1 µA typ, 5 µA max, same page) remains unless the panel is also put to sleep or VDD is switched too. The ruling says "switch off = panel fully unpowered"; strictly that needs VDD switched as well, which this ruling does not provide: flagged for the controller. If VDD is ever switched, I²C pull-ups to V3V0 would back-feed an unpowered panel through its I/O pins.
3. **OLED below 3.5 V.** The panel's DC/DC needs VBAT 3.5–4.2 V (ER-OLED0.96-1 datasheet p.14), the cell runs down to about 3.0 V. Hardware unchanged; firmware treats 3.5 V battery voltage as the low-battery threshold for the display (display off below it).
4. **U7 flash deep power-down.** Standby current is 5 µA typ / 24 µA max, deep power-down 0.007 µA typ / 0.35 µA max (MX25R6435F p.66). Firmware must send the deep-power-down command (B9h, MX25R6435F p.52) before entering system-off, otherwise the 15 µA sleep target cannot be met. If U7 is unpopulated nothing changes (QSPI_CS pull-up still fitted).
5. **U3 TS/CTRL:** 10 kΩ to GND, no second NTC (SLUSB62D p.6 sanctions this when the receiver's NTC function is not used).
6. **U4 TS:** the 250 kΩ from TS to GND is required (SLUSBV8C p.3), so a missing NTC reads "too cold" and blocks charging. No 10 kΩ fixed resistor on TS.
7. **nRESET bring-up.** P0.18 (U1 pad 26) only acts as nRESET after UICR PSELRESET[0] and [1] are both programmed with the pin (nRF52840 PS v1.1 p.45, p.69). The first SWD flash (bootloader) must write them; until then neither the two-button reset (U6) nor the Tag-Connect nRESET pad resets the chip.
8. **Y1 load capacitors:** 20 pF NP0 each, computed in the Y1 section from CL = 12.5 pF.
9. **U1 is the Ebyte E73-2G4M08S1C** (C356849, 1178 in JLCPCB stock on 2026-12-29, "Standard Only"), chosen by the user on 2026-12-29. The Raytac MDBT50Q-1MV2 is rejected (see "Parts not used").
10. **J4–J7 wires** must leave along the board plane (joint at the 1.0 mm back-side limit).
11. **Board thickness:** `swim-pacer-rev-a.kicad_pcb` as created says `(thickness 1.6)`; the layout task must set it to 0.8 mm.
12. **Sleep budget (typical / worst-case max, from the datasheets above):** U1 system-off 0.4 µA typ (chip figure; module extras UNVERIFIED); U5 IQ 25 nA typ; U6 0.25 µA typ (1 µA max at 6.5 V); U7 DPD 0.007 / 0.35 µA; U8 off 0.01 / 0.1 µA; U4 battery drain 75 nA max; OLED VDD 1 / 5 µA; BMI270 suspend current not yet recorded (Task 3/4 to add). The typical total stays well below 15 µA; the worst case depends on the OLED VDD and the IMU.
13. **U1 footprint (Task 3).** Custom footprint, no KiCad library part (KiCad 10 ships only `RF_Module:E73-2G4M04S`, a different module). Draw it from the Ebyte drawing (datasheet p.6) **as seen from the top, i.e. mirrored from the right-hand underside drawing**. Include all 43 pads, the 15 under-body pads (0.8 × 0.8 mm) included; check pad 1 against the top view before ordering. On the 2-layer board the under-body pads are reached by vias to the bottom layer, following Ebyte's advice to keep the top layer under the module a grounded pour (datasheet p.9); no vias, traces or copper in the antenna strip.
14. **U1 antenna (Task 3).** Antenna end = short end opposite pads 11–25. Place it at a board edge, pointing away from the Qi coil and the battery, with no copper on any layer under the antenna strip (see U1). The datasheet gives no keep-out dimensions.
15. **U1 power pins (Task 2).** VDD (pad 19) and VDDH (pad 23) both to V3V0; DCCH (pad 25) not connected; VBUS (pad 27) to GND; D− (29), D+ (31) not connected (nRF52840 PS v1.1 p.595, configuration 6). Add the usual bulk/decoupling at pads 19/23 (the module already has 4.7 µF + 100 nF inside, Ebyte datasheet p.8). Firmware: REG1 DC/DC may be enabled (LC filter on module), REG0 DC/DC (DCDCEN0) never.
16. **U1 pin choice (Task 2).** I²C, QSPI and PWM only on full-drive pins (U1 table); buttons, charger status, Qi power-good, OLED_PWR_EN and VBAT_SENSE may use the LF pins. SWDIO = pad 37, SWDCLK = pad 39, NRESET = pad 26, all castellated edge pads, so J3 routes without under-body vias. Do not use pads 41/43 (NFC) unless UICR NFCPINS is changed.
17. **U1 height (enclosure).** The module is 3.0 ± 0.1 mm tall on the front (Ebyte datasheet p.6), 0.95 mm more than the Raytac module the spec's first sketch assumed; it is the tallest front part after the buttons (3.4 mm) and must clear the lid.

## Off-board parts (bought separately)

These are not assembled by JLCPCB; the board must match them electrically and mechanically.

### OLED panel

- Part: EastRising ER-OLED0.96-1.3W (0.96", 128 × 64, white, SSD1306, connector-type FPC, top contact); bottom-contact twin ER-OLED0.96-1.1W (ER-OLED0.96-1 datasheet p.2)
- Source: buydisplay.com; not stocked by LCSC
- Datasheet: https://www.buydisplay.com/download/manual/ER-OLED0.96-1_Series_Datasheet.pdf (rev 3.0, Nov. 2020)
- Panel 26.70 × 19.26 × 1.45 mm (drawing for the connector version: 1.4 ± 0.1 mm), active area 21.744 × 10.864 mm; flex 30 pins, 0.5 mm pitch, 0.3 ± 0.03 mm thick with 4.5 mm stiffener, 15.5 mm wide (ER-OLED0.96-1 datasheet p.5, p.8)
- Supplies: VDD 1.65–3.3 V (logic); with the internal charge pump VBAT 3.5–4.2 V (VCC generated 7.25 V); VIH ≥ 0.8 × VDD (ER-OLED0.96-1 datasheet p.14)
- Currents: VBAT 25.6 mA typ / 32 mA max in operation (internal DC/DC); sleep IDD 1 µA typ / 5 µA max and ICC 1 µA typ / 5 µA max (ER-OLED0.96-1 datasheet p.14)
- I²C selection: BS0 = 0, BS1 = 1, BS2 = 0; D0 = SCL, D1 and D2 tied together = SDA; D/C# = SA0 (I²C address bit) (ER-OLED0.96-1 datasheet p.9, p.10)
- External parts with the internal DC/DC (ER-OLED0.96-1 datasheet p.12): C1, C2, C5, C6 = 1 µF; C3 = 2.2 µF; C4 = 4.7 µF X7R; R1 (IREF) = 390 kΩ, IREF ≤ 12.5 µA. From the block diagram: C6 C2P–C2N, C5 C1P–C1N, C2 on VBAT, C1 on VDD, C3 on VCOMH, C4 on VCC (the diagram is low-resolution; this mapping follows the drawing and the usual SSD1306 circuit, confirm against the SSD1306 datasheet in the schematic task).

Flex pinout (ER-OLED0.96-1 datasheet p.8; = J1 pin):

| Pin | Name | Rev A connection |
|---|---|---|
| 1 | N.C. (GND) | GND (support pin, must be grounded, p.10) |
| 2 | C2P | charge-pump cap to C2N |
| 3 | C2N | charge-pump cap to C2P |
| 4 | C1P | charge-pump cap to C1N |
| 5 | C1N | charge-pump cap to C1P |
| 6 | VBAT | VBAT (charge pump input) |
| 7 | N.C. | not connected |
| 8 | VSS | GND |
| 9 | VDD | V3V0 |
| 10 | BS0 | GND |
| 11 | BS1 | V3V0 |
| 12 | BS2 | GND |
| 13 | CS# | GND |
| 14 | RES# | GPIO or RC reset (decision for Task 4) |
| 15 | D/C# | GND (SA0 = 0) |
| 16 | R/W# | GND |
| 17 | E/RD# | GND ("must be connected to VSS" in serial/I²C mode: stated for the same SSD13xx pin in the Wisevision X096 spec p.6; the ER datasheet p.10 does not say it) |
| 18 | D0 | I2C_SCL |
| 19 | D1 | I2C_SDA |
| 20 | D2 | I2C_SDA (tied to D1) |
| 21–25 | D3–D7 | GND (**UNVERIFIED** recommendation; the ER datasheet does not state the unused-pin treatment, check the SSD1306 datasheet) |
| 26 | IREF | 390 kΩ to GND |
| 27 | VCOMH | 2.2 µF to GND |
| 28 | VCC | 4.7 µF X7R to GND |
| 29 | VLSS | GND |
| 30 | N.C. (GND) | GND |

The LCSC-stocked Wisevision X096-2864KSWPG01-H30 (C18723026) was rejected: its
flex is 0.7 mm pitch, 0.1 mm thick, made for soldering, and its controller is
the SSD1315 (Wisevision X096 spec p.5).

### Qi receiver coil

Final choice by bench test (spec, Risks). Inductance values for the tuning capacitors:

| Candidate | Size | Ls (free space) | Ls' (on fixture) | DCR | Source |
|---|---|---|---|---|---|
| TDK WR222230-26M8-G (LCSC C3606555, stock 78) | Ø 22.0 mm, 0.87 mm max thick, flexible sheet with ferrite | 27.0 µH (100 kHz, 1 Vrms) | not given | 1.1 Ω max | TDK WR222230-26M8-G sheet p.2 (rated 2 W max, reference IC bq51003) |
| NuCurrent NC-01-R37L02O-25250R53 | Ø 25 mm | 10.9 µH | 14.1 µH (with battery behind) | not given | BQ51013B SLUSB62D p.33 (TI's recommended RX coils) |

Tuning (SLUSB62D p.32): C1 = 1 / ((2π · 100 kHz)² · Ls'), C2 =
1 / ((2π · 1 MHz)² · Ls − 1/C1); quality factor Q = 2π · 1 MHz · Ls / R must be > 77.
Ls' must be measured in the final stack (ferrite sheet, battery). For the TDK
coil Q ≈ 2π · 1 MHz · 27 µH / 1.1 Ω ≈ 154. Pads and capacitor footprints must
cover C1 from roughly 90 nF (27 µH coil) to about 180 nF (14 µH coil); use
three parallel 0603/0805 footprints for C1 and two for C2, all ≥ 25 V.
No 20 mm candidate with a datasheet was found; the smallest verified coil is 22 mm.

### NTC

- 10 kΩ at 25 °C, β = 3370 (Semitec 103AT-2 or Mitsubishi TH05-3H103F); the bq25101 cannot use any other value (bq2510x SLUSBV8C p.18). Wired to J7, taped to the cell.
- Many protected LiPo cells with a third wire use a 10 kΩ β ≈ 3380/3435 NTC; a β mismatch of that size shifts the thresholds by a few °C (estimate, not datasheet-checked).

### Battery connector type

- JST SH 1.0 mm, 2-pin housing SHR-02V-S(-B) with SSH-003T-P0.2 contacts on the cell leads, AWG 32–28 (JST SH catalogue p.1). Order the 150–250 mAh protected cell with this plug, or fit it.

## Parts not used (checked and rejected)

- XC6206 / TLV755 / TPS7A02 in SOT-23-5: too tall for the back side (SOT-23 class bodies exceed 1.0 mm); not datasheet-checked because rejected on package class alone.
- BQ25100 (bq2510x without CHG output) and BQ25100A/H (other float voltages): see U4.
- Raytac MDBT50Q-1MV2 (C5118826) as U1: not in JLCPCB stock on 2026-12-29 (pre-order or consignment needed); replaced by the Ebyte E73-2G4M08S1C by the user's decision.
- TPS3420: holds RST until a button is released, which defeats "reset with buttons still held enters the bootloader"; TPS3421 gives a fixed 400 ms pulse (SBVS211B p.1).
