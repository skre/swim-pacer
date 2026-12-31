# AGENTS.md

Guidance for coding agents. Everything here was verified against the code, not just the docs.

## What is real

- Only `firmware/m5sticks3-log/` (PlatformIO 50 Hz IMU logger for the M5Stack StickS3) and `tools/` (Python analysis of its logs) contain code. `firmware/nrf52-pacer/`, `hardware/rev-a/`, `enclosure/`, `webapp/`, `LICENSES/` are empty `.gitkeep` placeholders for the Rev A design in `docs/architecture-rev-a.md`.
- There are no tests, lint, or CI. The de facto smoke test for `tools/` changes is `.venv/bin/python tools/summarize_logs.py` (runs detection over every CSV in `notes-private/`).

## Commands

Run from the repo root.

- Python tools need `.venv/bin/python` (Python 3.9 venv with numpy/pandas/matplotlib; there is no requirements file, so no 3.10+ syntax). README examples say `python3` — that lacks the packages.
- `.venv/bin/python tools/split_dump.py dump.txt` — captured serial `DUMP` → one CSV per session in `notes-private/` (`--out-dir DIR`; reads stdin if no file given).
- `.venv/bin/python tools/summarize_logs.py [DIR]` — strokes/turns/SPM table for every CSV in `DIR` (default `notes-private`).
- `.venv/bin/python tools/plot_swim_log.py notes-private/swim_001_25m.csv --save out.png` — always pass `--save`; without it the script calls `plt.show()` and blocks.
- Hardware-free fixture: `notes-private/synth_dump.txt` is a synthetic `DUMP` of `swim_901_25m.csv` (also synthetic). `swim_001`–`003` are real swims.

Firmware (PlatformIO; `platformio.ini` lives in the subdirectory, not at the root):

```sh
pio run -d firmware/m5sticks3-log              # build
pio run -d firmware/m5sticks3-log -t upload    # flash
pio device monitor -d firmware/m5sticks3-log   # serial console, 115200 baud
```

## Firmware ↔ tools contract

`firmware/m5sticks3-log/src/main.cpp` and `tools/` are coupled through the items below. Change both sides together.

1. **Filenames** `/swim_<NNN>_<tag>.csv` on LittleFS: `NNN` = highest existing id + 1, zero-padded to 3; tag is `25m`, `50m` or `ow`, cycled with BtnB while idle.
2. **File header**: `# tag=<tag>` line, then `t_ms,ax,ay,az,gx,gy,gz,temp_c`. `t_ms` is relative to record start, not wall clock.
3. **Serial commands** (trimmed and uppercased by the firmware): `LS`, `DUMP`, `CLEAR`. `DUMP`/`CLEAR` are refused with `ERR:` while recording. `DUMP` wraps each file as `--- FILE <name> (<n> bytes) ---` … `--- END <name> ---`; `split_dump.py` parses exactly those markers and drops `ERR:`/`OK:` lines inside them.
4. **Mode**: `resolve_mode` in `plot_swim_log.py` maps tag `ow` → openwater; any other or missing tag silently falls back to pool.

## Signal processing

The Python tools are the prototype for the on-device nRF52 algorithm. Their defaults mirror `docs/architecture-rev-a.md`; keep both in sync when tuning.

- `tools/plot_swim_log.py` owns all DSP (`load_log`, `lowpass_1pole`, `bandpass_fft`, `detect_turns`, `detect_strokes`, `resolve_mode`). `summarize_logs.py` imports them via `sys.path` — put detection changes in the plotter, never duplicate them.
- Pool mode: 1-pole low-pass at 2.5 Hz on one gyro axis (`--axis`, default `gx` = head-roll). Open-water mode: FFT bandpass 0.4–2.5 Hz, turn detection off.
- Strokes: negative→positive lobe transition, ±20 dps hysteresis, 0.45 s refractory.
- Turns/wall pauses are detected on the gyro **norm of all three axes** low-passed at 1.5 Hz (under 15 dps for ≥ 2 s), not on the selected axis; strokes inside a pause (±0.2 s pad) are discarded.

## Firmware gotchas (`main.cpp`)

- The board is the generic `esp32-s3-devkitc-1` (8 MB partitions, `qio_opi`, USB CDC on boot), not an M5Stack board definition. All hardware access goes through `M5Unified`.
- The display is redrawn only on state changes. A periodic full redraw flickers and delays samples, breaking the 50 Hz schedule.
- `LittleFS.usedBytes()` walks the whole filesystem (tens of ms). Free space is read once at record start and tracked by bytes written; recording auto-stops at 64 KB free and is refused below 128 KB (`FLASH FULL`).
- `LittleFS.begin(true)` **formats the flash if the mount fails**.
- WiFi/BT are disabled in `setup()` and never re-enabled.
- Stopping a recording requires holding BtnA for 2 s. The README quickstart says "start/stop" and is stale.

## Repo conventions

- `notes-private/` is gitignored, holds real swim logs, and is the default input/output directory of the tools. Never commit it.
- `KiCAD-MCP-Server/`, `opencode.json` and `opencode-kicad-mcp.sh` are gitignored and machine-local: a third-party checkout wired up as the `kicad` MCP server through a launcher that waits until its Python venv is usable before starting it (OpenCode reloads MCP servers on every config save, which used to race the venv setup). It is not part of this project — ignore its `package.json`, `pyproject.toml`, pre-commit config, and tests.
- Commits use Conventional Commits with a scope: `feat(m5sticks3-log): …`, `fix(m5sticks3-log): …`, `tools: …`, `docs: …`.
- Licensing is per directory: hardware/enclosure `CERN-OHL-S v2`, firmware/webapp `GPLv3` (or `Apache-2.0`), docs `CC BY-SA 4.0` (see `docs/licensing-eu.md`).
