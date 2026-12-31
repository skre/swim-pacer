# Swim Pacer Rev A PCB: Design

Date: 2026-12-29. Status: draft for approval.

## Intent

Build the first real Swim Pacer board: a small, sealed, head-worn device that replaces the M5Stack StickS3 logger as the test platform and is close enough to the final product that pool results carry over. It supersedes the hardware summary in `docs/architecture-rev-a.md` where the two differ (charging, enclosure, programming access).

## Goals

- Compact form factor that fits under a swim cap (about 36 × 50 mm outer size).
- A 0.96" display and three buttons (LEFT, MID, RIGHT) on the front face below the display, usable at the poolside without a phone.
- No fine soldering and no board rework by the user: the board arrives fully assembled, and the remaining parts plug in or are thick wires on large pads.
- Qi wireless charging, so the enclosure has no electrical opening.
- Works at 5 m depth (1.5 bar absolute) inside a screwed, O-ring-sealed, 3D-printed enclosure.
- Runs the closed-loop pacing standalone under water (IMU, vibration, sound, LED). Bluetooth is only expected to work above water.
- Can be reopened during development: SWD and test points stay reachable.
- Nothing on the board prevents potting a later revision.

## Non-goals

- The enclosure itself (CAD, O-ring groove, print orders). This document only fixes the interface the board gives it.
- Firmware for the nRF52840. Only the hardware hooks it needs are defined.
- The web app, and regulatory work (CE/RED, Qi certification).
- Depth sensing, heart rate, GPS.

## Anti-goals

- A device that can be bricked by a failed firmware update with no way back in.
- A charging path that only works with a custom charger. A standard Qi pad must charge it.
- A board that needs the phone to start or stop a session.

## Constraints

- KiCad 10 project in `hardware/rev-a/`, licensed CERN-OHL-S v2.
- Board is ordered assembled at JLCPCB, first batch of 5 (BMI270 is LGA, some candidates are WCSP/QFN). As ordered: five boards needed, ordered as two panels of 2 × 2 = eight boards; see `hardware/rev-a/README.md`, "Order settings". The user has no programmer and does not do fine soldering. Display and battery plug into connectors. Coil, motor and piezo are wires soldered to pads of at least 2 × 3 mm, or ordered with matching plugs where available.
- 1S LiPo, 150–250 mAh, with built-in protection circuit.
- All parts tolerate being inside a closed, unventilated housing while charging.
- Nothing conductive between the Qi coil and the charging pad. Everything behind the coil (battery foil, board copper) is shielded by a ferrite sheet that covers the cavity floor, not just the coil, so the pad's stray field does not heat them or trigger its foreign-object shutdown. As built (final review 2026-12-31, superseding the earlier "whole cavity floor"): the sheet covers the floor from board-local x ≥ 4.15 mm to the right edge and leaves the module's antenna end free; it is cut to that shape. Coil (x 20–37) and battery area (x 13.3–40.3) lie inside it (`hardware/rev-a/parts.md`, "Mechanical interface").
- No copper under the module antenna.

## Approaches

Enclosure and sealing:

1. **Screwed housing with O-ring, Qi charging (chosen).** Reopenable, so SWD stays reachable and the battery can be replaced. The battery has air around it. Costs about 3–4 mm per side for wall, groove and screw bosses. Chosen by the user after discussing potting; potting stays possible later.
2. Fully potted in a printed shell. Smallest and most robust, but one bad firmware update is a dead unit, the battery cannot swell freely, and buttons need a soft window.
3. Larger open dev board first, wearable board second. Safest electrically but delays pool testing by a board spin; not needed once the housing can be opened.

Button position:

1. **Front face, in a row below the display (chosen by the user; first placed above the display, moved below on 2026-12-30 so that thumbs holding the device from below do not cover the display).** Pressed against the head, so usable by feel under the cap; standard top-actuated switches. Costs a two-material front shell with a glued window and needs a guard against accidental presses.
2. Top edge, pressed through the side wall. Keeps a one-piece clear front shell, but the unit must be pinched through the cap and shifts when pressed.

