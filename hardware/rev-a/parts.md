# Swim Pacer Rev A: verified part facts

Source of truth for pin numbers, packages, heights and LCSC numbers used by the
schematic and layout tasks. Every fact carries its source as
`(<datasheet>, p.<page>)`; page numbers are PDF page numbers of the document
named in the section's `Datasheet:` line. Facts that could not be checked
against a datasheet are marked **UNVERIFIED**.

Stock figures are from the JLCPCB in-stock catalogue snapshot of 2026-12-29
(kicad-mcp JLCPCB database, source "cdfer"). Five boards are needed, ordered as two
panels of four = eight boards (README, "Order settings"); that needs only
single-digit quantities per part.

Assembly service: the board must be ordered as **JLCPCB Standard PCBA**.
Economic PCBA allows BGA pitch down to 0.5 mm only; Standard allows 0.3 mm,
which U4 (0.4 mm DSBGA) needs, and JLCPCB lists U1 as "Standard Only"
(jlcpcb.com/capabilities/pcb-assembly-capabilities and the C5118826 part page,
read 2026-12-29).

## Open questions answered

- LF crystal on module: no. The module contains the 32 MHz crystal and the REG1 DC/DC inductor only; the 32.768 kHz crystal is external on P0.00/XL1 and P0.01/XL2, so Y1 is fitted (Raytac MDBT50Q spec Ver. L, p.17 and p.35).
- DC/DC inductors on module: REG1 (DCC, 1.3 V core) inductor yes; REG0 (DCCH, high-voltage stage) inductor no, it is the external "L4 10 µH" of the reference circuit and is only needed in high-voltage mode with REG0 DC/DC (Raytac spec p.35, p.46). Rev A runs in normal-voltage mode (3.0 V on VDD and VDDH tied, DCCH open), so no inductor is fitted (Raytac spec p.40; nRF52840 PS v1.1 p.61).
- U4 charge current range: 10 mA to 250 mA, set by RISET = KISET / IOUT with KISET = 135 AΩ typ, so 100 mA needs RISET = 1.35 kΩ (bq2510x SLUSBV8C p.5, p.6).
- U3 package pitch: 0.5 mm (VQFN-20 RHL, 3.5 × 4.5 mm, 1 mm max height) (BQ51013B SLUSB62D p.46).
- J1 pin count and pitch: 30 pins, 0.5 mm pitch, FPC 0.3 ± 0.03 mm thick with stiffener (ER-OLED0.96-1 datasheet p.8; Hirose FH34SRJ p.2).
- SW1 actuation force: 3.92 N (Alps SKRAALE010 product sheet p.1).

## U1

Raytac nRF52840 module with chip antenna. Front side.

- Part: Raytac MDBT50Q-1MV2 (order code MD-240A3-007R tape & reel) (Raytac spec p.22)
- LCSC: C5118826. Not in JLCPCB stock as of 2026-12-29; pre-order or consign (mark `consigned` in the BOM if the pre-order fails). JLCPCB: "Extended", "Standard Only".
- Decided 2026-12-29: U1 stays the MDBT50Q-1MV2. The Ebyte E73-2G4M08S1C (C356849, in stock) was evaluated and rejected: KiCad ships no footprint for it and its datasheet has no land pattern for the 15 under-body pads, and it is 3.0 mm tall against 2.05 mm.
- Package: SMD-61P, 10.5 × 15.5 mm, 61 pads 0.6 × 0.4 mm (Raytac spec p.7, p.10)
- Height: 2.05 mm nominal, 2.25 mm max (+0.20) (Raytac spec p.7)
- Datasheet: https://www.raytac.com/download/index.php?index_id=43 (Raytac "MDBT50Q-1MV2 / MDBT50Q-P1MV2 Approval Sheet", Version L, 2023-05-24)
- Supply: 1.7–5.5 V; System OFF 0.4 µA at 3 V without RAM retention (Raytac spec p.6; nRF52840 PS v1.1 p.56)
- RF keep-out: no ground or copper on any layer in a 3.8 mm band across the antenna end (module top edge), as wide as possible; plus a top-layer no-ground area 1.6 × 1.2 mm whose left edge is 2.95 mm from the module's left edge, just below the band. Place at a board edge (Raytac spec p.11, p.12).
- Pad coordinates (top view, origin bottom-left of module, mm) are on Raytac spec p.10; the footprint task must take them from there.
- KiCad (Task 3): symbol `RF_Module:MDBT50Q-1MV2` (61 pins; every pin number and name checked against the pin table, Raytac spec p.14–17) and footprint `RF_Module:Raytac_MDBT50Q` (61 pads 0.6 × 0.4 mm, `attr smd`, antenna keep-out zones included). All 61 pad centres checked against Raytac spec p.10: footprint (x, y) = Raytac (x − 5.25, 7.75 − y), e.g. pad 1 (0.6, 11.5) → (−4.65, −3.75), pad 33 (10.05, 0.6) → (4.8, 7.15), pad 61 (7.25, 7.2) → (2.0, 0.55). The p.10 land drawing is in the -1MV2 (chip antenna) approval sheet, so the footprint is the -1MV2 land.
- **Not blank on delivery:** "Module is pre-programmed with Raytac testing code" (Raytac spec p.35). What that code does with the pins is not documented, and the board's pull-downs only hold floating pins, not driven ones. Until the project's own bootloader is flashed, the board gets only its supply (no motor, piezo, OLED panel or coil); the first SWD action is a full chip erase ("recover", CTRL-AP ERASEALL, nRF52840 PS v1.1 p.25), then bootloader and UICR PSELRESET (constraint 7; README, "Bring-up order").
- Supply pins (Task 3, Raytac spec p.40 "Reg0 DC/DC and LDO mode disabled" and p.46 "USB disabled"): VDD (28) and VDDH (30) tied to V3V0 with one 10 µF at VDD (C11 of the reference circuit); DCCH (31) not connected; VBUS (32) tied to GND as drawn on p.46; D− (34) and D+ (35) not connected ("leave D+ & D− as NC", p.46).

Pin table (Raytac spec p.14–17, p.7 for positions):

| Pin | Name | Use on Rev A |
|---|---|---|
| 1, 2, 15, 33, 55 | GND | GND |
| 28 | VDD | V3V0 |
| 30 | VDDH | V3V0 (tied to VDD: normal-voltage mode, Raytac spec p.40) |
| 31 | DCCH | not connected (no REG0 DC/DC) |
| 32 | VBUS | GND, as the "USB disabled" circuit draws it (Raytac spec p.46); drawn so in Task 3 |
| 34, 35 | D−, D+ | not connected (USB disabled, Raytac spec p.46) |
| 17 | P0.00 / XL1 | XL1 (Y1) |
| 18 | P0.01 / XL2 | XL2 (Y1) |
| 40 | P0.18 / nRESET | NRESET (pin reset only after UICR PSELRESET[0..1] are written; nRF52840 PS v1.1 p.45, p.69) |
| 51 | SWDIO | SWDIO |
| 53 | SWDCLK | SWDCLK |
| 52, 54 | P0.09/NFC1, P0.10/NFC2 | NFC pins; usable as GPIO only after UICR NFCPINS is changed (nRF52840 PS v1.1 p.44); avoid |
| 42 | P0.19 | recommended QSPI SCK (Raytac spec p.16) |
| 43, 45, 46, 47 | P0.21, P0.23, P0.22, P1.00 | recommended QSPI data (Raytac spec p.16) |
| 41, 44 | P0.17, P0.20 | full-drive GPIO next to the QSPI group; proposed QSPI_CS = P0.17 because the recommended CSN pin P0.18 is used as nRESET |
| 9–14 | P0.03/AIN1, P0.29/AIN5, P0.02/AIN0, P0.31/AIN7, P0.28/AIN4, P0.30/AIN6 | analog-capable, "standard drive, low frequency I/O only" (≤ 10 kHz); use for VBAT_SENSE, buttons, status inputs |
| 20, 21 | P0.04/AIN2, P0.05/AIN3 | analog-capable full GPIO |
| 3–8, 50, 56–61 | P1.10–P1.15, P1.02, P1.04, P1.06, P1.07, P1.05, P1.03, P1.01 | "standard drive, low frequency I/O only" (≤ 10 kHz). Not for I²C, SPI, PWM (Raytac spec p.17) |
| 16, 19, 22–27, 29, 36–39, 48, 49 | P0.27, P0.26, P0.06, P0.07, P0.08, P1.08, P1.09, P0.11, P0.12, P0.14, P0.13, P0.16, P0.15, P0.24, P0.25 | full GPIO (I²C, PWM allowed) |

QSPI pins are freely assignable through PSEL registers (nRF52840 PS v1.1 p.287); the Raytac
"recommended usage" pins are the ones to prefer for 32 MHz signal integrity.

## U2

- Part: Bosch Sensortec BMI270 (6-axis IMU)
- LCSC: C2836813 (stock 4197, Extended)
- Package: LGA-14, 3.0 × 2.5 mm, 0.5 mm pitch; Bosch landing pattern: pads 1–4 and 8–11 are 0.475 (x) × 0.25 mm, pads 5–7 and 12–14 are 0.25 × 0.475 mm (BMI270 DS p.145; corrected in Task 4)
- Footprint: stock `Package_LGA:Bosch_LGA-14_3x2.5mm_P0.5mm` (attr smd). Checked in Task 4 against the p.145 landing pattern (top view, pad 1 top left): positions, numbering and inner pad edges match (0.925 mm for the side pads, 0.675 mm for the top/bottom pads); the stock pads are 0.675 mm long instead of 0.475 mm, i.e. each extends 0.2 mm further outward than Bosch's pad. Accepted (more toe fillet, no change to the inner gaps).
- Symbol: project `swim-pacer:BMI270`, same pin layout as the stock `Sensor_Motion:BMI160` (identical pinout, BMI270 DS p.135) with SDO typed as input (address strap), so tying it to GND raises no ERC pin conflict. ASCx (auxiliary I²C clock, pin 3) is typed bidirectional, because in auxiliary mode the BMI270 drives it and can also read it; it is unused here.
- Sleep: accelerometer and gyroscope suspended, IDD 3.5 µA typ at VDD 1.8 V (BMI270 DS p.11). No figure at 3.0 V is given; treat 3.5 µA as an estimate.
- Height: 0.87 mm max (0.83 nom) (BMI270 DS p.143, p.2)
- Datasheet: https://www.bosch-sensortec.com/media/boschsensortec/downloads/datasheets/bst-bmi270-ds000.pdf (BST-BMI270-DS000-08, rev 1.6, March 2026)
- Supplies: VDD 1.71–3.6 V, VDDIO 1.2–3.6 V; 100 nF at pin 5 and at pin 8 (BMI270 DS p.11, p.136)
- I²C: CSB hard-wired to VDDIO selects I²C; SDO to GND gives address 0x68, to VDDIO 0x69 (BMI270 DS p.123, p.128, p.135). Rev A: SDO = GND, address **0x68**; the OLED is at 0x3C, no clash.
- Connection diagram "I²C, no auxiliary sensor": BMI270 DS p.137 (drawn as below: ASDx/ASCx open, OCSB/OSDO/INT2 open with no-connect flags).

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

