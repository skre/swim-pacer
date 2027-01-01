# Smart Swim Pacer

Open-source, closed-loop swim pacer: a small device worn on the head that measures the
stroke rate and cues the swimmer only when the rate is above the target.

- **Repository:** https://github.com/skre/swim-pacer
- **Hardware / Enclosure:** `CERN-OHL-S v2`
- **Firmware / Web App / Tools:** `GPL-3.0-or-later`
- **Docs:** `CC BY-SA 4.0`

Licence texts are in `LICENSES/`, the mapping per directory in `REUSE.toml`.

## Status

| Part | State |
|---|---|
| Field-data logger (`firmware/m5sticks3-log/`) | working, used for pool recordings |
| Analysis tools (`tools/`) | working; prototype of the on-device stroke and turn detection |
| Rev A board (`hardware/rev-a/`) | design complete: schematic, placement, routing and fabrication files are finished, checked by automated tests and reviews, and the final review of the whole design is complete with its fixes applied; nothing ordered or built |
| Enclosure (`enclosure/rev-a/`) | draft of the two shells in CAD, laid out for filament printing (67 × 51.5 × 16.7 mm); print files for two wear dummies and a button sample ready; nothing printed or tested yet |
| Pacer core (`firmware/pacer-core/`) | stroke detection, stroke rate, lengths, cues and the phases of a swim; detection gives the same strokes as the analysis tools, except for a few in the first length |
| Pacer test for the M5StickS3 (`firmware/m5sticks3-pacer/`) | metronome, cues when off target, or a plan from the web app; always records the raw data; cues bench-tested, the rest not yet tried on the stick, nothing tried in water |
| Product firmware (`firmware/nrf52-pacer/`) | not started; will use the pacer core |
| Web app (`webapp/`) | working: load recordings from the logger, label them, KPIs, start page with overview, export and share; swims, heart rate and routes from Google Health or GPX files |

Order of work: Rev A board, then enclosure and sealing; the web app comes before the firmware,
so that it can be used with the logger. The firmware has started with the parts that need no board.

## Rev A in brief

Board 44 × 30 mm, four layers, ordered assembled. nRF52840 module (Bluetooth), BMI270
motion sensor, 0.96" OLED with three buttons below it, vibration motor and piezo for
cues, Qi wireless charging of a 150–250 mAh LiPo cell, firmware updates over
Bluetooth. The enclosure is screwed with an O-ring and meant for 5 m depth
(not tested yet).

The design has not been built or measured yet. Before boards are ordered it needs a
review by someone with PCB experience and the checks listed in
`hardware/rev-a/README.md` ("Known open risks before ordering").

## Where things are

| Topic | File |
|---|---|
| Architecture overview | `docs/architecture-rev-a.md` |
| Rev A board: design decisions | `docs/superpowers/specs/2026-12-29-rev-a-pcb-design.md` |
| Rev A board: how to check and order it, firmware duties | `hardware/rev-a/README.md` |
| Rev A board: verified part facts, pin assignment, mechanical interface | `hardware/rev-a/parts.md` |
| Enclosure requirements | `docs/enclosure-requirements.md` |
| Enclosure design | `docs/superpowers/specs/2026-12-31-rev-a-enclosure-design.md` |
| Enclosure: shells, test parts, printing and testing | `enclosure/rev-a/README.md` |
| Casting the silicone buttons (German) | `enclosure/rev-a/silikontasten-giessen.md` |
| Pacer core: what it decides and how to test it | `firmware/pacer-core/README.md` |
| Pacer test on the M5StickS3: buttons, flashing | `firmware/m5sticks3-pacer/README.md` |
| Firmware notes (metrics, patterns to detect, training patterns, clock) | `docs/firmware-notes.md` |
| Web app: start, use and development | `webapp/README.md` |
| Web app design | `docs/superpowers/specs/2026-12-31-webapp-design.md` |
| Web app notes (labelling view, import, synchronisation, AI tips) | `docs/webapp-notes.md` |
| Wishes for the next hardware revision | `docs/rev-b-notes.md` |

## Quickstart (M5Stack StickS3)

Two firmwares for the stick write the same recordings: the plain logger below, and the pacer test, which
also cues when the stroke rate is over target and holds about 29 instead of 9 minutes
(buttons and flashing: `firmware/m5sticks3-pacer/README.md`). Changing between them erases the stick.

1. Build and flash: `pio run -d firmware/m5sticks3-log -t upload`.
2. Choose the session tag with `BtnB` before recording: `25m`, `50m` or `ow` (open
   water).
3. Seal the stick in a double bag and wear it under the swim cap (temple or back of
   the head), any way round.
4. Press `BtnA` to start 50 Hz logging (one CSV file per session on `LittleFS`, radios
   off). Hold `BtnA` for 2 s to stop.
5. Swim 3–4 × 25 m with a pause of at least 5 s at the wall.
6. Load the recordings in the web app (`webapp/README.md`), or export over USB serial (`115200 baud`) with the line commands `LS`, `DUMP`,
   `CLEAR`. `DUMP` and `CLEAR` are refused while recording.

Note for every recording what was swum, in order and with the stroke type; recordings
without such a note are of little use for later pattern recognition.

## Log analysis

The tools need `numpy`, `pandas` and `matplotlib`. `notes-private/` is git-ignored and
is their default input and output directory; real swim logs stay there and are never
committed.

```sh
python3 tools/split_dump.py dump.txt        # captured DUMP output -> one CSV per session
python3 tools/summarize_logs.py             # strokes, turns and stroke rate for every CSV
python3 tools/plot_swim_log.py notes-private/swim_001_25m.csv --save notes-private/swim_001_25m.png
```

`plot_swim_log.py` options:

- `--axis`: `auto` (default, the axis the head turns about most), or `gx`, `gy`, `gz`.
- `--mode`: `auto` (default, from the `# tag=...` line in the file), `pool` (low-pass
  at 2.5 Hz plus wall and pause detection) or `openwater` (0.4–2.5 Hz band-pass
  against swell and splash; turn detection off).
- Example for open water: `python3 tools/plot_swim_log.py notes-private/swim_002_ow.csv --mode openwater --hyst 15.0`
