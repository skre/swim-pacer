# Smart Swim Pacer

Open-source, closed-loop swim pacer monorepo (`Rev A` hardware concept + `M5Stack StickS3` 50 Hz field-test logger).

- **Repository:** https://github.com/skre/swim-pacer
- **Hardware / Enclosure:** `CERN-OHL-S v2`
- **Firmware / Web App:** `GPLv3` (or `Apache-2.0`)
- **Docs:** `CC BY-SA 4.0`

## Quickstart (M5Stack StickS3)
1. Open `firmware/m5sticks3-log/` in PlatformIO and flash.
2. Seal in a double bag and wear under the swim cap (temple or back of head).
3. Press `BtnA` to start/stop 50 Hz CSV logging (`LittleFS`, radios off).
4. Swim 3–4 × 25 m laps with >= 5 s pause at the wall.
5. Export via USB serial (`115200 baud`): `LS`, `DUMP`, `CLEAR`.