Values drawn in Task 2 (power sheet, all JLCPCB Basic, 0402 unless noted):
R1 510 Ω (C25123) from ILIM to the FOD node, RFOD = R2 200 Ω (C25087) from the
FOD node to GND, so RILIM = 710 Ω and IIMAX = 262 AΩ / 710 Ω ≈ 0.37 A
(SLUSB62D p.34). 200 Ω is the nearest Basic value to the 196 Ω default. ROS =
R4 20 kΩ (C25765) from RECT to the FOD node. R3 (parallel to R2) and R5
(parallel to R4) are DNP calibration positions. TS/CTRL: R6 10 kΩ to GND. CHG
pull-up: R7 100 kΩ to V3V0. Capacitors: CBOOT 10 nF (C15195), CCLAMP 470 nF
0603 (C1623), CCOMM 22 nF (C1532), RECT 2 × 10 µF 0603 (C96446) + 100 nF
(C307331), OUT 10 µF 0603 + 100 nF (C1525). The 10 µF parts are 0603 (0.8 mm),
not 0805, because of the 1.0 mm back-side height limit. Tuning capacitors: see
"Qi receiver coil" below.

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
| 12 | ILIM | R1 to the FOD node, RFOD from the FOD node to GND (RILIM = R1 + RFOD, SLUSB62D p.30, p.34) |
| 13 | TS/CTRL | NTC network or 10 kΩ to GND (decision for Task 2) |
| 14 | FOD | node between R1 and RFOD; ROS from RECT to this node (SLUSB62D p.30, Figure 9-1). Correction: an earlier version of this table said "ROS to GND", which contradicts Figure 9-1 |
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
- TS pin traps: TS floating or high enters TTDM ("charger mode", TS monitoring, timers and termination off); TS low disables the IC. **A 250 kΩ resistor from TS to GND keeps the IC out of TTDM when the NTC is missing** (SLUSBV8C p.3). With the NTC unplugged the pin then reads as "too cold" and charging stays off, which is the Review Focus 1 behaviour. Effect on the thresholds (β = 3370 NTC; the parallel resistor lowers the reading, so the real cell must be colder or warmer than nominal): at 0 °C the NTC is 28.1 kΩ; to read that through 250 kΩ in parallel the NTC must reach about 31.7 kΩ, so the cold cutoff moves to about −2.6 °C; the 10 °C half-current step moves to about 8.2 °C; the 45 °C and 60 °C hot thresholds move by less than 1 °C. The shift at 25 °C alone (about 4 %) understates this. It is not a substitute NTC, and no 10 kΩ fixed resistor may be fitted.
- CHG: open-drain, low while charging, high-Z when done or not charging (SLUSBV8C p.3); pull-up to V3V0 → CHG_STAT
- Values drawn in Task 2 (controller ruling: RISET from the JLCPCB Basic library): RISET = R8 1.5 kΩ (C25867), so IOUT = KISET / RISET = 135 AΩ / 1.5 kΩ = 90 mA (KISET typ, SLUSBV8C p.5, p.6). This meets the spec's "about 100 mA" (0.6 C for a 150 mAh cell). TS to GND: R9 200 kΩ (C25764). 250 kΩ is not a Basic part; 200 kΩ is inside RTS 1.66–258 kΩ "without entering TTDM" (SLUSBV8C p.5). With the NTC missing TS settles at about 1.475 V, where the folded-back NTC bias current (INTC-FLDBK 4–6.5 µA near 1.525 V) balances 200 kΩ. That is below VTTDM 1.55 V min and above VTS-0°C 1.28 V max (SLUSBV8C Electrical Characteristics, p.5–6), so the charger sits in cold pending (Review Focus 1). Effect on the thresholds (β = 3370 NTC; the parallel resistor lowers the reading, so the real cell must be colder or warmer than nominal): at 0 °C the NTC is 28.1 kΩ; to read that through 200 kΩ in parallel the NTC must reach 32.7 kΩ, so the cold cutoff moves to about −3 °C (−3.3 °C); the 10 °C half-current step moves to about 8 °C (7.8 °C); the 45 °C and 60 °C hot thresholds move by less than 1 °C. The shift at 25 °C alone (about 5 %) understates this. IN: C17 1 µF; OUT: C18 1 µF (C52923); CHG pull-up R10 100 kΩ.

