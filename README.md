# Smart Swim Pacer

Open-source, closed-loop swim pacer monorepo (`Rev A` hardware concept + `M5Stack StickS3` 50 Hz field-test logger).

- **Repository:** https://github.com/skre/swim-pacer
- **Hardware / Enclosure:** `CERN-OHL-S v2`
- **Firmware / Web App / Tools:** `GPL-3.0-or-later`
- **Docs:** `CC BY-SA 4.0`

## Quickstart (M5Stack StickS3)
1. Open `firmware/m5sticks3-log/` in PlatformIO and flash.
2. Seal in a double bag and wear under the swim cap (temple or back of head).
3. Press `BtnA` to start/stop 50 Hz CSV logging (`LittleFS`, radios off).
4. Swim 3–4 × 25 m laps with >= 5 s pause at the wall.
5. Export via USB serial (`115200 baud`): `LS`, `DUMP`, `CLEAR`.

## Log Analysis (`tools/plot_swim_log.py`)

After exporting CSV logs from the M5Stack StickS3 via USB serial (`LS`, `DUMP`, `CLEAR`), filter the gyro signal, inspect strokes and turns, and save a plot:

- Pool log (auto mode from `# tag=...` header, default axis `gx`): `python3 tools/plot_swim_log.py notes-private/swim_001_25m.csv --save notes-private/swim_001_25m.png`
- Rotated cap mounting test: `python3 tools/plot_swim_log.py notes-private/swim_001_25m.csv --axis gy --mode pool`
- Open water (`0.4–2.5 Hz` FFT bandpass, turn detection off by default): `python3 tools/plot_swim_log.py notes-private/swim_002_ow.csv --axis gx --mode openwater --hyst 15.0`

Options:
- `--axis`: `gx` (default), `gy`, or `gz`.
- `--mode`: `auto` (default, reads `# tag=...`), `pool` (low-pass + wall/pause detection), or `openwater` (bandpass to reject swell/splash).
