# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

Monorepo for an open-source, closed-loop swim pacer (head-worn IMU device that cues the swimmer only when stroke rate is over target). Working code: a 50 Hz IMU logger for the M5Stack StickS3, the hardware-free pacer core (`firmware/pacer-core/`) and a pacer test for the same stick (`firmware/m5sticks3-pacer/`, bench-tested, not yet tried in water), the Python tools that analyze its logs, and `webapp/`, a static page (TypeScript, Svelte) that loads, labels and exports those logs. `hardware/rev-a/` holds the Rev A board as a KiCad 10 project (designed, not yet built); `enclosure/rev-a/` holds generated test parts for its enclosure; `firmware/nrf52-pacer/` is an empty placeholder (`.gitkeep`) for the planned Rev A product described in `docs/architecture-rev-a.md`. Order of work: board, enclosure, web app, firmware; notes for the later parts are in `docs/enclosure-requirements.md`, `docs/firmware-notes.md`, `docs/webapp-notes.md` and `docs/rev-b-notes.md`.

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

Pacer core and its test firmware (same `pio` commands with `-d firmware/m5sticks3-pacer`):

```sh
.venv/bin/python -m unittest discover -s firmware/pacer-core/tests     # core against the Python detection, cues
```

`m5sticks3-pacer` has its own partition table: the first flash, and every change between it and `m5sticks3-log`, erases the recordings on the stick. Save them first.

There are no tests, linter, or CI for the logger firmware and the tools.

Web app (`webapp/`, guide in its `README.md`):

```sh
cd webapp
npm test                                   # unit tests; one file: npm test -- tests/detect.test.ts
npm run check                              # types, no warnings allowed
npm run e2e                                # whole app in the installed Google Chrome; one test: npm run e2e -- -g "labels"
npm run dev                                # development server
```

Rev A board (`hardware/rev-a/`, details and all commands in its `README.md`):

```sh
cd hardware/rev-a
KIPY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
KCLI=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
$KIPY -W error -m unittest discover -s checks -p "test_*.py"      # netlist, placement, routing and output checks
$KCLI pcb drc --schematic-parity --severity-all --exit-code-violations -o build/drc.rpt swim-pacer-rev-a.kicad_pcb
```

The board is generated: placement by `scripts/build_board.py` from `scripts/geometry.py`, copper by `scripts/route_board.py` from `scripts/route_data.py`. Change those and re-run them rather than editing the `.kicad_pcb` by hand; the scripts refuse to run while the board or a schematic sheet is open in KiCad. Verified part facts, the pin assignment and the mechanical interface for the enclosure are in `hardware/rev-a/parts.md`.

Rev A enclosure (`enclosure/rev-a/`, build123d in its own Python 3.12 environment, setup in its `README.md`):

```sh
cd enclosure/rev-a
.venv/bin/python scripts/export.py                               # regenerate out/ (STEP, STL, overview)
.venv/bin/python -m unittest discover -s checks -p "test_*.py"   # outline budgets, solids, exports
```

So far it holds the outline study, two wear dummies, a button sample and a draft of the two shells, laid out for filament printing (`scripts/shells.py`, written to `draft/` by `scripts/draft.py`), plus a German guide for casting the silicone buttons (`silikontasten-giessen.md`); the real housing follows once the user has tested them. All numbers are in `scripts/params.py`, which imports the board's from `hardware/rev-a/scripts/geometry.py`.

## Data flow and the contracts between the pieces

1. **Logger firmware** (`firmware/m5sticks3-log/src/main.cpp`) writes one file per session to LittleFS: `/swim_<NNN>_<tag>.csv`, where tag is `25m`, `50m` or `ow` (cycled with BtnB before recording). Each file starts with a `# tag=<tag>` comment line, then the header `t_ms,ax,ay,az,gx,gy,gz,temp_c`. BtnA starts; holding BtnA for 2 s stops. Radios are off while running.
   `firmware/m5sticks3-pacer` writes the same files with extra `# phase t_ms= target_spm= mode=`, `# cue t_ms= kind=` and `# roll_axis=` lines (early ones have `# target_spm=`) and has a copy of this code: change both. It also takes `PLAN <text>`; the text is defined in `firmware/pacer-core/src/program.h` and written by `webapp/src/lib/plan.ts`: change both.