| Ball | Name | Rev A connection (SLUSBV8C p.3) |
|---|---|---|
| A1 | OUT | VBAT |
| A2 | IN | VQI_5V (1–10 µF to VSS) |
| B1 | TS | NTC (J7) + 200 kΩ to GND (R9) |
| B2 | ISET | 1.5 kΩ to GND (R8, 90 mA) |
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
- RST output: open-drain, "a pullup resistor must be used" (SBVS211B p.11); VOL 0.3 V max at 5 mA sink, VCC ≥ 3.3 V (SBVS211B p.5)
- KiCad (Task 3): project symbol `swim-pacer:TPS3421EGDRY` (pins per SBVS211B p.3); footprint `Package_SON:Texas_USON-6_1x1.45mm_P0.5mm_SMD`, checked against the DRY0006A land pattern (SBVS211B p.27, solder-mask-defined variant): pads at 0.5 mm pitch, rows 0.6 mm apart, mask openings 0.3 × 0.2 mm (pin 1 0.35 × 0.2 mm) through a −0.05 mm mask margin on 0.4 × 0.3 mm copper.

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
- RESET#/SIO3 pull-up (Task 3 review follow-up): R19 100 kΩ (C25741, Basic, 0402) from QSPI_IO3 to V3V0 on the mcu sheet, so RESET# never floats (and never resets the flash) while U1 is in reset, unprogrammed or in system-off. It draws current only while U1 drives IO3 low during QSPI transfers (≤ 30 µA at 3.0 V for that time); in sleep IO3 idles high.
- This is the flash used on Nordic's nRF52840 DK (**UNVERIFIED**, from memory, not used for any decision)
- MX25R6435FZNIL0 is the RESET# option ("0" = RESET#) in Ultra Low Power default mode (MX25R6435F p.77, p.78)
- KiCad (Task 3): symbol `Memory_Flash:MX25R3235FZNxx0` (the 32 Mbit sibling with the same WSON-8 pinout and RESET#/SIO3 on pin 7; pins checked against MX25R6435F p.8), value set to MX25R6435FZNIL0; footprint `Package_SON:WSON-8-1EP_6x5mm_P1.27mm_EP3.4x4mm` (EP 3.4 × 4.0 mm as above). EP (pin 9) on GND.

| Pin | Name | Rev A connection (MX25R6435F p.8) |
|---|---|---|
| 1 | CS# | QSPI_CS (pull-up to V3V0, Review Focus 3) |
| 2 | SO/SIO1 | QSPI_IO1 |
| 3 | WP#/SIO2 | QSPI_IO2 |
| 4 | GND | GND |
| 5 | SI/SIO0 | QSPI_IO0 |
| 6 | SCLK | QSPI_CLK |
| 7 | RESET#/SIO3 | QSPI_IO3 (R19 100 kΩ pull-up to V3V0) |
| 8 | VCC | V3V0 |
| EP | exposed pad | GND or floating |

## Y1

Needed: the module has no 32.768 kHz crystal (see Open questions).

- Part: Seiko Epson FC-12M 32.768 kHz, CL 12.5 pF, ±20 ppm, order no. X1A0000610002
- LCSC: C55208 (stock 13816, Extended)
- Package: SMD 2012, 2.05 × 1.2 mm, 2 terminals (#1, #2, no polarity); use the recommended footprint drawn on the datasheet; no copper in the hatched area between the pads (FC-12M datasheet p.1)
- Footprint (Task 3): `swim-pacer:Crystal_Epson_FC-12M_2.05x1.2mm`, drawn from the FC-12M "Footprint (Recommended)": two pads 0.7 × 1.4 mm, centres 1.5 mm apart (0.8 mm gap, no copper or tracks in it) (FC-12M datasheet p.1). KiCad's stock `Crystal_SMD_2012-2Pin_2.0x1.2mm` (0.6 × 1.1 mm pads, 1.4 mm centres) is not the Epson land and is not used.
- Height: 0.6 mm max (FC-12M datasheet p.1)
- Datasheet: https://jlcpcb.com/api/file/downloadByFileSystemAccessId/8588894242030686208 (Epson "FC-12D / FC-12M" sheet, the copy actually read; JLCPCB links it from C96341, the 9 pF variant). LCSC lists C55208 as 12.5 pF, consistent with the datasheet.
- Crystal: CL 12.5 pF (the only FC-12M value), ESR 90 kΩ max, C0 1.3 pF typ, drive level 0.5 µW max (FC-12M datasheet p.1)
- nRF52840 LFXO limits: CL 12.5 pF max, C0 2 pF, ESR 100 kΩ, drive level 0.5 µW, Cpin 4 pF (nRF52840 PS v1.1 p.97). The crystal meets all of them.
- Load capacitors: **20 pF NP0 (C0G), 0402, one from XL1 to GND and one from XL2 to GND.** Computed from the crystal's specified CL = 12.5 pF (FC-12M datasheet p.1). The crystal sees the two load branches in series: CL = C1'·C2' / (C1' + C2'), with C1' = C1 + Cpin + Cpcb and C2' likewise. With C1 = C2 = C this gives CL = (C + Cpin + Cpcb) / 2, so C = 2·CL − Cpin − Cpcb = 2·12.5 − 4 − 1 = 20 pF. Cpin = 4 pF is the nRF52840 XL1/XL2 input capacitance (nRF52840 PS v1.1 p.97); Cpcb = 1 pF per pin is an assumed trace capacitance for a short layout (not a datasheet value). If Cpcb turns out 0–2 pF, the result is 19–21 pF, so 20 pF stands. The Raytac reference circuit's 12 pF (Raytac spec p.40) is for a lower-CL crystal and does not apply.

## J1

ZIF connector for the OLED flex. Front side.

- Part: Hirose FH34SRJ-30S-0.5SH(50) (30 pins, 0.5 mm, back-flip, top-and-bottom contact)
- LCSC: C324727 (stock 11123, Extended)
- Package: SMD right-angle, 30 contacts at 0.5 mm, 1.0 mm above board (Hirose FH34SRJ catalogue p.1–3)
- Height: 1.0 mm (Hirose FH34SRJ p.1)
- Datasheet: https://jlcpcb.com/api/file/downloadByFileSystemAccessId/8588894218261024768 (Hirose FH34SRJ series catalogue, 12 pages, copy linked from C324727)
- Accepts FPC 0.3 ± 0.03 mm with gold-plated pads; recommended FPC width for 30 contacts 15.5 mm (Hirose FH34SRJ p.2, p.4). The chosen panel's flex is 0.3 ± 0.03 mm thick and 15.5 ± 0.1 mm wide with 0.30 ± 0.03 mm fingers at 0.5 mm (ER-OLED0.96-1 datasheet p.8): match.
- Top-and-bottom contact (Hirose p.2), so either face of the flex can face the contacts. The chosen panel is the top-contact ER-OLED0.96-1.3W. **UNVERIFIED:** that its bottom-contact twin ER-OLED0.96-1.1W would also fit the same mapping; it would need its own derivation and is not part of Rev A.
- **Mapping: J1 pad k = panel flex pin 31 − k** (mirrored on purpose, see "Orientation" below); panel pinout and the pad column are in "OLED panel" below.
- **FPC dimension check (Task 4 review), result: the panel flex does NOT follow Hirose's recommended FPC; fit UNVERIFIED.** Hirose p.4 recommends a 2.5 ± 0.3 mm stiffener and 1.5 ± 0.3 mm of uncovered contact. The panel drawing (ER-OLED0.96-1 p.8) gives a 4.5 ± 0.5 mm stiffener and, by my reading of the tail dimensions, about 4 ± 0.3 mm of exposed contact fingers from the tail end. Thickness 0.3 ± 0.03 mm and width 15.5 mm match. The extra length simply sticks out of the connector mouth; electrically fine, but the exposed fingers sit outside the housing (short risk against parts or the case) and the long stiffener changes the bend start of the fold. Check with a real panel and a sample FH34SRJ before ordering.
- Footprint: project `swim-pacer:Hirose_FH34SRJ-30S-0.5SH_1x30-1MP_P0.50mm_Horizontal` (no stock FH34 footprint in KiCad). Drawn from Hirose FH34SRJ p.4 "Recommended PCB mounting pattern" for 30 contacts (B = 14.5, E = 16.1, F = 16.9): 30 signal pads 0.3 × 0.8 mm at 0.5 mm, two fixing pads 0.4 × 0.8 mm at x = ±8.25 mm, 3.3 mm from the signal-pad top edge to the fixing-pad bottom edge; stencil per p.4 (signal 0.25 × 0.65 mm aligned to the pad's rear edge, fixing pads full size). Top view: contact 1 at the +X end, solder leads at the rear (−Y), FPC inserted from the fixing-pad side (+Y). Both fixing pads are numbered `MP` and go to GND.
- **Orientation (layout constraint 17), derived from ER-OLED0.96-1 p.8 and Hirose FH34SRJ p.3–4; redone 2026-12-30 for the buttons-below-display layout.**
  The panel drawing p.8 (front view, glass on top, tail hanging down) puts flex pin 1 on the **left**, pin 30 on the right; "Contact Side" is the viewing face (top contact). The connector top view (Hirose p.3) has contact 1 at the right when the leads are at the rear and the FPC enters from the front (fixing-pad side); the footprint follows this (contact 1 at +X, FPC from +Y).
  **Frame for everything below: the front as the user sees it (glass side), display at the top, buttons at the bottom** (user decision 2026-12-30: buttons below the display so the thumbs do not cover it). This is also the PCB editor's front view (F.Cu seen from the front, KiCad y pointing down).
  The panel is mounted **rotated by 180°** against the p.8 drawing: its tail leaves the panel's **top** long edge (the edge away from the buttons), folds 180° behind the glass and enters J1 on the **front copper**, under the panel, with the insertion opening facing that top (tail) edge, i.e. **upwards**. Rotating the p.8 view by 180° in the plane puts flex pin 1 on the **right** and pin 30 on the left. The fold axis runs along the top edge (horizontal), so left and right do not change: after the fold, seen from the front, flex pin 1 is still on the right. J1 is rotated 180° as well (its own +Y opening now points up), so contact 1 moves from the right to the **left**.

  ```
     front view (glass side) as the user sees it, display at the top
     tail edge (top): the flex leaves here and folds 180° back down
     behind the glass into J1
     +------------------------------------------------+
     |     flex pin 30 ................ flex pin 1    |  (folded flex, behind glass)
     |   +----------------------------------------+   |
     |   |  opening ^ faces the tail edge (up)    |   |
     |   |  pad 1 ......................... pad 30 |   |
     |   |  J1 under the panel, front Cu, rot 180 |   |
     |   +----------------------------------------+   |
     |                  panel glass                   |
     +------------------------------------------------+
            SW1 LEFT       SW2 MID        SW3 RIGHT
  ```

  Pad 1 (left) meets flex pin 30, pad 30 (right) meets flex pin 1: **pad k ↔ flex pin 31 − k**, unchanged from the earlier buttons-at-the-top layout, because panel, flex and J1 are rotated together as one rigid group. The schematic encodes this with a mirrored J1 symbol (note on the sensors_ui sheet); `checks/test_sensors_ui.py` derives `J1_PINS` from the flex table with one explicit mirroring line. Top-and-bottom contact (Hirose p.2) allows the flex contacts to face the PCB after the fold.
  **KiCad terms (read back with pcbnew, `checks/test_placement.py`):** J1 at (29.85, 11.47) board-local, **rotation 180° on F.Cu**; pad 1 at x 22.60 (left), pad 30 at x 37.10 (right), both at y 12.72; the fixing pads MP at y 10.22, i.e. on the opening side towards the tail edge. Any other rotation, or placing J1 on B.Cu, breaks the mapping.
  **Firmware consequence:** the rotated panel shows the image upside down unless the controller flips it: SSD1306 segment remap 0xA1 (column 127 → SEG0) and COM scan direction 0xC8 (remapped). Both are plain init commands (SSD1306 Rev 1.1 command table); no hardware change.
  **Alternative, NOT chosen: J1 on the back copper, flex wrapped around the board's top edge.** That arrangement needs the **unmirrored** mapping (pad k = flex pin k) and puts J1 under the battery; rejected.
  **Before ordering:** hold a real ER-OLED0.96-1.3W panel against this sketch and confirm the pin 1 side and the contact face before ordering boards.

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
- Package: TC2030 6-pad footprint with 3 locating holes ("NL" = no-legs version). KiCad's `Connector:Tag-Connect_TC2030-IDC-NL_2x03_P1.27mm_Vertical` checked in Task 3 against Tag-Connect drawing "Footprint for TC2030-IDC-NL-FP", rev B, 12/05/19, sheet 1 (https://www.tag-connect.com/wp-content/uploads/bsk-pdf-manager/2019/12/TC2030-IDC-NL-Datasheet-Rev-B.pdf, p.1): pads Ø0.787 mm at 1.27 mm pitch, rows 1.27 mm apart; single locating hole Ø0.991 mm on the pad-1/2 end, 1.27 mm beyond the pad column; two holes on the pad-5/6 end, 5.08 mm from the single hole and ±1.016 mm off the axis. Numbering (top view, single hole on the left): pad 1 lower left, pad 2 upper left, pad 5 lower right, pad 6 upper right, i.e. odd pads in one row, even pads in the other. The KiCad footprint matches all of this (pad 1 at (−1.27, +0.635), pad 2 at (−1.27, −0.635), KiCad y pointing down) and has no paste on the pads, as note 3 of the drawing requires. Pad-to-signal mapping below is the TC2030-CTX cable table, which uses the same pad numbers.
- Height: 0 mm (pads only)
- Datasheet: https://www.tag-connect.com/wp-content/uploads/bsk-pdf-manager/TC2030-CTX_1.pdf (TC2030-CTX cable pinout)

| Pad | Signal (TC2030-CTX p.1) | Net |
|---|---|---|
| 1 | VCC | V3V0 (target reference) |
| 2 | SWDIO | SWDIO |
| 3 | nRESET | NRESET |
| 4 | SWCLK | SWDCLK |
| 5 | GND | GND |
| 6 | SWO | not connected: the nRF52840's SWO/TRACEDATA0 is P1.00, which carries QSPI_IO3 (Raytac spec p.16) |

## J4, J5, J6, J7

Wire pads, back side, no part.

- J4: Qi coil (pin 1 QI_COIL, behind the series capacitors C1–C3; pin 2 QI_AC2); J5: motor (pin 1 VBAT, pin 2 MOTOR_N); J6: piezo (pin 1 PIEZO_DRV, behind series resistor R26 from PIEZO_PWM; pin 2 GND); J7: NTC (NTC, GND)
- Symbol attributes (Task 5, set by `checks/set_flags.py`): excluded from BOM and position files, on the board. J5/J6 use the same footprint as J4/J7 (`swim-pacer:WirePads_1x02_2.0x3.0mm_P3.5mm`).
- Part: none (solder pads for wires)
- LCSC: none, excluded from BOM and position file
- Package: 2 SMD pads each, at least 2 × 3 mm per pad (Global Constraints)
- Height: 0 mm on the board; solder joint plus wire ≈ 1 mm (estimate, not from a datasheet)
- The joint is at the 1.0 mm back-side limit, so every wire must leave its pad along the board plane (pads oriented so the wire runs flat to the board edge or to its part), never bent up towards the battery.
- **Pads of other nets close by (final review, measured with pcbnew, edge to edge):** J7 pad 1 (NTC) to R7 pad 2 (QI_PG) 0.57 mm; J7 pad 2 (GND) to R10 pad 1 (V3V0) and pad 2 (CHG_STAT) 0.63 mm; J4 pad 2 (QI_AC2) to C1 pad 2 (QI_AC1) 0.67 mm; J5 pad 2 (MOTOR_N) to J6 pad 1 (PIEZO_DRV) 0.90 mm; J7 pad 2 to R9 pad 1 (NTC) 1.00 mm; J5 pad 1 (VBAT) to C29 1.04 mm. The pads meet the 2 × 3 mm size, but a solder bridge to these neighbours shorts the 3.0 V rail, stops charging for good, feeds VBAT through D4 into V3V0 or shorts the coil. Rev A keeps the layout (ruling: documentation only); README "Soldering the eight wires" gives masking, soldering and six resistance checks. `checks/test_placement.py` (`test_wire_pad_neighbour_gaps`) holds these gaps as a floor so they cannot shrink unnoticed; Rev B target ≥ 1.5 mm (`docs/rev-b-notes.md`).
- Datasheet: n/a

## TP1–TP5

- TP1 `VBAT`, TP2 `VQI_5V`, TP3 `V3V0`, TP4 `I2C_SDA`, TP5 `I2C_SCL`; back side
- Part: none (bare SMD test pads, `TestPoint:TestPoint_Pad_D1.5mm`, symbol `Connector:TestPoint`, value = net name); TP4/TP5 drawn on the sensors_ui sheet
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
- Symbol `Switch:SW_Push_Dual` (pins 1–2 and 3–4 joined, matching the internal connection). Footprint: project `swim-pacer:SW_Push_Alps_SKRA_6.2x6.2mm` (no stock SKRA footprint), drawn from the sheet p.3 land pattern: four pads 2.75 × 1.0 mm at (±2.875, ±2.0) mm, pad 1 (−2.875, −2), pad 2 (+2.875, −2), pad 3 (−2.875, +2), pad 4 (+2.875, +2), i.e. 8.5 mm × 5 mm outer, 3 mm × 3 mm inner.
- Buttons are active low with no series resistor. BTN_LEFT and BTN_RIGHT keep their single 100 kΩ pull-ups R16/R17 (mcu sheet); BTN_MID has no resistor and relies on U1's internal pull-up (Task 4 ruling).

## SW2, SW3

Same part as SW1 (Alps SKRAALE010, C84365), see SW1.

## D1

Status LED, front side next to the display.

- Part: Hubei KENTO KT-0603R (red, 615–630 nm)
- LCSC: C2286 (Basic part, stock 7 858 146)
- Package: 0603 (1.6 × 0.8 mm) (KT-0603R datasheet p.2)
- Height: 0.6 mm (KT-0603R datasheet p.2)
- Datasheet: https://jlcpcb.com/api/file/downloadByFileSystemAccessId/8763907065070653440
- VF 1.8–2.4 V at 20 mA; IF 25 mA DC max (KT-0603R datasheet p.3); reverse voltage must stay ≤ 5 V (p.10). Polarity: the datasheet numbers pin 1 = anode, pin 2 = cathode (green mark); the stock `LED_SMD:LED_0603_1608Metric` has pad 1 = cathode, matching KiCad's `Device:LED` (pin 1 = K). Assembly follows the cathode mark, so the numbering difference does not matter.
- Circuit: LED_STATUS (U1) → R23 330 Ω → anode, cathode → GND, so the LED is off while the pin is high-impedance or low. Current from a 3.0 V high-drive GPIO: (3.0 − 1.9) / 330 = 3.3 mA typ; VF 1.8 V → 3.6 mA; VF 2.4 V (worst bin at 20 mA, lower at 3 mA) → 1.8 mA, headroom only 0.6 V. At low currents VF sits below the 20 mA bins, so the typical value is the realistic one. Firmware should use high drive (H0H1) for this pin.
- **Task 6 reminder:** check D1's polarity in the assembler's placement preview (JLCPCB DFM/component preview): datasheet pin 1 = anode, footprint pad 1 = cathode, so a rotation taken from the datasheet numbering would put the LED in backwards.

## D2

Motor flyback diode, back side.

- Part: Nexperia PMEG3002AEL,315 (Schottky, 30 V, 0.2 A)
- LCSC: C478015 (stock 47817, Extended)
- Package: SOD882 (DFN1006-2), 1.0 × 0.6 mm (PMEG3002AEL datasheet p.5)
- Height: 0.50 mm max (PMEG3002AEL datasheet p.5)
- Datasheet: https://assets.nexperia.com/documents/data-sheet/PMEG3002AEL.pdf (blocked for automated download; copy read via https://jlcpcb.com/api/file/downloadByFileSystemAccessId/8590226850623754240)
- IF 0.2 A, VR 30 V, IR 10 µA typ at 30 V; pin 1 cathode (marking bar), pin 2 anode (PMEG3002AEL datasheet p.1–3)
- Connection: cathode to VBAT, anode to MOTOR_N. With the FET off both ends sit at VBAT, so no leakage path in sleep.
- IFRM 1 A (tp ≤ 1 ms, δ ≤ 0.25); VF 420 mV typ / 480 mV max at 200 mA (PMEG3002AEL datasheet p.2, p.3).
- Rating check (Task 5): the diode carries the motor current only after Q1 turns off, decaying with L/R of the winding (349 µH typ, motor section below) within tens of µs. Highest current to commutate: start (stall) current 150 mA max at 3 V, ≈ 210 mA scaled to a full 4.2 V cell (stall current ∝ voltage), which is above the 0.2 A continuous rating only as a µs pulse and far inside IFRM 1 A. Average diode current under PWM ≤ running current × (1 − duty) ≈ 90 mA × 0.3 ≈ 27 mA. VR 30 V ≫ VBAT 4.2 V.
- Footprint: `Diode_SMD:D_SOD-882` (stock), pad 1 = cathode end with the silkscreen bracket; symbol `Device:D_Schottky` pin 1 = K, pin 2 = A. Pin 1 → VBAT, pin 2 → MOTOR_N (test_feedback).

## D4

Piezo rail clamp on PIEZO_DRV, back side. Added in the Task 5 review fixes; replaces the
earlier PESD3V3S1UL (D3, removed: its VBR 5.2–6.0 V and VCL 8 V would have let
2.7–4.7 mA flow into the pin's own ESD diode through R26, outside the nRF52840's
−0.3 V … VDD + 0.3 V absolute maximum, PS v1.1 p.612).

- Part: Diodes Inc. BAS40-04T-7-F (two Schottky diodes in series, 40 V, 0.2 A)
- LCSC: C134358 (stock 10135 on 2026-12-30, Extended; no Basic Schottky pair exists in the JLCPCB library, the Basic Schottkys are single 1–5 A rectifiers in SOD-123/SMA)
- Package: SOT523 (SC-75), 1.6 × 1.6 mm incl. leads, body 0.8 mm wide (DS30265 p.4)
- Height: 0.90 mm max (A2 0.80 max + A1 0.10 max, DS30265 p.4)
- Datasheet: https://www.diodes.com/assets/Datasheets/ds30265.pdf (DS30265 Rev. 14-2, Sept. 2022; copy read via https://jlcpcb.com/api/file/downloadByFileSystemAccessId/8560078909023670272)
- Pinout (DS30265 p.1, BAS40-04T, top view): pin 1 (bottom left) anode of diode A, pin 3 (top) common = cathode A / anode B, pin 2 (bottom right) cathode of diode B. Stock symbol `Diode:BAS40-04` has the same numbering (1 A, 2 K, 3 common), footprint `Package_TO_SOT_SMD:SOT-523` (pads 1, 2 on one side, 3 opposite).
- Connection: pin 3 → PIEZO_DRV, pin 1 → GND, pin 2 → V3V0 (test_feedback). So PIEZO_DRV is held between GND − VF and V3V0 + VF; the clamp sits on the piezo side of R26.
- Forward voltage (DS30265 p.2, p.3 Fig. 1): VF ≤ 380 mV at 1 mA (25 °C, max); typical at 25 °C about 0.33 V at 1 mA and 0.42 V at 5 mA (Fig. 1, read from the curve); VF ≤ 1.0 V at 40 mA. A silicon ESD/parasitic diode of the pin starts to conduct noticeably only near 0.6 V, so at 1–5 mA the Schottky takes the charge and the pin's diode stays near cut-off.
- Reverse leakage at VR = 3 V (the diode to V3V0 is reverse biased by 3.0 V while PIEZO_DRV sits at 0 V in sleep; the diode to GND then has 0 V across it):
  - 25 °C: about 4 nA typ (Fig. 2); max 200 nA, from the 30 V specification (DS30265 p.2), which also bounds 3 V because IR rises with VR.
  - 60 °C: about 50 nA typ, interpolated on a log scale between the 25 °C (4 nA) and 75 °C (150 nA) curves of Fig. 2 at 3 V. The datasheet gives no maximum above 25 °C; scaling the 200 nA maximum by the same typical temperature factor (≈ 12.6) gives an estimated 2.5 µA max.
  - Sleep budget: constraint 12.
- Rejected alternative: BAT54ST (Diodes Inc., C134414, SOT523, same pinout): lower VF (≤ 320 mV at 1 mA, ≤ 400 mV at 10 mA, DS30259 p.2) but ten times the leakage (2 µA max at 25 V; about 0.04 µA typ at 3 V/25 °C and about 0.7 µA typ at 60 °C from DS30259 Fig. 2), which would push the worst-case sleep sum past 15 µA at 60 °C. SOT-23 BAT54S/BAS40-04 versions are rejected for height (SOT-23 > 1.0 mm on the back side).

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
| 1 | G | MOTOR_EN (R25 100 kΩ pull-down to GND, no series resistor) |
| 2 | S | GND |
| 3 | D | MOTOR_N |

Footprint `Package_TO_SOT_SMD:SOT-883` and symbol `Transistor_FET:Q_NMOS_GSD`
(1 G, 2 S, 3 D), the same pairing as Q3, checked in Task 2 against the SOT883B
land pattern.

Drive check (Task 5):

- Gate drive: P0.25 in high drive gives VOH ≥ VDD − 0.4 V at 5 mA (nRF52840 PS v1.1 p.156); the gate draws no DC current, so VGS ≈ 3.0 V. That is above the 2.5 V point at which RDSon is specified: 360 mΩ typ / 480 mΩ max at ID 1.0 A (PMZB290UNE2 p.6), and far above VGSth 0.95 V max.
- Motor current (see Vibration motor below): ≤ 150 mA start at 3 V, ≈ 210 mA at 4.2 V. VDS ≤ 0.21 A × 0.48 Ω ≈ 0.1 V, P ≤ 21 mW, against ID 1.2 A and 350 mW.
- Pull-down R25 100 kΩ (C25741): P0.25 idles low (driven) in sleep, so R25 carries no current; 30 µA only while the motor runs. With the pin floating (reset, unflashed MCU) it holds the gate low; turn-off time constant 100 kΩ × Ciss 46 pF ≈ 5 µs (PMZB290UNE2 p.6).
- No gate series resistor: QG(tot) is 0.8 nC typ / 1.4 nC max (p.6), the GPIO's own drive (IOH 6–14 mA, PS p.156) already limits the gate current, the gate trace is on-board and short, and the PWM is slow (≤ 20 kHz). A resistor would only add a part; the footprint can be added in layout if ringing shows up.
- Off-state leakage in sleep: VDS = VBAT (drain pulled to VBAT through the motor winding), IDSS ≤ 1 µA max at VDS 20 V, 25 °C (p.6); less at 4.2 V. Counted as 1 µA in the sleep budget (constraint 12).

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
Q2 gate → 100 kΩ to VBAT and → Q3 drain; Q3 source → GND; Q3 gate ←
VBAT_SENSE_EN (GPIO) with a pull-down so the default is off. Off: no divider
current. The gate pull-up must be sized for Q3's off-state leakage, because
that leakage flows through the pull-up and becomes Q2's gate voltage:
IDSS(Q3) ≤ 1 µA max (PMZB290UNE2 datasheet p.6, at 20 V; less at 4.2 V)
× 100 kΩ = 0.1 V worst case, well inside Q2's minimum |VGSth| of 0.45 V
(PMZB1200UPE datasheet p.6). A 1 MΩ pull-up would give up to 1 V and could
half-open Q2 in sleep. Cost: VBAT / 100 kΩ ≈ 42 µA, only while VBAT_SENSE_EN
is high. The body diode of Q2 (drain → source) is reverse-biased in this
orientation.

Values drawn in Task 2 (Basic, 0402): R11 100 kΩ gate pull-up (C25741), R12
100 kΩ top and R13 100 kΩ bottom (C25741), so VBAT_SENSE = VBAT / 2 (max
2.1 V); while enabled the divider draws about 21 µA and R11 about 42 µA.
R14 1 MΩ pull-down (C26083) on VBAT_SENSE_EN. Gate node net name: `Q2_GATE`; divider top: `VBAT_SENSE_TOP`.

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

- Part: Texas Instruments **TPS22916CNYFPR** (1–5.5 V, 2 A, 60 mΩ load switch; "CN" = slow turn-on, **no** quick output discharge, active-high ON) (TPS22916 SLVSDO5F p.1). Changed in Task 4 from the QOD variant TPS22916CYFPR (C2680319).
- LCSC: C2655476 (stock 746, Extended)
- Why no QOD: the SSD1306 power sequence (SSD1306 Rev 1.1 p.27, notes 2 and 3) says VCC "should be kept float when it is OFF" and the power pins "can never be pulled to ground under any circumstance", and note 1 names an ESD path from VDD to VCC. Here VDD stays on V3V0 while VBAT is switched; a QOD switch would pull OLED_VBAT (the charge-pump input) to GND through 150 Ω with VDD still powered. The CN variant leaves OLED_VBAT floating when off. Default-off still holds: the smart ON pull-down is present in all variants (SLVSDO5F p.1, p.4).
- Firmware order: display off (AEh) and charge pump off before OLED_PWR_EN goes low; at power-up OLED_RES low ≥ 3 µs with VDD present, then OLED_PWR_EN high, then AFh (SSD1306 p.27).
- Package: DSBGA-4 (YFP0004), 0.78 × 0.78 mm, 0.4 mm ball pitch (SLVSDO5F p.1, p.24); needs Standard PCBA like U4
- Height: 0.5 mm max (SLVSDO5F p.24)
- Datasheet: https://www.ti.com/lit/ds/symlink/tps22916.pdf (SLVSDO5F, Dec. 2021)
- Off-state leakage: ISD,VIN 10 nA typ, 100 nA max (−40 to +85 °C, TPS22916B/C/CN, disabled, VOUT = GND) (SLVSDO5F p.5)
- On: IQ 0.5 µA typ / 1.0 µA max; RON 70 mΩ typ / 90 mΩ max at VIN 3.6 V, 25 °C (SLVSDO5F p.5)
- ON pin: VIH ≥ 1.0 V, VIL ≤ 0.35 V (a 3.0 V GPIO drives it directly, no driver transistor); smart pull-down 750 kΩ typ while ON is low, disconnected once ON is driven high, ON leakage ±10 nA (SLVSDO5F p.1, p.4, p.5). The switch therefore stays off while U1 is in reset or its GPIO is floating, and no external pull-down is needed.
- No quick output discharge in the CN variant (the B/C variants have 150 Ω); reverse-current blocking when enabled (SLVSDO5F p.1, p.5)
- Input capacitor C28 1 µF on VBAT (SLVSDO5F p.18: 1 µF is sufficient); output capacitor C29 1 µF on OLED_VBAT (the panel's VBAT capacitor, ER-OLED0.96-1 p.12)
- Footprint: project `swim-pacer:Texas_YFP0004_DSBGA-4_0.78x0.78mm_P0.4mm`, land per SLVSDO5F p.25 (NSMD, copper Ø0.23 mm, mask +0.05 mm, paste 0.25 mm square, ball A1 top left, row A on top). Symbol: project `swim-pacer:TPS22916CNYFP`.
- Why not discrete P-FET + N-FET: datasheet-specified off leakage at the operating voltage (100 nA max) and one part instead of two; Q4/Q5 are not used.

| Ball | Name (SLVSDO5F p.3) | Net |
|---|---|---|
| A1 | VOUT | OLED_VBAT (flex pin 6 = J1 pad 25) |
| A2 | VIN | VBAT |
| B1 | GND | GND |
| B2 | ON | OLED_PWR_EN (GPIO of U1) |

## Sheet-local nets (power)

Net names introduced on `power.kicad_sch` that are not hierarchical. Later
sheets must not reuse them: QI_COIL, QI_AC1, QI_AC2, QI_BOOT1, QI_BOOT2,
QI_CLAMP1, QI_CLAMP2, QI_COMM1, QI_COMM2, QI_RECT, QI_ILIM, QI_FOD, QI_TS,
CHG_ISET, NTC, Q2_GATE, VBAT_SENSE_TOP. Hierarchical labels of the sheet:
VBAT, V3V0, QI_PG, CHG_STAT, VBAT_SENSE (outputs), VBAT_SENSE_EN (input).
VQI_5V is sheet-local since Task 5: its unused hierarchical label was removed
(no other sheet consumes it); TP2 stays on the net.

## Sheet-local nets (mcu)

Net names introduced on `mcu.kicad_sch` that are not hierarchical (all from
the fixed-names list): XL1, XL2, SWDIO, SWDCLK, NRESET, QSPI_CS, QSPI_CLK,
QSPI_IO0–QSPI_IO3. Hierarchical labels of the sheet: V3V0, QI_PG, CHG_STAT,
VBAT_SENSE, BTN_LEFT, BTN_MID, BTN_RIGHT, IMU_INT1 (inputs); VBAT_SENSE_EN,
LED_STATUS, MOTOR_EN, PIEZO_PWM, OLED_PWR_EN, OLED_RES (outputs); I2C_SDA,
I2C_SCL (bidirectional). Already wired at the root (Task 3): V3V0, QI_PG,
CHG_STAT, VBAT_SENSE, VBAT_SENSE_EN between the power and mcu sheet symbols.

## Sheet-local nets (sensors_ui)

Net names introduced on `sensors_ui.kicad_sch` that are not hierarchical:
OLED_VBAT, OLED_C1P, OLED_C1N, OLED_C2P, OLED_C2N, OLED_VCC, OLED_VCOMH,
OLED_IREF; the LED anode node (R23–D1) is unnamed (`Net-(D1-A)`).
R24 1 MΩ (UNI-ROYAL 0402WGF1004TCE, LCSC C26083, Basic, 0402) pulls OLED_RES to GND, so the panel stays in reset while U1 is unflashed, in reset or its pin is unconfigured; it draws 3 µA only while firmware holds RES# high, so **firmware drives OLED_RES low before system-off** (RES# low with VDD present just keeps the panel in reset, no current).
Hierarchical labels of the sheet: V3V0, VBAT, LED_STATUS, OLED_PWR_EN,
OLED_RES (inputs); IMU_INT1, BTN_LEFT, BTN_MID, BTN_RIGHT (outputs); I2C_SDA,
I2C_SCL (bidirectional). Wired at the root (Task 4): all of them, to the mcu
sheet symbol, V3V0 to the existing power→mcu V3V0 wire and VBAT to a new VBAT
pin on the power sheet symbol. MOTOR_EN and PIEZO_PWM were wired to the
feedback sheet in Task 5.

I²C addresses on the bus: BMI270 0x68 (SDO = GND), SSD1306 0x3C (SA0 = D/C# =
GND, SSD1306 Rev 1.1 p.19–20). Pull-ups R21/R22 4.7 kΩ to V3V0, one per line:
with an estimated bus capacitance of 40 pF, tr = 0.8473 · 4.7 kΩ · 40 pF ≈
159 ns ≤ 300 ns (400 kHz Fast-mode); Rmax for 300 ns at 40 pF ≈ 8.85 kΩ,
Rmin = (3.0 − 0.4 V) / 3 mA ≈ 867 Ω. No current flows while the bus idles high.
The panel's I/O is powered from VDD (V3V0, always on), so switching only its
VBAT off leaves its I²C pins in their normal, high-impedance input state; it
does not load the bus.

## Sheet-local nets (feedback)

Net names introduced on `feedback.kicad_sch` that are not hierarchical:
MOTOR_N (fixed-name list; motor low side, Q1 drain) and PIEZO_DRV (piezo
drive node between R26 and J6). Hierarchical labels of the sheet: VBAT,
MOTOR_EN, PIEZO_PWM, V3V0 (inputs). Wired at the root (Task 5): MOTOR_EN and
PIEZO_PWM to new pins on the mcu sheet symbol, VBAT to the existing VBAT wire
from the power sheet, V3V0 (review fix, for the D4 clamp) to the existing
power→mcu V3V0 wire.

Feedback parts (all back side, 0402 unless noted):

| Ref | Value | Part (LCSC) | Nets |
|---|---|---|---|
| Q1 | PMZB290UNE2 | see Q1 (C547294) | 1 MOTOR_EN, 2 GND, 3 MOTOR_N |
| D2 | PMEG3002AEL | see D2 (C478015) | 1 (K) VBAT, 2 (A) MOTOR_N |
| C35 | 10 nF 50 V X7R | Samsung CL05B103KB5NNNC (C15195, Basic) | 1 VBAT, 2 MOTOR_N |
| R25 | 100 kΩ | UNI-ROYAL 0402WGF1003TCE (C25741, Basic) | 1 MOTOR_EN, 2 GND |
| J5 | MOTOR | wire pads | 1 VBAT, 2 MOTOR_N |
| R26 | 1 kΩ | UNI-ROYAL 0402WGF1001TCE (C11702, Basic) | 1 PIEZO_PWM, 2 PIEZO_DRV |
| R27 | 1 MΩ | UNI-ROYAL 0402WGF1004TCE (C26083, Basic) | 1 PIEZO_DRV, 2 GND |
| D4 | BAS40-04T | see D4 (C134358) | 1 (A) GND, 2 (K) V3V0, 3 (common) PIEZO_DRV |
| J6 | PIEZO | wire pads | 1 PIEZO_DRV, 2 GND |

C35 (10 nF across the motor pads): a brushed ERM's commutator makes broadband
noise and the motor leads act as an antenna next to the 2.4 GHz module and the
IMU; a small ceramic directly at the pads shorts the brush spikes locally.
10 nF rather than 100 nF because Q1 discharges it at every PWM turn-on: 10 nF ×
4.2 V = 42 nC per edge, harmless for Q1 (IDM 4 A). Leakage nil (both ends at
VBAT with Q1 off). No extra bulk capacitor: the motor's 87 ms rise time
(motor section) is far longer than any MLCC could buffer; VBAT already has C18,
C19, C28 at the charger, LDO and load switch.

## Mechanical interface (for the enclosure)

Task 6 placement (review fixes 2026-12-30), generated by `scripts/build_board.py`
from `scripts/geometry.py`; drawings `out/fit-plan.svg` (plan, dimensioned) and
`out/fit-side.svg` (section through J1), Fab-layer prints `out/fab-front.pdf` and
`out/fab-back.pdf` (back mirrored, i.e. as seen from behind). Board-local millimetres:
origin at the board's **top-left corner seen from the front** as the user sees it
(display at the top, buttons at the bottom), x to the right, y down. KiCad page
coordinates are these plus (100, 100).

- **Board:** 44.0 × 30.0, corner radius 6.0, 0.8 thick (±0.1, JLCPCB), 4 copper layers.
- **OLED panel** (ER-OLED0.96-1.3W, 26.70 ± 0.2 × 19.26 ± 0.2), mounted rotated by 180°: outline x 16.50–43.20, y 3.24–22.50 (the right edge reaches 0.8 mm from the board edge). Tail (flex) leaves the **top** long edge, 15.5 wide, x 22.1–37.6.
- **Cap and ledge:** the panel is a cap plate 15.5 ± 0.2 long (y 7.0–22.5 nominal) on a substrate with a 3.76 mm ledge at the tail end (y 3.24–7.0) where the flex is bonded. The **cap's back face is the support face**; the ledge must not rest on anything.
- **Spacers (enclosure or board-mounted, rigid, 1.10–1.20 mm high, i.e. 0.1–0.2 mm taller than J1):** under the cap only, both sides of J1 and along the bottom: x 17.2–20.6 / y 7.8–14.2, x 39.1–42.5 / y 7.8–14.2, x 17.2–42.5 / y 19.0–21.8. The panel never rests on J1 (Hirose FH34SRJ p.9: "Do not press down on the actuator or housing"). Glue or adhesive foam ≤ 0.1 mm on top of the spacers only. The front copper under the spacers carries no parts.
- **Active area** 21.744 × 10.864: x 18.98–40.72, y 9.54–20.40, **centre (29.85, 14.97)**.
- **Panel heights** (fit model, `checks/fit_model.py`): cap back z 1.10–1.20, glass top 2.50–2.60, polarizer top 2.70–2.80. The folded flex sticks out above the panel's top edge by up to 2.28 mm (envelope 2.5: y ≥ 0.74) over x 22.1–37.6 and occupies z 0.25–1.90 there; the enclosure must leave this room and must not press on the fold.
- **J1** origin (29.85, 11.47), F.Cu, rotation 180°: opening (mouth) at y 9.64, 6.40 mm inside the panel's top (tail) edge. The back-flip actuator (y ≈ 13.4) must be closed before the panel is laid down.
- **Buttons** (Alps SKRA, stem Ø 2.9, top of stem 3.4 above the board, 0.6 above the polarizer): stem centres SW1 LEFT (9.8, 26.5), SW2 MID (21.8, 26.5), SW3 RIGHT (33.8, 26.5), pitch 12.0; body 6.2 × 6.2. Below the display, so thumbs on the buttons do not cover it. The row starts left of the panel because H1 takes the bottom-right corner.
- **Status LED D1** (0603, red) at (15.3, 19.4), left of the panel; light pipe or window there.
- **U1** module body x 0.35–15.85, y 5.50–16.00, height 2.05 (2.25 max); antenna end at the **left** edge (x 0.35). Antenna keep-out x ≤ 4.15 over the whole board height on all four copper layers. Keep metal (screws, inserts, battery, ferrite, coil, enclosure metal) out of x ≤ 4.15 on both sides.
- **Ferrite sheet** (between coil and battery): covers the cavity floor from x ≥ 4.15 to the right edge and leaves the antenna end x ≤ 4.15 free; it is cut to that shape. The coil (x 20–37) and the battery area (x 13.3–40.3) lie inside it. This replaces the spec's earlier "whole cavity floor" (final review 2026-12-31). Bluetooth range with the sheet, battery and coil fitted is a bench check (README, "Bring-up order").
- **Mounting holes** H1 (40.6, 26.6), H2 (10.75, 20.0), H3 (9.8, 2.5): M2, 2.2 mm NPTH (ISO 273 fine), no copper within r 2.0 on either side (ISO 7380 head dk 3.5); bosses under the back up to Ø 5.0 (no parts within r 2.5). Three holes only: the enclosure needs an **unscrewed support rib or post at the top-right corner** (around (40, 3)), the corner farthest from the three holes, outside the flex-fold area x 22.1–37.6.
- **J3 Tag-Connect** (back, (6.2, 19.79), vertical): the TC2030-NL's three guide holes (Ø 0.99 NPTH at (5.18, 17.25), (7.22, 17.25), (6.2, 22.33)) go through the board and the cable's clip (TC2030-CLIP) or pins come through to the **front**; the front shell must leave the front free there (pockets for the guide pins) (between U1 and SW1) or the cable can only be used with the board out of the enclosure.
- **Back side:** battery area x 13.3–40.3, y 1.0–23.0 (27 × 22), parts underneath ≤ 1.0 mm; insulating sheet and a 0.2–0.3 mm compliant spacer frame between cell and board are mandatory (README, "Battery and mechanical requirements"). The IMU U2 (9.8, 10.4) and the DSBGAs U4 and U8 are outside the battery area; nothing may press on U2. J2 battery connector (JST SH, 2.95 tall) at (7.6, 26.7); its opening faces +x (towards the battery area), so the plug enters from +x, which is from the left when the board is seen from the back. Wire pads: J4 coil (35.0, 28.05) and J7 NTC (19.3, 28.05), wires leave over the bottom edge; J5 motor (42.15, 14.4) and J6 piezo (42.15, 20.8), wires leave over the right edge. TP1 and TP3–TP5 at y 2.40, x 24.5–36.5 (back, under the battery edge; accessible before the cell is fitted); TP2 (VQI_5V) at (19.5, 24.5), below the battery area next to the VQI_5V route (Task 7 review).
- **Qi:** receiver U3, its capacitors and the coil pads J4 sit in the bottom-right area of the **back** (x 20–37, y 18–30); the Qi AC nodes are > 20 mm right of the antenna keep-out. U3's output capacitors C15 (10 µF 0603, 0.8 mm) and C16 (100 nF 0402) are on the **front** between SW2 and SW3 (courtyards x 26.5–29.1, y 24.5–27.5, ≥ 0.1 mm from the switch courtyards); the front shell must leave them room there. **The enclosure must support the board from behind along the button row** (rib or posts on the back behind SW1–SW3, y ≈ 23–30) so button presses do not flex the board at these MLCCs.
- **Panel tab windows** (`geometry.TAB_WINDOWS`, drawn on Cmts.User): **top edge x 16.9–21.9** and **left short edge y 18.0–23.0**, 5 mm each; each board is joined to the panel frame only by tabs exactly there, with a routed gap everywhere else (the frame may surround the board; README, "Panel and tabs"). Over each window ± 1 mm the board has no part within 2 mm and no copper (via 1.0, track 0.5, pour 1.0 mm) of the edge. The break-off rest of each tab stays there: sand it flush or leave the enclosure 0.5 mm of room at both places.

## Constraints for later tasks

Decisions recorded from the Task 1 review (controller rulings). Later tasks must follow them.

1. **U6 reset delay (deviation, accepted).** TPS3421EG tTIMER is 6.0 / 7.5 / 9.0 s min/typ/max, below the plan's 7 s minimum. Accepted; documentation says "about 8 s", not 10 s. See U6 and README.
2. **OLED supply.** The panel's VBAT pin (flex pin 6, J1 pad 25) is fed from VBAT through U8, controlled by net `OLED_PWR_EN` from a full-drive GPIO of U1. Switch off = no charge-pump supply, removing the panel's VBAT/VCC sleep current (ICC,SLEEP up to 5 µA max, ER-OLED0.96-1 datasheet p.14). Note: the panel's logic supply VDD (flex pin 9, J1 pad 22) stays on V3V0 per this ruling, so the VDD sleep current (IDD,SLEEP 1 µA typ, 5 µA max, same page) remains unless the panel is also put to sleep or VDD is switched too. The ruling says "switch off = panel fully unpowered"; strictly that needs VDD switched as well, which this ruling does not provide: flagged for the controller. If VDD is ever switched, I²C pull-ups to V3V0 would back-feed an unpowered panel through its I/O pins.
3. **OLED below 3.5 V.** The panel's DC/DC needs VBAT 3.5–4.2 V (ER-OLED0.96-1 datasheet p.14), the cell runs down to about 3.0 V. Hardware unchanged; firmware treats 3.5 V battery voltage as the low-battery threshold for the display (display off below it).
4. **U7 flash deep power-down.** Standby current is 5 µA typ / 24 µA max, deep power-down 0.007 µA typ / 0.35 µA max (MX25R6435F p.66). Firmware must send the deep-power-down command (B9h, MX25R6435F p.52) before entering system-off, otherwise the 15 µA sleep target cannot be met. If U7 is unpopulated nothing changes (QSPI_CS pull-up still fitted).
5. **U3 TS/CTRL:** 10 kΩ to GND, no second NTC (SLUSB62D p.6 sanctions this when the receiver's NTC function is not used).
6. **U4 TS:** a resistor of at least 200 kΩ from TS to GND is required (SLUSBV8C p.3 names 250 kΩ), so a missing NTC reads "too cold" and blocks charging. Drawn as 200 kΩ (Basic part, Task 2 ruling). No 10 kΩ fixed resistor on TS.
7. **nRESET bring-up.** P0.18 only acts as nRESET after UICR PSELRESET[0] and [1] are both programmed with the pin (nRF52840 PS v1.1 p.45, p.69). The first SWD flash (bootloader) must write them; until then neither the two-button reset (U6) nor the Tag-Connect nRESET pad resets the chip.
8. **Y1 load capacitors:** 20 pF NP0 each, computed in the Y1 section from CL = 12.5 pF.
9. **U1 availability:** not in JLCPCB stock as of 2026-12-29; pre-order or consign. The user chose to keep this module over the in-stock Ebyte E73-2G4M08S1C (see U1).
10. **J4–J7 wires** must leave along the board plane (joint at the 1.0 mm back-side limit).
11. **Board thickness and layers:** `swim-pacer-rev-a.kicad_pcb` as created says `(thickness 1.6)`; the layout task must set it to 0.8 mm. Done in Task 6 (`scripts/build_board.py`). Since the Task 6 review (2026-12-30) the board has **4 copper layers**: F.Cu signals and parts, In1.Cu solid GND (KiCad type power), In2.Cu power and signals (mixed), B.Cu signals and parts; JLCPCB 4-layer 0.8 mm, ENIG (README, "Stack-up").
12. **Sleep budget (from the datasheets above).** Each contributor as typical / max; "typ only" means the datasheet gives no maximum, and that typical value is used in the max column too, which makes the worst-case sum an estimate:

    | Contributor | typ | max (or typ only) | Source |
    |---|---|---|---|
    | U1 system-off (no RAM retention) | 0.4 µA | 0.4 µA typ only | nRF52840 PS |
    | U5 LDO IQ | 0.025 µA | 0.025 µA typ only | U5 section |
    | U6 reset timer | 0.25 µA | 1 µA (at 6.5 V) | SBVS211B |
    | U7 flash deep power-down | 0.007 µA | 0.35 µA | MX25R6435F |
    | U8 load switch off | 0.01 µA | 0.1 µA | SLVSDO5F |
    | U4 battery drain | 0.075 µA | 0.075 µA max | U4 section |
    | OLED VDD (panel in sleep) | 1 µA | 5 µA | ER-OLED0.96-1 p.14 |
    | U2 BMI270 suspended | 3.5 µA | 3.5 µA typ only (at VDD 1.8 V) | BMI270 DS p.11 |
    | R24 OLED_RES pull-down | 0 µA | 0 µA (RES# driven low before system-off) | this sheet |
    | I²C pull-ups, buttons, LED | 0 µA | 0 µA (idle high / off) | |
    | Q1 motor FET off, VDS = VBAT (Task 5) | 0 µA (no typ given; counted in max) | 1 µA (IDSS at 20 V, 25 °C; less at 4.2 V) | PMZB290UNE2 p.6 |
    | D4 piezo clamp, diode to V3V0 reverse biased by 3.0 V (review fix) | 0.004 µA | 0.2 µA (IR at 30 V, 25 °C, bounds 3 V) | DS30265 p.2, Fig. 2 |
    | R25, R26, R27, C35, D2 (Task 5) | 0 µA | 0 µA (MOTOR_EN and PIEZO_PWM driven low; D2 and C35 have VBAT on both ends) | feedback sheet |
    | U4 CHG open drain off, R10 pull-up to V3V0 (final review) | 0 µA (no typ given; counted in max) | 1 µA (ILEAK at VCHG 5 V; bounds 3.0 V) | SLUSBV8C p.8 |
    | U3 CHG open drain off, R7 pull-up to V3V0 (final review) | 0 µA (no typ given; counted in max) | 1 µA (IOFF at VCHG 20 V; bounds 3.0 V) | SLUSB62D p.9 |
    | **Sum** | **5.27 µA** | **13.65 µA** (contains three typ-only values) | |

    Both sums stay below 15 µA at 25 °C: 5.27 µA typical, 13.65 µA worst case (11.65 µA before the final review added the two CHG leakage rows), leaving 1.35 µA of margin. All rows are 25 °C figures. At 60 °C (device left in a hot car or in the sun) D4 alone rises to about 0.05 µA typ and an estimated 2.5 µA max (D4 section), so the worst-case sum becomes about 16 µA (13.65 − 0.2 + 2.5 = 15.95 µA), above the 15 µA target, before the other parts' temperature rise, which the datasheets above do not give; the typical sum stays near 5.3 µA. The worst case is dominated by OLED VDD (5 µA max) and the IMU (typical only, measured at 1.8 V, not 3.0 V); measure on the first board.

13. **Button pull-ups (Task 3 → Task 4).** BTN_LEFT and BTN_RIGHT already have 100 kΩ pull-ups to V3V0 on the mcu sheet (R16, R17), because U6 has no internal pull-ups and must work while U1 is in reset or its GPIOs are unconfigured (SBVS211B p.11). Task 4 must not add more pull-ups on those two nets. BTN_MID goes only to U1 (P1.11); a 100 kΩ pull-up in Task 4 or U1's internal pull-up (11–16 kΩ, nRF52840 PS v1.1 p.157) is enough. Buttons idle high, so the pull-ups draw current only while pressed (Review Focus 2).
14. **NRESET pull-up.** R15 10 kΩ to V3V0 on the mcu sheet: U6's open-drain RST needs one (SBVS211B p.11), and the nRF52840 PS v1.1 gives no value for a reset-pin pull-up. NRESET idles high, so no sleep current.
15. **QSPI flash pins in sleep.** WP#/SIO2 and RESET#/SIO3 lose their internal pull-ups once connected (MX25R6435F p.8). RESET#/SIO3 (QSPI_IO3, P1.00) now has a fitted 100 kΩ pull-up R19 to V3V0, so it no longer depends on firmware. Still firmware's job before system-off: send deep power-down (constraint 4), keep QSPI_CS high (R18 also holds it), and leave P0.22 (QSPI_IO2 = WP#) defined, either driven or with the internal pull-up (GPIO configuration is retained in system-off); a floating WP# only matters for status-register writes, but a floating CMOS input can draw shoot-through current. The QSPI pins should be configured with high drive (H0H1) for 32 MHz operation.
16. **NFC pins.** P0.09 and P0.10 are unused and left as NFC pads (no-connect); firmware need not change UICR NFCPINS.
17. **OLED flex geometry (layout).** The schematic maps J1 pad k = flex pin 31 − k, which is right only for this arrangement (derivation and sketch under J1): J1 sits on the **front** face under the panel, rotation 180° on F.Cu (pad 1 at the left in the user's front view), its insertion opening facing the panel's tail edge, which is the **top** long edge because the panel is mounted rotated by 180° with the buttons below the display (user decision 2026-12-30); the flex folds 180° around that edge, behind the glass, contacts facing the PCB (FH34SRJ is top-and-bottom contact). The firmware flips the image (SSD1306 0xA1 + 0xC8). Mouth 6.40 mm inside the tail edge, so the straight run at the edge is 0.59–1.45 mm (≥ 0.3 glue bead + 0.2 margin) and the fold sticks out ≤ 2.28 mm (envelope 2.5). The panel rests on 1.10–1.20 mm spacers under its cap, not on J1 (`checks/fit_model.py`). The back-flip actuator ends up under the panel, so it must be closed before the panel is laid down. Still undetermined: J1's FPC entry height and the plate split of the panel (both bracketed by the fit model). The panel flex is longer than Hirose's recommended FPC (see J1, FPC dimension check). Hold a real ER-OLED0.96-1.3W panel against the J1 sketch and confirm pin 1 side and contact face before ordering boards.
18. **OLED power sequence (firmware).** Keep OLED_PWR_EN low until VDD is up and OLED_RES has been held low ≥ 3 µs; send AEh before switching OLED_PWR_EN low; leave the panel in sleep (AEh) whenever the display is off, because VDD is never switched (SSD1306 Rev 1.1 p.27).
19. **C33/C34: DC-bias derating and dielectric (deviation).** The panel asks for 2.2 µF on VCC (≈ 7.25 V typ, 7.5 V max) and 4.7 µF X7R on VCOMH (≈ 0.77 × VCC, about 5.6–5.8 V) (ER-OLED0.96-1 p.12). Small X5R MLCCs lose most of their capacitance at these voltages, so the parts are chosen for effective capacitance, from Samsung's characteristic data (DC-bias curves at 25 °C, 1 kHz, from weblib.samsungsem.com `mlcc-ec-data-sheet.do?partNumber=<PN>`, fetched 2026-12-30):

    | Ref | Net | Part (LCSC) | Nominal | ΔC at bias (Samsung curve) | Effective | Target |
    |---|---|---|---|---|---|---|
    | C33 | OLED_VCC | Samsung CL10A475KA8NQNC (C69335, Extended), 0603 X5R 25 V | 4.7 µF | −62.5 % at 7.25 V, −63.5 % at 7.5 V | 1.76 / 1.72 µF | ≥ 1.5 µF |
    | C34 | OLED_VCOMH | Samsung CL10A106MA8NRNC (C96446, Basic), 0603 X5R 25 V | 10 µF | −58.9 % at 5.8 V, −60.8 % at 6.0 V | 4.1 / 3.9 µF | ≥ 3 µF |

    For comparison, the previous choices: 2.2 µF 25 V CL10A225KA8NNN −69 % at 7.5 V → 0.68 µF; 4.7 µF 16 V CL10A475KO8NNN −58 % at 6 V → 2.0 µF; both below target. These are nominal-value curves: with the ±10 % / ±20 % tolerance and X5R's temperature drift (±15 % at 85 °C) the worst-case values are lower (C33 about 1.55 µF at −10 %, C34 about 3.1 µF at −20 %) and still at or just above target; not checked at temperature. **Height:** both 0.80 ± 0.15/0.20 mm, so ≤ 1.0 mm (Samsung data sheets above: 1.60 × 0.80 × 0.80 mm). Footprint stays `Capacitor_SMD:C_0603_1608Metric`. Dielectric deviation remains: X5R instead of X7R on VCOMH; X5R holds its rating to 85 °C, the panel operates to 70 °C.
20. **Motor drive (firmware, Task 5).** The coin motor is rated 3 V, 3.6 V max (motor section below), but VBAT reaches 4.2 V. Firmware drives MOTOR_EN (P0.25, high drive) with PWM at duty ≤ 3.0 V / VBAT (from the battery measurement) and ≥ 20 kHz or ≤ 1 kHz to stay out of the audible band where the winding whines, and holds MOTOR_EN low (driven, not floating) in system-off. R25 covers reset and unflashed states.
21. **Piezo drive (firmware, Task 5).** PIEZO_PWM (P0.24) must be configured high drive (H0H1): the series resistor R26 1 kΩ draws up to 3 mA at each edge, and up to (3.0 + 0.42) V / 1 kΩ ≈ 3.4 mA while D4 clamps a knock against the driven pin; both are above the standard-drive IOH of 1–4 mA and inside IOH/IOL,HDH 6 mA min (nRF52840 PS v1.1 p.156). Keep the pin driven at all times after boot (low in system-off; R27 then sees 0 V): a driven pin cannot be pushed past its rails, a floating one (reset, unflashed) relies on D4 alone (Piezo disc below). Expected loudness is low: see Piezo disc below.
22. **Schematic flags (Task 5).** DNP: C3, C5, R3, R5. Excluded from BOM and position files, still on the board: J3, J4–J7, TP1–TP5. Set as real symbol attributes by `checks/set_flags.py` (the old hidden `DNP` text fields on C3, C5, R3, R5 were removed in the review fixes; the attribute is the only DNP marker); BOM export uses `--exclude-dnp`. Task 6 must carry the same attributes onto the footprints (KiCad does this on "Update PCB from schematic").

23. **Routing rules for Task 7 (from the Task 6 review).**
    - **In1.Cu stays solid GND** under U1's whole pad ring up to the antenna keep-out band (x ≥ 4.15); no splits or In1 tracks there. The keep-out band itself (x ≤ 4.15) is free of copper on all four layers (rule area `ANT_KEEPOUT`).
    - **GND stitching vias at U1's corners** (Raytac MDBT50Q spec p.12: "Please add via holes in GROUND area as many as possible, especially around the four corners"): spots of r 0.6 reserved at (4.9, 6.0), (4.9, 15.5), (15.25, 6.0), (15.25, 15.5), drawn on Cmts.User ("GND VIAS"); the back is free of parts there (`test_stitching_via_spots_free`). Add more GND vias along the module's GND pads.
    - **F.Cu under the exposed flex fingers stays masked:** rule area `J1_FLEX` (x 22.1–37.6, from 2.0 mm to 0.05 mm before J1's mouth) forbids vias and pads on F.Cu; tracks under it stay covered by solder mask.
    - **J3:** no track, via or copper within 0.508 mm (0.020 in) of a J3 contact pad (custom rule) and nothing in `J3_KEEPOUT`.
    - **QSPI:** flash U7 sits at (19.5, 4.6) on the back, about 10 mm from U1's QSPI pins (41–47); keep the six QSPI lines short and equal (≤ 15 mm), on B.Cu/In2 with the In1 GND plane under them.
    - **Edges:** U1's courtyard overhangs the left edge; J5/J6 pad copper is 0.35 mm and J4/J7 0.45 mm from the edge. No routing in the 0.3 mm edge clearance; panel tabs only at the two windows, top edge x 16.9–21.9 and left edge y 18.0–23.0 (README, "Panel and tabs"; drawing `out/panel-tabs.svg`).

## Off-board parts (bought separately)

These are not assembled by JLCPCB; the board must match them electrically and mechanically.

### OLED panel

- Part: EastRising ER-OLED0.96-1.3W (0.96", 128 × 64, white, SSD1306, connector-type FPC, top contact) (ER-OLED0.96-1 datasheet p.2); the bottom-contact twin ER-OLED0.96-1.1W is not verified for this J1 mapping
- Source: buydisplay.com; not stocked by LCSC
- Datasheet: https://www.buydisplay.com/download/manual/ER-OLED0.96-1_Series_Datasheet.pdf (rev 3.0, Nov. 2020)
- Panel 26.70 × 19.26 × 1.45 mm (drawing for the connector version: 1.4 ± 0.1 mm), active area 21.744 × 10.864 mm; flex 30 pins, 0.5 mm pitch, 0.3 ± 0.03 mm thick with 4.5 mm stiffener, 15.5 mm wide (ER-OLED0.96-1 datasheet p.5, p.8)
- Supplies: VDD 1.65–3.3 V (logic); with the internal charge pump VBAT 3.5–4.2 V (VCC generated 7.25 V); VIH ≥ 0.8 × VDD (ER-OLED0.96-1 datasheet p.14)
- Currents: VBAT 25.6 mA typ / 32 mA max in operation (internal DC/DC); sleep IDD 1 µA typ / 5 µA max and ICC 1 µA typ / 5 µA max (ER-OLED0.96-1 datasheet p.14)
- I²C selection: BS0 = 0, BS1 = 1, BS2 = 0; D0 = SCL, D1 and D2 tied together = SDA; D/C# = SA0 (I²C address bit) (ER-OLED0.96-1 datasheet p.9, p.10)
- External parts with the internal DC/DC (ER-OLED0.96-1 datasheet p.12): C1, C2, C5, C6 = 1 µF; C3 = 2.2 µF; C4 = 4.7 µF X7R; R1 (IREF) = 390 kΩ, IREF ≤ 12.5 µA. **Corrected in Task 4:** C3 2.2 µF sits on **VCC (pin 28)** and C4 4.7 µF on **VCOMH (pin 27)** (ER-OLED0.96-1 p.12 block diagram re-read at higher zoom, and EastRising's interfacing schematic for this panel, I²C example: C5 2.2 µF on VCC, C6 4.7 µF on VCOMH). The SSD1306 application example (SSD1306 Rev 1.1 p.63) uses 2.2 µF on both. Flying caps C1P–C1N and C2P–C2N 1 µF; 1 µF on VBAT and on VDD.
- SSD1306 datasheet used: Solomon Systech SSD1306 Rev 1.1 (Apr. 2008) with application note, copy at https://cdn-shop.adafruit.com/datasheets/SSD1306.pdf. Unused data pins D3–D7: "Tie LOW" in I²C mode (p.15 interface table); R/W# and E/RD# to VSS in I²C mode (p.14); D0 = SCL, D1 + D2 = SDA, D/C# = SA0 (p.14, p.19–20).
- Rev A parts (sensors_ui sheet): C31 1 µF C1P–C1N, C32 1 µF C2P–C2N, C29 1 µF OLED_VBAT, C30 1 µF VDD (V3V0), C33 4.7 µF 0603 X5R 25 V (C69335) on VCC, C34 10 µF 0603 X5R 25 V (C96446) on VCOMH (both sized for DC-bias derating, constraint 19), R24 1 MΩ (C26083) pull-down on RES#, R20 402 kΩ (C2076841, Extended: no Basic part near 390 kΩ) on IREF: IREF = (VCC − 2.5 V) / R = (7.5 − 2.5) / 402 kΩ = 12.4 µA ≤ 12.5 µA; at the typical 7.25 V, 11.8 µA.

Flex pinout (ER-OLED0.96-1 datasheet p.8). J1 pad = 31 − flex pin (folded flex, see J1 "Orientation"):

| Pin | J1 pad | Name | Rev A connection |
|---|---|---|---|
| 1 | 30 | N.C. (GND) | GND (support pin, must be grounded, p.10) |
| 2 | 29 | C2P | charge-pump cap to C2N |
| 3 | 28 | C2N | charge-pump cap to C2P |
| 4 | 27 | C1P | charge-pump cap to C1N |
| 5 | 26 | C1N | charge-pump cap to C1P |
| 6 | 25 | VBAT | OLED_VBAT (VBAT through U8; charge pump input) |
| 7 | 24 | N.C. | not connected |
| 8 | 23 | VSS | GND |
| 9 | 22 | VDD | V3V0 |
| 10 | 21 | BS0 | GND |
| 11 | 20 | BS1 | V3V0 |
| 12 | 19 | BS2 | GND |
| 13 | 18 | CS# | GND |
| 14 | 17 | RES# | OLED_RES (GPIO of U1), R24 1 MΩ pull-down to GND |
| 15 | 16 | D/C# | GND (SA0 = 0) |
| 16 | 15 | R/W# | GND |
| 17 | 14 | E/RD# | GND (to VSS in I²C mode, SSD1306 Rev 1.1 p.14) |
| 18 | 13 | D0 | I2C_SCL |
| 19 | 12 | D1 | I2C_SDA |
| 20 | 11 | D2 | I2C_SDA (tied to D1) |
| 21–25 | 6–10 | D3–D7 | GND ("Tie LOW" in I²C mode, SSD1306 Rev 1.1 p.15; also the ER interfacing schematic) |
| 26 | 5 | IREF | R20 402 kΩ to GND |
| 27 | 4 | VCOMH | C34 10 µF 25 V to GND |
| 28 | 3 | VCC | C33 4.7 µF 25 V to GND |
| 29 | 2 | VLSS | GND |
| 30 | 1 | N.C. (GND) | GND |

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

Drawn in Task 2 (controller ruling): the series capacitor C1 is three parallel
0603 positions (schematic C1, C2, C3, QI_COIL–QI_AC1). The parallel capacitor C2
is two parallel 0603 positions (schematic C4, C5, QI_AC1–QI_AC2). All are X7R,
50 V. Fitted for the TDK WR222230 (Ls 27 µH, Ls' assumed equal until measured):
C1 target 1 / ((2π · 100 kHz)² · 27 µH) ≈ 94 nF → C1 + C2 = 2 × 47 nF
(C1622), C3 DNP. C2 target 1 / ((2π · 1 MHz)² · 27 µH − 1/94 nF) ≈ 0.95 nF →
C4 = 1 nF (C1588), C5 DNP. For the NuCurrent coil (≈ 180 nF / 2.35 nF) the DNP
positions take the extra capacity. X7R is accepted although TI recommends C0G
for these capacitors: on JLCPCB, C0G at 47 nF only exists in 1206/1210, which
are taller than the 1.0 mm back-side limit. X7R loses capacitance with DC bias
and temperature, so the resonance must be re-checked on the bench with the
fitted parts.
No 20 mm candidate with a datasheet was found; the smallest verified coil is 22 mm.

### Vibration motor (J5)

- Coin ERM 8–10 mm, 3 V; reference part for the numbers: Precision Microdrives 310-103 (10 mm, body length 2.7 mm), data sheet https://precisionmicrodrives.com/cdn/catalog_product/89437681-576e-46e1-97cf-5ae185adeb1c/310-103-datasheet.pdf, read 2026-12-30.
- Rated voltage 3 V, max operating voltage 3.6 V; rated current 58 mA typ, 90 mA max (inertial test load); start current 106 mA typ, 150 mA max at 3 V; terminal inductance 349 µH typ; rise time 87 ms, stop time 115 ms typ (310-103 datasheet p.1, p.3, p.4). The sheet's "terminal resistance 61 Ω typ" (p.4) does not fit the 106 mA start current (3 V / 106 mA ≈ 28 Ω); the current figures are used.
- At a full cell (4.2 V) without PWM the start current scales to ≈ 210 mA and the motor runs above its 3.6 V maximum, hence constraint 20.
- Any other 8–10 mm 3 V coin ERM with start current ≤ 200 mA at 3 V fits Q1 and D2 unchanged.

### Piezo disc (J6)

- Bare piezo disc 12–15 mm (brass + ceramic), no built-in driver, glued to the housing wall. Capacitance of such discs is roughly 10–30 nF (typical catalogue range for 12–15 mm discs, estimate, not from a specific datasheet; measure the chosen disc).
- Drive: single-ended 0/3.0 V square wave from P0.24 through R26 1 kΩ. Edge current ≤ 3.0 V / 1 kΩ = 3 mA, inside IOH,HDH 6 mA min (nRF52840 PS v1.1 p.156); time constant 1 kΩ × 30 nF = 30 µs, so at a 4 kHz tone (125 µs half period) the disc still charges fully; at 2.2 kΩ it would reach only about 85 %.
- Protection: a disc generates tens of volts when knocked or dropped. The nRF52840 allows −0.3 V to VDD + 0.3 V on a pin and names no injection current (PS v1.1 p.612). D4 (BAS40-04T Schottky pair, D4 section) clamps PIEZO_DRV, on the disc side of R26, to V3V0 + VF and GND − VF, with VF about 0.33 V typ at 1 mA (≤ 0.38 V max) and about 0.42 V typ at 5 mA.
  - Pin driven (normal operation and system-off, constraint 21): the driver holds the pin at its rail; R26 carries at most (3.0 + 0.42) V / 1 kΩ ≈ 3.4 mA during a clamp, inside the high-drive rating. Nothing flows into the pin's ESD diodes.
  - Pin floating (reset, unflashed MCU): the pin can rise only to PIEZO_DRV, i.e. to V3V0 + 0.33–0.42 V at 1–5 mA clamp current. Its silicon protection diode needs about 0.6 V to conduct noticeably, so the current into it stays far below a milliampere, and R26 limits whatever does flow to (VF,D4 − VF,pin) / 1 kΩ. The pin voltage itself can exceed VDD + 0.3 V by up to about 0.1 V at 5 mA (more at larger knock currents: VF reaches 1.0 V at 40 mA); this is accepted for the reset/unflashed case only.
  - Previous version (D3 PESD3V3S1UL to GND only, removed in the review fixes): it let PIEZO_DRV rise to VBR 6.0 V and up to VCL 8 V, so up to (6.0 … 8.0 − 3.3) V / 1 kΩ ≈ 2.7–4.7 mA would have flowed into the pin's ESD diode. The earlier text gave "≈ 3 mA" from VBR alone and ignored the clamping voltage; either way it was outside the pin's absolute maximum.
  - Charge into V3V0: the positive half of a knock flows through D4 into V3V0, which the LDO U5 cannot sink. V3V0 decoupling is C21 10 µF + C20, C30 1 µF + C24–C27 4 × 100 nF = 12.4 µF nominal, about 10 µF after DC bias at 3 V (estimate). A 30 nF disc knocked to 30 V open circuit delivers Q = 30 nF × (30 − 3.4) V ≈ 0.8 µC → ΔV ≈ 0.8 µC / 10 µF ≈ 80 mV; at 100 V, 2.9 µC → 0.29 V. V3V0 stays below the 3.6 V maximum of the nRF52840, BMI270 and MX25R6435F up to about 6 µC, i.e. about 200 V open circuit on a 30 nF disc. The sleep load (≥ 5 µA) bleeds the excess off within seconds.
  - R27 1 MΩ discharges the disc (τ = 1 MΩ × 30 nF = 30 ms) so it cannot hold a charge while the pin floats; while the pin is high it costs 3 µA.
- Loudness (honest expectation): 3 Vpp across the disc. Discs of this size are usually specified at 10–30 Vpp, and sound pressure scales roughly with drive voltage, so expect about 10–20 dB below a disc's rated level, and less again through the housing wall under water. Driving the disc differentially from two GPIOs would give 6 Vpp (+6 dB) without new parts; a transistor/inductor driver would be needed for full loudness. Rev A keeps the spec's single-pin drive; vibration is the primary cue (spec, Risks).

### NTC

- 10 kΩ at 25 °C, β = 3370 (Semitec 103AT-2 or Mitsubishi TH05-3H103F); the bq25101 cannot use any other value (bq2510x SLUSBV8C p.18). Wired to J7, taped to the cell.
- Many protected LiPo cells with a third wire use a 10 kΩ β ≈ 3380/3435 NTC; a β mismatch of that size shifts the thresholds by a few °C (estimate, not datasheet-checked).

### Battery connector type

- JST SH 1.0 mm, 2-pin housing SHR-02V-S(-B) with SSH-003T-P0.2 contacts on the cell leads, AWG 32–28 (JST SH catalogue p.1). Order the 150–250 mAh protected cell with this plug, or fit it.

## Parts not used (checked and rejected)

- XC6206 / TLV755 / TPS7A02 in SOT-23-5: too tall for the back side (SOT-23 class bodies exceed 1.0 mm); not datasheet-checked because rejected on package class alone.
- BQ25100 (bq2510x without CHG output) and BQ25100A/H (other float voltages): see U4.
- PESD3V3S1UL (Nexperia ESD diode, C70371) as piezo clamp: VBR 5.2–6.0 V and VCL 8 V are too high to keep the pin inside VDD + 0.3 V; replaced by D4 (D4 section).
- BAT54ST (C134414): see D4, leakage too high for the sleep budget at 60 °C.
- TPS3420: holds RST until a button is released, which defeats "reset with buttons still held enters the bootloader"; TPS3421 gives a fixed 400 ms pulse (SBVS211B p.1).

## Pin assignment

U1 (MDBT50Q-1MV2) port pins chosen in Task 3. Pad numbers and pin notes from
the Raytac spec p.14–17 (positions p.7) and the nRF52840 PS v1.1 pin table
(p.576–578). "Low frequency only" = standard drive, signals up to 10 kHz, no
SPI/I²C/UART/PWM (Raytac spec p.17); used here only for static levels,
button and status inputs, and the ADC. Every PWM, I²C and QSPI signal is on a
full-drive GPIO. The QSPI group uses the pins the PS and Raytac mark "QSPI"
(P0.19 SCK; P0.21, P0.22, P0.23, P1.00 data); the recommended CSN pin P0.18 is
the reset pin, so QSPI_CS goes to its neighbour P0.17. QSPI pins are freely
assignable through PSEL (nRF52840 PS v1.1 p.287). Layout: the QSPI group, I²C,
PWM and OLED lines leave from the bottom row and right column of the module
(pads 15–49), away from the antenna end; the low-frequency pads of the left
column (pads 3–14) take only slow signals. Test `checks/test_mcu.py` checks
every row of this table against the netlist.

| Net | Port pin | Pad | Note |
|---|---|---|---|
| V3V0 | VDD, VDDH | 28, 30 | tied, normal-voltage mode, 10 µF C21 (Raytac spec p.40) |
| GND | VBUS | 32 | USB disabled (Raytac spec p.46) |
| XL1 | P0.00/XL1 | 17 | Y1, 20 pF C22 |
| XL2 | P0.01/XL2 | 18 | Y1, 20 pF C23 |
| SWDIO | SWDIO | 51 | J3 pad 2 |
| SWDCLK | SWDCLK | 53 | J3 pad 4 |
| NRESET | P0.18/nRESET | 40 | J3 pad 3, U6 RST, R15 10 kΩ pull-up; needs UICR PSELRESET (constraint 7) |
| QSPI_CS | P0.17 | 41 | full drive; R18 100 kΩ pull-up |
| QSPI_CLK | P0.19 | 42 | full drive, PS "QSPI/SCK" |
| QSPI_IO0 | P0.21 | 43 | full drive, PS "QSPI" |
| QSPI_IO1 | P0.23 | 45 | full drive, PS "QSPI" |
| QSPI_IO2 | P0.22 | 46 | full drive, PS "QSPI" |
| QSPI_IO3 | P1.00 | 47 | full drive, PS "QSPI"; also SWO/TRACEDATA0, so no SWO on J3; R19 100 kΩ pull-up |
| I2C_SCL | P0.27 | 16 | full drive |
| I2C_SDA | P0.26 | 19 | full drive |
| IMU_INT1 | P0.06 | 22 | full drive (input) |
| PIEZO_PWM | P0.24 | 48 | full drive, PWM |
| MOTOR_EN | P0.25 | 49 | full drive, PWM-capable |
| LED_STATUS | P0.13 | 37 | full drive, PWM-capable |
| OLED_PWR_EN | P0.15 | 39 | full drive (constraint 2) |
| OLED_RES | P0.14 | 36 | full drive |
| BTN_LEFT | P1.10 | 3 | low frequency only; input, R16 pull-up, also U6 PB1 |
| BTN_MID | P1.11 | 4 | low frequency only; input |
| BTN_RIGHT | P1.13 | 6 | low frequency only; input, R17 pull-up, also U6 PB2 |
| VBAT_SENSE_EN | P1.15 | 8 | low frequency only; static output |
| VBAT_SENSE | P0.29/AIN5 | 10 | AIN5; low frequency only (analog use) |
| QI_PG | P0.31 | 12 | low frequency only; open-drain status input (AIN7 unused) |
| CHG_STAT | P0.30 | 14 | low frequency only; open-drain status input (AIN6 unused) |

Not connected (no-connect flags): pads 5, 7, 9, 11, 13 (P1.12, P1.14, P0.03,
P0.02, P0.28), 20, 21 (P0.04, P0.05), 23–27 and 29 (P0.07, P0.08, P1.08,
P1.09, P0.11, P0.12), 31 (DCCH), 34, 35 (D−, D+), 38 (P0.16), 44 (P0.20), 50
(P1.02), 52, 54 (P0.09/NFC1, P0.10/NFC2), 56–61 (P1.04, P1.06, P1.07, P1.05,
P1.03, P1.01). Spare full-drive GPIOs: P0.04, P0.05, P0.07, P0.08, P1.08,
P1.09, P0.11, P0.12, P0.16, P0.20.

The BMI270 and the OLED need no further U1 pin: BMI270 INT2 stays unconnected
(see U2), and the OLED runs in I²C mode with D/C# (SA0) on GND, so its only
MCU lines are I2C_SCL, I2C_SDA, OLED_RES and, through U8, OLED_PWR_EN (see
OLED panel).
