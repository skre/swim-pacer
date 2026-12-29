# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

Monorepo for an open-source, closed-loop swim pacer (head-worn IMU device that cues the swimmer only when stroke rate is over target). The project is at the field-data stage: the only working code is a 50 Hz IMU logger for the M5Stack StickS3 and the Python tools that analyze its logs. `firmware/nrf52-pacer/`, `hardware/rev-a/`, `enclosure/`, `webapp/` and `LICENSES/` are empty placeholders (`.gitkeep`) for the planned Rev A product described in `docs/architecture-rev-a.md`.

## Commands

Firmware (PlatformIO, single env `m5sticks3`):

```sh
pio run -d firmware/m5sticks3-log              # build
pio run -d firmware/m5sticks3-log -t upload    # flash
pio device monitor -d firmware/m5sticks3-log   # serial console, 115200 baud
```

Analysis tools (need `numpy`, `pandas`, `matplotlib`; a local `.venv/` has them, there is no requirements file):

```sh
.venv/bin/python tools/split_dump.py dump.txt                       # serial DUMP capture -> per-session CSVs in notes-private/
.venv/bin/python tools/summarize_logs.py                            # table of strokes/turns/SPM for every CSV in notes-private/
.venv/bin/python tools/plot_swim_log.py notes-private/swim_001_25m.csv --save out.png
```

There are no tests, linter, or CI.

## Data flow and the contracts between the pieces

1. **Logger firmware** (`firmware/m5sticks3-log/src/main.cpp`) writes one file per session to LittleFS: `/swim_<NNN>_<tag>.csv`, where tag is `25m`, `50m` or `ow` (cycled with BtnB before recording). Each file starts with a `# tag=<tag>` comment line, then the header `t_ms,ax,ay,az,gx,gy,gz,temp_c`. BtnA starts; holding BtnA for 2 s stops. Radios are off while running.
2. **Export** is over USB serial with the line commands `LS`, `DUMP`, `CLEAR`. `DUMP` wraps each file in `--- FILE <name> (<n> bytes) ---` / `--- END <name> ---` markers. `DUMP` and `CLEAR` are refused while recording.
3. **`tools/split_dump.py`** parses exactly those markers to split a captured dump back into CSV files.
4. **`tools/plot_swim_log.py`** owns all signal processing (`load_log`, `lowpass_1pole`, `bandpass_fft`, `detect_turns`, `detect_strokes`, `resolve_mode`). **`tools/summarize_logs.py`** imports those functions rather than duplicating them, so detection changes belong in `plot_swim_log.py`.

Changing the filename pattern, the `# tag=` line, the CSV columns, or the dump markers in the firmware requires matching changes in the tools (`resolve_mode` maps the tag to a filter mode; `load_log` also skips stray `--- ` marker lines and `#` comments).

## Signal processing

The Python tools are the prototype for the algorithm that will later run on-device in the nRF52 firmware, so their defaults mirror `docs/architecture-rev-a.md`; keep the two in sync when tuning.

- **Pool mode** (tags `25m`/`50m`): 1-pole low-pass at 2.5 Hz on one gyro axis (default `gx`, the head-roll axis; use `--axis` for a rotated mounting). Wall pauses/turns are spans where the low-passed gyro norm stays under 15 dps for at least 2 s; strokes inside them are ignored.
- **Open-water mode** (tag `ow`): FFT bandpass 0.4–2.5 Hz to reject swell and splash; turn detection is off unless explicitly enabled.
- **Stroke detection**: negative-to-positive lobe transition with ±20 dps hysteresis and a 0.45 s refractory period, so one count per full roll cycle.

## Conventions

- `notes-private/` is gitignored and holds real swim logs and plots; it is the default input/output directory of the tools. Never commit its contents.
- The PlatformIO board is the generic `esp32-s3-devkitc-1` with 8 MB partitions, OPI PSRAM and USB CDC on boot; hardware access goes through `M5Unified` (IMU, display, buttons, power).
- Licensing is split by directory: hardware/enclosure `CERN-OHL-S v2`, firmware/webapp/tools `GPL-3.0-or-later`, docs `CC BY-SA 4.0`. Licence texts are in `LICENSES/`, the per-directory mapping in `REUSE.toml` (copyright holder: Stefan Kremer); new source files get an SPDX header.
