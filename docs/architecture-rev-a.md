# Architecture Overview (`Rev A`)

The board-level decisions and their reasons are in
`docs/superpowers/specs/2026-12-29-rev-a-pcb-design.md`; the as-built facts in
`hardware/rev-a/`.

## Goal
An open-source, **closed-loop swim pacer** worn under the swim cap (or clipped to goggles / bone-conduction headphone straps) to maintain a calm, efficient stroke rate and improve **Distance per Stroke (DPS)**.

## Hardware Subsystem Summary
- **MCU / Radio:** `nRF52840` module Raytac `MDBT50Q-1MV2` for low power and dual-bank BLE OTA.
- **IMU:** `Bosch BMI270` (6-axis, I²C, `+X` facing swim direction).
- **Feedback:** Coin vibration motor (`ERM`, switched by a logic-level N-FET, PWM limited so the motor sees at most 3 V on average), mini piezo beeper (near temple/bone), status SMD LED.
- **UI:** `0.96"` I²C OLED + 3 sealed buttons below it (poolside control without a phone).
- **Power & Charging:** 1S LiPo (150–250 mAh) + Qi wireless charging; no charging contacts through the enclosure.
- **Maintenance:** BLE DFU/OTA with rollback + `SWD` on a Tag-Connect footprint on the back of the board, reached by unscrewing the back cover; a hardware reset by holding the LEFT and RIGHT buttons.

## Signal Processing (50 Hz, On-Device)
- **Indoor Pool:** Gyro rate about the head-roll axis, found from the movement itself, low-pass filter (~2.5 Hz) → zero-crossing with hysteresis & ~500 ms refractory period.
- **Open Water:** Bandpass filter (**0.4–2.5 Hz**) to reject slow wave swell (0.1–0.3 Hz) and splash noise (>3 Hz); turn detection disabled.
- **Configurable Pool Length:** `pool_length_m` stored in NVS flash (`25 m` default, `50 m`, `33.3 m`, `20 m`, `16.6 m`, or `Open Water / ∞`).
- **State Machine:** `IDLE / WALL` (auto-leveling & lap log), `SWIMMING`, `OVERSPEED` (short braking cue), `ON_TARGET` (silent).

## KPIs
- Stroke Rate (`SPM`), Strokes per Lap (`SPL`), Distance per Stroke (`DPS`), Pace (`min/100 m`), Fatigue Drift (`ΔSPM`), Time-in-Zone, `SWOLF`, and internal sensor temperature.

## Enclosure & Mounting
- 4-layer PCB (0.8 mm, 44 × 30 mm), rounded corners, antenna keep-out without copper on all layers.
- Rev A: screwed PA12 enclosure with O-ring, opened from the back, meant for 5 m depth; it does not float (requirements in `docs/enclosure-requirements.md`).
- Later revision: buoyant and in a signal colour so it floats and is found in open water (see `docs/rev-b-notes.md`); potting remains an option.
- Dual mounting: goggle strap / back of head, or optional clip for bone-conduction headphone bands.
