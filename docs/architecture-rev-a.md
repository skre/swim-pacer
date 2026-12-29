# Architecture Overview (`Rev A`)

## Goal
An open-source, **closed-loop swim pacer** worn under the swim cap (or clipped to goggles / bone-conduction headphone straps) to maintain a calm, efficient stroke rate and improve **Distance per Stroke (DPS)**.

## Hardware Subsystem Summary
- **MCU / Radio:** `nRF52840` module (e.g., `MDBT50Q` / `E73-2G4M08S1C`) for low power and dual-bank BLE OTA.
- **IMU:** `Bosch BMI270` (6-axis, I²C, `+X` facing swim direction).
- **Feedback:** Coin vibration motor (`ERM`/`LRA` via `2N7002`), mini piezo beeper (near temple/bone), status SMD LED.
- **UI:** `0.69"` / `0.96"` I²C OLED + 2 sealed buttons (poolside control without a phone).
- **Power & Charging:** 1S LiPo (150–250 mAh) + Pogo-pin charging (`Rev A`, optional Qi wireless charging).
- **Maintenance:** BLE DFU/OTA with rollback + `SWD` pads (`SWDIO`, `SWDCLK`, `GND`, `nRESET`) under a removable silicone plug.

## Signal Processing (50 Hz, On-Device)
- **Indoor Pool:** Gyro roll axis low-pass filter (~2.5 Hz) → zero-crossing with hysteresis & ~500 ms refractory period.
- **Open Water:** Bandpass filter (**0.4–2.5 Hz**) to reject slow wave swell (0.1–0.3 Hz) and splash noise (>3 Hz); turn detection disabled.
- **Configurable Pool Length:** `pool_length_m` stored in NVS flash (`25 m` default, `50 m`, `33.3 m`, `20 m`, `16.6 m`, or `Open Water / ∞`).
- **State Machine:** `IDLE / WALL` (auto-leveling & lap log), `SWIMMING`, `OVERSPEED` (short braking cue), `ON_TARGET` (silent).

## KPIs
- Stroke Rate (`SPM`), Strokes per Lap (`SPL`), Distance per Stroke (`DPS`), Pace (`min/100 m`), Fatigue Drift (`ΔSPM`), Time-in-Zone, `SWOLF`, and internal sensor temperature.

## Enclosure & Mounting
- 2-layer PCB (0.8–1.0 mm), rounded corners, antenna keep-out without copper on all layers.
- Final version: 2K silicone potting with small buoyancy cavity in bright orange/neon yellow so it floats in open water.
- Dual mounting: goggle strap / back of head, or optional clip for bone-conduction headphone bands.