Size and controls:

1. **Larger variant: about 36 × 50 mm outer, three buttons, 0.96" 128 × 64 display, coil up to 26 mm (chosen by the user).** Charges more reliably on standard pads and allows menus comparable to the Vimo Swim.
2. Small variant: about 30 × 40 mm, two buttons, 0.49" display, coil about 20 mm. Rejected: the coil is at the edge of what standard pads detect, and two buttons cannot be told apart on the short straight edge.

Module:

1. **Raytac `MDBT50Q-1MV2` (chosen, confirmed by the user on 2026-12-29).** Small (10.5 × 15.5 × 2.05 mm), and KiCad ships a footprint for it. Not in JLCPCB stock on that date, so it is pre-ordered or consigned. Needs a one-time SWD flash of the bootloader.
2. Ebyte `E73-2G4M08S1C`. In stock at JLCPCB, but evaluated and rejected: no KiCad footprint and no land pattern in its datasheet for the 15 pads under the body, and 3.0 mm tall.
3. Seeed XIAO nRF52840 soldered down as a module. It arrives with a USB bootloader and an on-board charger, so no programmer would be needed. Rejected for Rev A because of its USB-C connector height, its fixed pinout and because pool results should come from the product's own power and radio design; worth reconsidering if the first flash turns out to be an obstacle.

Charging:

1. **Qi receiver with 5 V output plus a separate small linear charger (chosen).** The charger can be set to about 100 mA for a 150–250 mAh cell.
2. Qi receiver with integrated direct charger (TI BQ51050B). Rejected: its programmable charge current starts at about 500 mA, far too high for this cell.
3. NFC-based wireless charging. Smaller coil, but needs a non-standard charger, which is an anti-goal.

## Design

### Block overview

```
Qi pad ~~> RX coil + ferrite -> Qi receiver (5 V) -> LiPo charger (~100 mA, NTC) -> 1S LiPo (protected)
                                                                                      |
                                              VBAT ----+------------------------------+
                                                       |-> 3.0 V LDO -> nRF52840 module, BMI270, OLED logic
                                                       |-> vibration motor (FET + diode)
                                                       '-> LED, OLED supply
nRF52840 module: I2C -> BMI270 (INT1), OLED | GPIO <- 3 buttons, GPIO -> motor, piezo, LED
                 ADC -> VBAT divider | GPIO <- charger status, Qi power-good | SWD pads
```

### Parts