2. **Export** is over USB serial with the line commands `LS`, `DUMP`, `CLEAR`. `DUMP` wraps each file in `--- FILE <name> (<n> bytes) ---` / `--- END <name> ---` markers. `DUMP` and `CLEAR` are refused while recording.
3. **`tools/split_dump.py`** parses exactly those markers to split a captured dump back into CSV files.
4. **`tools/plot_swim_log.py`** owns all signal processing (`load_log`, `lowpass_1pole`, `bandpass_fft`, `roll_axes`, `stroke_signal`, `detect_turns`, `detect_strokes`, `resolve_mode`). **`tools/summarize_logs.py`** imports those functions rather than duplicating them, so detection changes belong in `plot_swim_log.py`.

Changing the filename pattern, the `# tag=` line, the CSV columns, or the dump markers in the firmware requires matching changes in the tools and the web app (`resolve_mode` maps the tag to a filter mode; `load_log` also skips stray `--- ` marker lines and `#` comments).

   `firmware/pacer-core/src/pacer.cpp` is the live version of the same detection (causal filters instead of the FFT in open water); its tests compare both on the web app's fixtures. It must stay free of Arduino and heap use and compile as C++11.
5. **`webapp/`** reads the same CSV files (`src/lib/log.ts`) and speaks the same serial commands and markers (`src/lib/stickProtocol.ts`). `src/lib/detect.ts` is a port of the detection in `plot_swim_log.py`, and the tests hold both equal: change the Python first, run `.venv/bin/python tools/make_webapp_fixtures.py`, then change the port.
6. **Heart rate** comes from the Google Health API, read by the page itself (`src/adapters/google.ts`, client ID in the uncommitted `webapp/.env.local`). It is health data: never put real values into the repository, and `makeShare` and the exports leave it out unless the user ticks it. The same holds for the GPS route (`src/lib/route.ts`), which is fetched only when the user asks for it.

## Signal processing

The Python tools are the prototype for the algorithm that will later run on-device in the nRF52 firmware, so their defaults mirror `docs/architecture-rev-a.md`; keep the two in sync when tuning.

- **Roll axis**: found from the data (`roll_axes`, principal axis of the last 15 s of movement), so the mounting does not matter; `--axis gx|gy|gz` fixes it. The analysis also applies the axis found after 8 s of movement to the time before; the device cannot, so the two may differ by a few strokes in the first length.
- **Pool mode** (tags `25m`/`50m`): 1-pole low-pass at 2.5 Hz on the head-roll rate. Wall pauses/turns are spans where the low-passed gyro norm stays under 15 dps for at least 2 s; strokes inside them are ignored.
- **Open-water mode** (tag `ow`): FFT bandpass 0.4–2.5 Hz to reject swell and splash; turn detection is off unless explicitly enabled.
- **Stroke detection**: negative-to-positive lobe transition with ±20 dps hysteresis and a 0.45 s refractory period, so one count per full roll cycle.

## Conventions

- `notes-private/` is gitignored and holds real swim logs and plots; it is the default input/output directory of the tools. Never commit its contents.
- `.venv/` is Python 3.9: no 3.10+ syntax in `tools/`. Pass `--save` to `plot_swim_log.py`, otherwise it opens a window and blocks.
- Logger firmware: `LittleFS.begin(true)` formats the flash if mounting fails, `LittleFS.usedBytes()` takes tens of ms (read once at the start of a recording), and periodic redraws of the display delay samples.
- `KiCAD-MCP-Server/`, `opencode.json` and `opencode-kicad-mcp.sh` are local tooling, gitignored and not part of the project.
- Design documents are in `docs/superpowers/specs/`. Finished work plans are not kept; they are in the git history.
- The PlatformIO board is the generic `esp32-s3-devkitc-1` with 8 MB partitions, OPI PSRAM and USB CDC on boot; hardware access goes through `M5Unified` (IMU, display, buttons, power).
- Licensing is split by directory: hardware/enclosure `CERN-OHL-S v2`, firmware/webapp/tools `GPL-3.0-or-later`, docs `CC BY-SA 4.0`. Licence texts are in `LICENSES/`, the per-directory mapping in `REUSE.toml` (copyright holder: Stefan Kremer); new source files get an SPDX header.
