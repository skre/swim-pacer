# BOM check against the JLCPCB catalogue

Checked 2026-12-30 with the kicad-mcp tool `get_jlcpcb_part` (local snapshot
database, source "cdfer"). Every distinct LCSC number in `bom.csv` was looked up;
"Match" means the catalogue part agrees with the BOM row in value, tolerance
class, voltage rating (capacitors: rating ≥ the highest voltage on the part's
nets) and package/footprint. Stock is the snapshot figure; a batch of 5 boards
needs at most 10 of any part.

`bom.csv` is exported with `--exclude-dnp`, and the BOM-excluded symbols are
skipped by kicad-cli, so it lists fitted, assembled parts only. Not in the BOM:
DNP spare positions C3, C5, R3, R5; nothing to assemble on J3 (Tag-Connect
pads), J4–J7 (wire pads) and TP1–TP5 (bare pads).

| References | LCSC | MPN (catalogue) | Catalogue description | Basic/Extended | Stock 2026-12-30 | Match |
|---|---|---|---|---|---|---|
| C1, C2 | C1622 | Samsung CL10B473KB8NNNC | 47 nF 50 V X7R ±10 % 0603 | Basic | 527059 | yes |
| C4 | C1588 | Samsung CL10B102KB8NNNC | 1 nF 50 V X7R ±10 % 0603 | Basic | 6432787 | yes |
| C6, C9, C35 | C15195 | Samsung CL05B103KB5NNNC | 10 nF 50 V X7R ±10 % 0402 | Basic | 6322666 | yes |
| C7, C10 | C1623 | Samsung CL10B474KA8NNNC | 470 nF 25 V X7R ±10 % 0603 | Basic | 817738 | yes |
| C8, C11 | C1532 | FH 0402B223K500NT | 22 nF 50 V X7R ±10 % 0402 | Basic | 518616 | yes |
| C12, C13, C15, C21, C34 | C96446 | Samsung CL10A106MA8NRNC | 10 µF 25 V X5R ±20 % 0603 | Basic | 4819523 | yes (see note 1) |
| C14 | C307331 | Samsung CL05B104KB54PNC | 100 nF 50 V X7R ±10 % 0402 | Basic | 24005815 | yes |
| C16, C24, C25, C26, C27 | C1525 | Samsung CL05B104KO5NNNC | 100 nF 16 V X7R ±10 % 0402 (nets VQI_5V ≤ 5 V, V3V0) | Basic | 22560770 | yes |
| C17–C20, C28–C32 | C52923 | Samsung CL05A105KA5NQNC | 1 µF 25 V X5R ±10 % 0402 | Basic | 7514754 | yes |
| C22, C23 | C1554 | FH 0402CG200J500NT | 20 pF 50 V C0G ±5 % 0402 | Basic | 1008933 | yes |
| C33 | C69335 | Samsung CL10A475KA8NQNC | 4.7 µF 25 V X5R ±10 % 0603 | Extended | 1363219 | yes |
| D1 | C2286 | KENTO KT-0603R | red LED 0603 | Basic | 7858146 | yes |
| D2 | C478015 | Nexperia PMEG3002AEL,315 | Schottky 30 V 0.2 A SOD-882 | Extended | 47817 | yes |
| D4 | C134358 | Diodes Inc. BAS40-04T-7-F | 2 Schottky in series, 40 V 0.2 A, 200 nA at 30 V, SC-75 (SOT-523) | Extended | 10135 | yes |
| J1 | C324727 | Hirose FH34SRJ-30S-0.5SH(50) | 30-pin 0.5 mm FPC, top and bottom contact | Extended | 11123 | yes |
| J2 | C160402 | JST SM02B-SRSS-TB(LF)(SN) | JST SH 2-pin, 1 mm, SMD right angle | Extended | 63871 | yes |
| Q1, Q3 | C547294 | Nexperia PMZB290UNE2YL | N-MOSFET 20 V 1.2 A SOT-883 | Extended | 19980 | yes |
| Q2 | C547290 | Nexperia PMZB1200UPEYL | P-MOSFET 30 V 0.41 A SOT-883 | Extended | 8386 | yes |
| R1 | C25123 | UniOhm 0402WGF5100TCE | 510 Ω ±1 % 0402 | Basic | 1671041 | yes |
| R2 | C25087 | UniOhm 0402WGF2000TCE | 200 Ω ±1 % 0402 | Basic | 2396555 | yes |
| R4 | C25765 | UniOhm 0402WGF2002TCE | 20 kΩ ±1 % 0402 | Basic | 2427830 | yes |
| R6, R15 | C25744 | UniOhm 0402WGF1002TCE | 10 kΩ ±1 % 0402 | Basic | 21489602 | yes |
| R7, R10–R13, R16–R19, R25 | C25741 | UniOhm 0402WGF1003TCE | 100 kΩ ±1 % 0402 | Basic | 9721665 | yes |
| R8 | C25867 | UniOhm 0402WGF1501TCE | 1.5 kΩ ±1 % 0402 | Basic | 1809989 | yes |
| R9 | C25764 | UniOhm 0402WGF2003TCE | 200 kΩ ±1 % 0402 | Basic | 2131485 | yes |
| R14, R24, R27 | C26083 | UniOhm 0402WGF1004TCE | 1 MΩ ±1 % 0402 | Basic | 2050671 | yes |
| R20 | C2076841 | Panasonic ERJ2RKF4023X | 402 kΩ ±1 % 0402 | Extended | 35741 | yes |
| R21, R22 | C25900 | UniOhm 0402WGF4701TCE | 4.7 kΩ ±1 % 0402 | Basic | 16063321 | yes |
| R23 | C25104 | UniOhm 0402WGF3300TCE | 330 Ω ±1 % 0402 | Basic | 1355581 | yes |
| R26 | C11702 | UniOhm 0402WGF1001TCE | 1 kΩ ±1 % 0402 | Basic | 14385321 | yes |
| SW1–SW3 | C84365 | Alps SKRAALE010 | tact switch 6.2 × 6.2 mm, SMD, top actuated | Extended | 9465 | yes |
| U1 | C5118826 | Raytac MDBT50Q-1MV2 | not in the snapshot database | – | **0 (not stocked)** | part kept (see note 2) |
| U2 | C2836813 | Bosch BMI270 | IMU LGA-14 2.5 × 3 mm | Extended | 4197 | yes |
| U3 | C55663 | TI BQ51013BRHLR | Qi receiver VQFN-20 4.5 × 3.5 mm | Extended | 467 | yes |
| U4 | C478468 | TI BQ25101YFPR | Li-ion charger DSBGA-6 | Extended | 5331 | yes |
| U5 | C2867950 | TI TPS7A0230PDQNR | 3.0 V LDO X2SON-4 1 × 1 mm | Extended | 401 | yes |
| U6 | C2067262 | TI TPS3421EGDRYR | push-button reset SON-6 1 × 1.5 mm | Extended | 25601 | yes |
| U7 | C2802849 | Macronix MX25R6435FZNIL0 | 64 Mbit QSPI NOR WSON-8 6 × 5 mm | Extended | 814 | yes |
| U8 | C2655476 | TI TPS22916CNYFPR | load switch DSBGA-4 | Extended | 746 | yes |
| Y1 | C55208 | Epson X1A0000610002 (FC-12M) | 32.768 kHz 12.5 pF ±20 ppm SMD2012 | Extended | 13816 | yes |

40 distinct LCSC numbers; 39 found and matching, 1 (U1) not in stock.
No schematic field or part had to be corrected. Review fixes (same day): D3
C70371 removed, D4 C134358 added and looked up with `get_jlcpcb_part`.

Notes:

1. C96446 is one row: C12, C13, C15, C21 and C34 all carry the Value text
   "10u 25V" since the review fixes (before, C34 alone said "10u 25V" and the
   others "10u", which split the part over two BOM rows). The "25V" records the
   rating that the DC-bias choice in parts.md (constraint 19) depends on.
   `test_one_row_per_lcsc_number` keeps every LCSC number on a single row.
2. **U1 Raytac MDBT50Q-1MV2 (C5118826)** was not in JLCPCB stock on
   2026-12-29 and is not in the 2026-12-30 snapshot. Before ordering: place a
   JLCPCB parts pre-order for C5118826 (≥ 5 pieces) or consign the modules.
   The part stays as chosen (parts.md, U1 and constraint 9). JLCPCB lists it as
   "Standard Only", so the order must be Standard PCBA.
3. Extended parts: 17 distinct in the table, plus U1 (setup fee per Extended
   part at JLCPCB).