| Function | Part | Notes |
|---|---|---|
| MCU + radio | Raytac `MDBT50Q-1MV2` (nRF52840, chip antenna, 10.5 × 15.5 × 2.05 mm) | Smaller of the two modules named in the architecture doc. Placed at a board edge, antenna pointing away from coil and battery. |
| 32.768 kHz crystal | external, with load capacitors | Needed for low-power timing if the module does not include one (to be confirmed from the module datasheet). |
| IMU | Bosch `BMI270`, I²C, INT1 to a GPIO | `+X` along swim direction, marked on silkscreen. Placed away from motor pads. |
| Display | 0.96" OLED, 128 × 64, SSD1306, I²C, plug-in flex in a ZIF connector on the board | Sits behind a clear window in the front shell. Landscape, buttons below it. The panel's flex leaves its long edge away from the buttons, so the panel is mounted rotated by 180° and the firmware flips the image (SSD1306 segment remap and COM scan direction). The connector is assembled; the user only plugs the flex in. |
| Buttons | 3 × top-actuated SMD tact switches (LEFT, MID, RIGHT) on the display side, in a row below the display, about 12 mm apart, LEFT on the user's left | Pressed against the head through thin, recessed flexible sections of the front shell, so they work by feel under a swim cap. MID gets a tactile bump in the front shell. Actuation force 3.5–5 N, because 0.5 bar of water pressure on the flexible membrane alone adds roughly 1.5–2.5 N. Also wake the device from system-off. |
| Vibration | coin ERM motor (8–10 mm, wired) on two pads, low-side N-FET, flyback diode | Glued to the housing, not to the board. Powered from VBAT. |
| Sound | piezo disc (12–15 mm, wired) on two pads, driven from a PWM pin | Glued to the housing wall, which acts as the membrane. A footprint for a series resistor is included. |
| Status LED | 1 × LED, placed next to the display so it shows through the same window | |
| Qi receiver | TI `BQ51013B` in QFN (regulated 5 V output) | Power-good output to a GPIO. `BQ51003` was considered but is a fine-pitch WCSP with inner balls, not sensibly routable on 2 layers. Package claims to be re-checked against the datasheet at schematic stage. |
| RX coil | Qi receiver coil with ferrite backing, 20–26 mm diameter, wired to two pads | Final coil chosen by bench test (see risks). Pads and tuning capacitors sized so either end of the range can be fitted. |
| Charger | linear 1S Li-ion charger, programmable to about 100 mA, with NTC input and status output (candidate: TI `BQ25100` family, 0.4 mm WCSP with perimeter balls only) | NTC taped to the cell. Status to a GPIO. If the assembler does not accept 0.4 mm WCSP, pick a DFN/SOT part with the same properties. |
| Battery | 1S LiPo 150–250 mAh with protection PCB, on a 2-pin connector or pads | |
| Regulator | 3.0 V LDO, quiescent current below 1 µA | Supplies module, IMU and OLED logic. |
| Battery sense | resistor divider into an ADC pin, switched by a FET | So it draws nothing in sleep. |
| Raw-data flash | QSPI NOR flash, 8–16 MB | Lets the board record raw 50 Hz IMU data like the M5Stick logger does. May be left unpopulated. |
| Debug | Tag-Connect `TC2030-NL` footprint (`SWDIO`, `SWDCLK`, `GND`, `nRESET`, `VDD`) and test points on VBAT, 5 V, 3.0 V, I²C | On the back of the board. Reachable with the back cover off and the battery, ferrite and coil folded aside (the enclosure is opened from the back, user decision 2026-12-30). The pogo-pin cable needs no soldering and no connector on the board. |

### Board

- Target outline about 44 × 30 mm with rounded corners (radius about 6 mm), 0.8 mm thick. Planned as 2 layers with 4 layers allowed if the Qi and RF sections cannot be routed cleanly; **built as 4 layers** (front signals / ground plane / power and signals / back signals), decided at the placement review on 2026-12-30 because the densely populated back left no room for the unbroken ground plane the radio module needs. As built the outline is 44 × 30 mm with 6 mm corner radius.
- Three or four mounting holes (M1.6 or M2) matched to screw bosses in the housing.
- Stack inside the housing, back to front: back cover (≤ 1 mm locally under the coil) / coil / ferrite sheet (floor from x ≥ 4.15 mm to the right edge, antenna end free) / battery / PCB / display and buttons / front shell. The front shell is PA12 with three thin button membranes and a glued-in clear display window; it stays fixed and carries the board, and the thin back cover with the O-ring is the part that is unscrewed (user decision 2026-12-30). Earlier versions of this document called the front shell "the lid".
- "Bottom" means the long edge nearest the button row; drawings and the board file show the front as the user sees it, buttons at the bottom. How the unit sits on the head is not fixed yet; the IMU axes are remapped in firmware, and the module antenna sits at one short end so either orientation works.
- Expected outer size of the finished device: roughly 36 × 50 × 14 mm. Thickness is dominated by the battery; a 4 mm cell (about 150 mAh) saves about 1 mm.

### Behaviour the hardware must support

- **No power switch.** Off means nRF52840 system-off with the IMU suspended; total sleep current target below 15 µA, so a charged cell survives months on the shelf. Any button wakes it.
- **Recovery without opening.** A hardware reset that does not depend on firmware: holding LEFT and RIGHT for about 8 s pulls `nRESET` through a push-button reset IC (as built: TPS3421EG, 6.0 s min, 7.5 s typ, 9.0 s max; `hardware/rev-a/parts.md`, U6; earlier versions said about 10 s). Firmware cannot mask it, so no function may need those two buttons held together. Qi power-good is readable by the bootloader, so a reset performed on the charger with those buttons still held enters the Bluetooth bootloader. The firmware also runs the watchdog at all times outside system-off.
- **Buttons under water.** While a session is running only MID acts, and long holds are ignored, since water pressure, a tight cap or an arm in streamline can hold a button down.
- **Charging is safe when sealed.** The charger stops outside the NTC temperature window; charge current is low enough that the housing does not heat noticeably.

### First flash and tools

- The modules are not blank: they arrive "pre-programmed with Raytac testing code" (Raytac MDBT50Q spec Ver. L, p.35; earlier versions of this document said "blank"). What that code does with the pins is not documented, and the board's pull-downs only hold floating pins, not driven ones. Until the project's own bootloader is flashed, the board gets only its supply: no motor, piezo, display panel or coil attached. The first SWD action is a full chip erase ("recover"), then the bootloader and UICR (PSELRESET). The bootloader is flashed once over SWD; every later update goes over Bluetooth. Order of steps: `hardware/rev-a/README.md`, "Bring-up order".
- To buy with the first boards: an SWD programmer (Nordic nRF52840 DK or a J-Link EDU Mini) and a Tag-Connect `TC2030-NL` cable with adapter.
- If JLCPCB offers programming of the module during assembly for this part, use it; the programmer is still needed for development.

## Risks to settle on the first boards

- **Accidental button presses** from cap tension on the front face. The recess depth and membrane stiffness are tuned on the first housings.

- **Small coil on a standard pad.** Receiver coils under about 20 mm are not always detected by ordinary Qi pads, and a light load can make the Qi link unstable. Test with two coil sizes and two different pads before fixing the housing floor.
- **Antenna detuning** from the coil ferrite, battery and the swimmer's head. Check Bluetooth range above water with the unit closed and worn, with the ferrite sheet, battery and coil fitted.
- **Piezo loudness** through the housing wall under water. Vibration is the primary cue; sound is a bonus until tested.
- **First flash by a user without lab experience.** If this proves too awkward, the XIAO approach above is the fallback.
- **Thickness.** 14 mm may be more than is comfortable under a cap; this decides battery size for the next revision.

## Left to the builder

- Exact part numbers for passives, LED, FETs, diode, LDO, flash, tact switches and connectors, chosen from what the assembler stocks.
- Pin assignment on the module, guided by routing.
- Qi tuning capacitor values, from the receiver datasheet and the chosen coil.
- Whether battery, coil, motor and piezo attach by solder pads or small connectors.
- Schematic sheet structure and layout details, with ERC and DRC clean and a BOM and fabrication outputs exported to `hardware/rev-a/`.

## Calls made by the designer (not discussed with the user)

- ERM over LRA, for the simpler drive circuit.
- Assembly at JLCPCB, first batch of 5 boards (as ordered: two panels of four = eight boards, see `hardware/rev-a/README.md`).
- Tag-Connect footprint instead of bare SWD pads.
- Piezo and motor glued to the housing and wired to pads, rather than board-mounted.
- External LDO rather than the nRF52840's high-voltage input.
- Optional QSPI flash for raw logging.
- Hardware reset by a two-button hold (planned 10 s; as built 6.0–9.0 s, about 8 s, see Behaviour), and the recovery gesture built on it.
- `BQ51013B` in QFN as the Qi receiver.
