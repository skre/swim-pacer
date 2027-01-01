# Web App, Part 1: Recordings, Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A browser app that loads M5StickS3 recordings, shows and labels them, computes KPIs, and exports and shares results.

**Architecture:** Static page. Pure TypeScript modules (log, detect, sections, metrics, library, stick parser, exporters) without browser access, tested alone; thin adapters for IndexedDB and Web Serial; Svelte views on top. Google data is Part 2.

**Tech Stack:** TypeScript (strict), Vite, Svelte 5, Vitest, Playwright (Chrome), `fake-indexeddb` for tests. No runtime dependency besides Svelte.

**Spec:** `docs/superpowers/specs/2026-12-31-webapp-design.md`. Visual reference: `notes-private/webapp-entwurf.html` (private, never commit or copy its data).

## Global Constraints

- Interface German with "du"; code, comments and docs English; SPDX header `GPL-3.0-or-later`, `2026 Stefan Kremer` in every source file.
- Nothing from `notes-private/` is committed. Test data is synthetic.
- No network request at run time; no fonts, scripts or analytics from elsewhere.
- Raw recording text is stored and exported byte for byte as loaded.
- Detection defaults: axis `gx`, low-pass 2.5 Hz, norm low-pass 1.5 Hz, band 0.4–2.5 Hz, hysteresis 20 dps, refractory 0.45 s, turn 15 dps for ≥ 2 s, segment padding 0.2 s. Match Python to 1 ms.
- KPI definitions exactly as in the spec table; missing basis gives `null`, shown as "–" with the reason.
- Numbers shown with decimal comma. Contrast WCAG AA, everything usable by keyboard, light and dark.
- Never touch `firmware/`. Commit on a branch `webapp/part-1`, not on `main`.

## Review Focus

1. A transfer cut off by a pulled cable: nothing partial is stored, "Stick leeren" stays unavailable (Task 9).
2. Loading the same recording twice, or two different ones both named `swim_001_25m.csv`: first is recognised, second is kept as its own (Task 5).
3. A recording with zero strokes, one sample, or only the header: clear message or empty KPIs, no crash (Tasks 1, 4).
4. Moving a section edge past its neighbour or the end of the recording: clamped, never overlapping or negative (Task 3).
5. Days around midnight, daylight saving and New Year: grouping uses local calendar days (Task 6).

## Files

```
webapp/
  package.json, vite.config.ts, tsconfig.json, index.html, playwright.config.ts, README.md
  src/lib/     log.ts detect.ts sections.ts metrics.ts library.ts stickProtocol.ts exportCsv.ts shareFile.ts format.ts
  src/adapters/ store.ts serial.ts files.ts
  src/draw/    scale.ts tracks.ts (canvas drawing, no state)
  src/ui/      App, Sidebar, StartPage, Recording, KpiTiles, Overview, Tracks, CompareLengths, SectionList, SectionEditor, StickDialog, ExportMenu, Report (.svelte), theme.css, state.svelte.ts
  tests/       *.test.ts, fixtures/ (generated), e2e/app.spec.ts
tools/make_webapp_fixtures.py
```

### Task 1: Project and log parser

**Files:** create the project files, `src/lib/log.ts`, `tests/log.test.ts`; modify `.gitignore` (`node_modules/`, `webapp/dist/`, Playwright output).

**Interfaces, produces:**
```ts
type Tag = string | null
interface Recording { tag: Tag; t: Float64Array /* s */; ax; ay; az; gx; gy; gz; temp: Float64Array }
function parseLog(text: string): Recording            // throws LogError
class LogError extends Error { code: 'empty' | 'columns' | 'number' }
function poolLength(tag: Tag): 25 | 50 | null
function resolveMode(tag: Tag): 'pool' | 'openwater'  // ow, openwater, open_water → openwater; else pool
```

- [ ] **Step 1:** Scaffold with `npm create vite` (svelte-ts), add Vitest; `npm test` runs `vitest run`, `npm run check` runs `svelte-check`.
- [ ] **Step 2: Failing tests** in `log.test.ts`: tag read from `# tag=50m`; `--- FILE x ---` lines, blank lines and other `#` lines skipped; `t` is `t_ms / 1000`; CRLF accepted; header only → `LogError('empty')`; missing `gx` column → `LogError('columns')`; a truncated last line (fewer than 8 fields) is dropped, a non-number elsewhere → `LogError('number')`; one sample parses.
- [ ] **Step 3:** Run `npm test`; expected: fails, module missing.
- [ ] **Step 4:** Implement. Run `npm test && npm run check`; expected: pass, 0 errors.
- [ ] **Step 5:** Commit `feat(webapp): project setup and log parser`.

### Task 2: Detection equal to Python

**Files:** create `tools/make_webapp_fixtures.py`, `src/lib/detect.ts`, `tests/detect.test.ts`, `tests/fixtures/*.csv|*.json`.

**Interfaces, consumes** `Recording`; **produces:**
```ts
interface Detection { strokes: number[]; turns: [number, number][]; filtered: Float64Array; dt: number }
function detect(rec: Recording, mode?: 'pool' | 'openwater'): Detection
function lowpass1(x: Float64Array, dt: number, fc: number): Float64Array
function bandpass(x: Float64Array, dt: number, lo?: number, hi?: number): Float64Array
```

- [ ] **Step 1:** Fixture script imports the functions of `tools/plot_swim_log.py` and writes CSV plus expected JSON (`strokes`, `turns`, every 25th `filtered` value) for: pool with 4 lengths and rests; pool ending in a rest; open water with 0.2 Hz swell; pool with a 300 ms gap in time stamps; a 5-sample file; no motion at all. Seeded noise, so two runs give identical bytes.
- [ ] **Step 2: Failing test:** for each fixture, equal counts, each stroke and turn edge within 0.001 s, `filtered` within 1e-6 relative to a 200 dps full scale. A second test does the same for `notes-private/swim_*.csv` by calling the script with `--check-private` into a temporary folder; it is skipped when none exist.
- [ ] **Step 3:** Run; expected: fails, module missing.
- [ ] **Step 4:** Implement as a direct port, `dt` = median of differences, 0.02 for one sample. `bandpass` computes only the bins between lo and hi (direct sum, O(n × bins)); for n < 8 it returns a copy.
- [ ] **Step 5:** Run; expected: pass. A 10-minute open-water recording must finish in under 2 s; if not, use a mixed-radix FFT.
- [ ] **Step 6:** Commit `feat(webapp): stroke and turn detection, checked against Python`.

### Task 3: Sections, labels, undo

**Files:** create `src/lib/sections.ts`, `tests/sections.test.ts`.

**Interfaces, produces:**
```ts
type Kind = 'kraul'|'ruecken'|'brust'|'delfin'|'lagen'|'beine'|'technik'|'schwimmen'|'pause'|'wende'|'sonstiges'
interface Section { id: string; start: number; end: number; kind: Kind; lengths: number; note: string; source: 'proposed'|'corrected'|'watch' }
interface Labels { version: 1; poolLength: number | null; sections: Section[]; addedStrokes: number[]; removedStrokes: number[]; note: string }
function propose(det: Detection, duration: number, pool: number | null): Labels
function moveEdge(l, id, edge: 'start'|'end', t): Labels;  split(l, id, t);  mergeNext(l, id);  remove(l, id);  add(l, start, end, kind);  update(l, id, patch)
function strokesOf(l: Labels, det: Detection): number[]
function isSwim(k: Kind): boolean      // all except pause, wende, sonstiges
class History { constructor(l: Labels); current; push(l); undo(); redo(); canUndo; canRedo }
```
All editing functions are pure and set `source: 'corrected'`.

- [ ] **Step 1: Failing tests:** turns become `pause`, gaps ≥ 3 s become `schwimmen` (stroke type is unknown to the detection), shorter gaps `sonstiges`; proposal covers the recording without overlap; `lengths` is 1 from 0.4 s × pool length (25 m: 10.0 s → 1, 9.9 s → 0; 50 m: 20 s → 1), 0 for open water; `moveEdge` clamps at the neighbour and at 0 and duration and keeps ≥ 0.2 s; dragging a shared edge moves both sections; `split` outside the section changes nothing, inside gives two whose lengths follow the proposal rule; `add` over existing sections trims them; undo and redo restore exactly, a push after undo drops the redo branch; removed detected strokes and added strokes are reflected, sorted.
- [ ] **Step 2:** Run; expected: fail. **Step 3:** Implement. **Step 4:** Run; expected: pass.
- [ ] **Step 5:** Commit `feat(webapp): sections and labels`.

### Task 4: KPIs

**Files:** create `src/lib/metrics.ts`, `src/lib/format.ts`, `tests/metrics.test.ts`, `tests/format.test.ts`.

**Interfaces, produces:**
```ts
interface Target { spm: number; tolerance: number }
interface Kpis { swimTime: number; distance; spm; strokesPerLength; distancePerStroke; pace100; swolf; drift; inTarget; aboveTarget: number | null }
type Reason = 'no-lengths'|'no-target'|'too-few-lengths'|'no-strokes'|'open-water'
interface KpiResult { values: Kpis; reasons: Partial<Record<keyof Kpis, Reason>> }
function kpis(sections: Section[], strokes: number[], pool: number | null, target: Target | null): KpiResult
function strokeRate(strokes: number[], sections: Section[]): { t: number; spm: number }[]   // breaks between sections
fmtDuration(s) '1:13'; fmtNumber(x, digits) '2,08'; fmtDate(d, now) 'Heute' | 'Gestern' | 'Dienstag, 29. Dezember' (+ year if not the current one)
```

- [ ] **Step 1: Failing tests** with sections 15.7 s / 10 strokes and 20.8 s / 14 strokes at 25 m, one length each: swimTime 36.5, distance 50, spm 39.45, strokesPerLength 12, distancePerStroke 2.083, pace100 73.0, swolf 30.25, drift `null` with `too-few-lengths` (tolerance 0.01). A 6 s section with `lengths: 0` changes swimTime and spm only. Four equal lengths of 20 s with 14, 14, 13, 12 strokes: drift uses floor(n/3), at least 1, whole lengths each end → 36 − 42 = −6. `inTarget` weights each stroke interval by its duration: intervals of 1.5 s and 1.0 s with target 40 ± 2 → 0.6 and above 0.4. No target, no strokes, open water: `null` with the right reason; nothing is ever `NaN` or infinite. A section with `lengths: 2` counts twice in distance and is averaged per length.
- [ ] **Step 2:** Run; expected: fail. **Step 3:** Implement. **Step 4:** Run; expected: pass.
- [ ] **Step 5:** Commit `feat(webapp): KPIs`.

### Task 5: Storage

**Files:** create `src/adapters/store.ts`, `src/adapters/files.ts`, `tests/store.test.ts`.

**Interfaces, produces:**
```ts
interface StoredRecording { id: string /* SHA-256 of raw */; name: string; raw: string; date: string /* ISO */; dateEstimated: boolean; transferId: string; labels: Labels }
interface Settings { target: Target | null; tracks: { id: string; visible: boolean }[]; lastStick: { bytes: number; at: string } | null }
interface Store { add(raw, name, date, transferId): Promise<{ recording: StoredRecording; isNew: boolean }>; list(); get(id); saveLabels(id, l); setDate(ids: string[], date); remove(id); settings(); saveSettings(s); exportAll(): Promise<string>; importAll(json): Promise<number> }
function openStore(name?: string): Promise<Store>
```

- [ ] **Step 1: Failing tests** (`fake-indexeddb`): same content twice → `isNew: false`, labels kept; same name with other content → two entries; raw returned identical including CRLF and missing final newline; `setDate` clears `dateEstimated`; `exportAll` then `importAll` into an empty store gives equal content; import never overwrites existing labels; damaged JSON rejects and changes nothing.
- [ ] **Step 2:** Run; expected: fail. **Step 3:** Implement; call `navigator.storage.persist()` once after the first recording. **Step 4:** Run; expected: pass.
- [ ] **Step 5:** Commit `feat(webapp): local storage and backup`.

### Task 6: List, grouping, start-page numbers

**Files:** create `src/lib/library.ts`, `tests/library.test.ts`.

**Interfaces, produces:**
```ts
interface Entry { id; name; title: string; date: Date; dateEstimated: boolean; duration: number; tag: Tag; kpis: Kpis; lengths: number; strokes: number }
type SortBy = 'date' | 'duration' | 'spm'
function arrange(entries: Entry[], by: SortBy, now: Date): { heading: string | null; entries: Entry[] }[]
function overview(entries: Entry[], period: 7 | 30 | 'all', now: Date): { sessions; swimTime; distance; spm; pace100; distancePerStroke }
function trend(entries: Entry[], kpi: 'spm'|'distancePerStroke'|'pace100'|'swolf', period, now): { day: Date; value: number }[]
```
`title` is "Aufnahme N" from the number in the file name, else the file name. A session is one local calendar day with recordings.

- [ ] **Step 1: Failing tests:** groups newest first, within a day by descending recording number; headings Heute, Gestern, weekday and date; 23:59 and 00:01 fall into different days; 31 Dec and 1 Jan; the day of a daylight-saving change (test runs with `TZ=Europe/Berlin`); sort by duration or stroke rate gives one group without heading, `null` last; overview means are weighted (total strokes / total swim time), not means of means; 7 days includes today and the 6 before; empty input gives zeros and `null`s.
- [ ] **Step 2:** Run; expected: fail. **Step 3:** Implement. **Step 4:** Run; expected: pass.
- [ ] **Step 5:** Commit `feat(webapp): recordings list and overview numbers`.

### Task 7: Shell, start page, recording view

**Files:** create `src/draw/*`, `src/ui/` (App, Sidebar, StartPage, Recording, KpiTiles, Overview, Tracks, CompareLengths, `theme.css`, `state.svelte.ts`), `tests/scale.test.ts`, `tests/e2e/app.spec.ts`.

**Interfaces, consumes** Tasks 1–6; **produces** `state` (selected recording, view window, settings) and `scale.ts`: `toX(t, win, width)`, `toT(x, win, width)`, `zoomAt(win, t, factor, duration)`, `pan(win, dt, duration)` (min 2 s, never outside the recording).

- [ ] **Step 1: Failing tests** for `scale.ts`: round trip, zoom keeps the time under the pointer, limits hold.
- [ ] **Step 2: Failing e2e test** with fixture files: empty app offers both ways to load; opening two CSVs lists them under "Heute" with "Datum geschätzt"; start page shows sessions 1 and the summed swim time; opening a recording shows ten tiles and the tracks Abschnitte, Kopfrollen, Zugfrequenz; "Bahnen vergleichen" shows one row per swim section; correcting the date of one transfer moves both; reload keeps all; a broken file shows a plain German message and leaves the others loaded.
- [ ] **Step 3:** Run `npm run e2e`; expected: fail.
- [ ] **Step 4:** Implement after the visual reference: palette and sizes as CSS variables from it, tile explanations via a button, tracks can be hidden and reordered (saved in settings), canvases redraw on resize and theme change, each canvas has a text alternative. Drop and file picker both work.
- [ ] **Step 5:** Run tests; expected: pass. Take screenshots at 1440 × 980 light and dark and at 1024 wide; compare with the reference and look for clipped text and overlap.
- [ ] **Step 6:** Commit `feat(webapp): start page and recording view`.

### Task 8: Editing sections in the view

**Files:** create `SectionList.svelte`, `SectionEditor.svelte`; modify `Tracks.svelte`, `state.svelte.ts`, e2e test.

- [ ] **Step 1: Failing e2e test:** choose section 1, set "Brust", reload, still "Brust"; drag an edge and see the tiles change; split and merge; set lengths to 2 and distance doubles; click a stroke mark to remove it and the count drops; Cmd/Ctrl+Z and Shift+Cmd/Ctrl+Z; "Zurück zum Vorschlag" asks, then restores; arrow keys move a focused edge by 0.1 s.
- [ ] **Step 2:** Run; expected: fail. **Step 3:** Implement; save 300 ms after the last change and on leaving the page. **Step 4:** Run; expected: pass.
- [ ] **Step 5:** Commit `feat(webapp): edit sections and strokes`.

### Task 9: Loading from the stick

**Files:** create `src/lib/stickProtocol.ts`, `src/adapters/serial.ts`, `StickDialog.svelte`, `tests/stickProtocol.test.ts`.

**Interfaces, produces:**
```ts
function parseListing(text: string): { name: string; bytes: number }[]
class DumpParser { constructor(expected: { name: string; bytes: number }[]); push(chunk: Uint8Array): void; progress: number; done: boolean; error: 'recording'|'mismatch'|null; files(): { name: string; raw: string }[] /* throws unless done */ }
interface StickPort { write(s: string): Promise<void>; read(timeoutMs: number): Promise<Uint8Array | null>; close(): Promise<void> }
async function transfer(port: StickPort, onProgress): Promise<{ name; raw }[]>;  async function clear(port: StickPort): Promise<void>
```
Files are cut by the byte count in `--- FILE name (n bytes) ---`, not by searching the end marker. `LS` has no end mark: the listing ends after 700 ms of silence.

- [ ] **Step 1: Failing tests** with a fake port: two files in random chunk sizes incl. one byte at a time; leading boot text ignored; a leading `/` in names removed; file content containing `--- ` lines survives; stream ends early → rejects, nothing returned; `ERR: Stop recording first.` → `recording`; no answer → "Keine Aufnahmen gefunden oder der Stick antwortet nicht."; `clear` succeeds only on `OK: LittleFS cleared.`
- [ ] **Step 2:** Run; expected: fail. **Step 3:** Implement; open at 115200 baud with DTR on and RTS off. "Stick leeren" is enabled only when every listed file is in the store with equal content, and asks first. The dialog shows how full the stick was (of 1.5 MB) and that it holds about 10 minutes.
- [ ] **Step 4:** Run; expected: pass.
- [ ] **Step 5: With the user and the real stick:** load; compare byte for byte with a `DUMP` split by `tools/split_dump.py`; pull the cable once mid-transfer; try to load while recording. Do not clear the stick unless the user says so there and then. If opening the port restarts the stick, wait for its answer to `LS` before `DUMP`, up to 5 s.
- [ ] **Step 6:** Commit `feat(webapp): load recordings from the stick over USB`.

### Task 10: Export and share

**Files:** create `src/lib/exportCsv.ts`, `src/lib/shareFile.ts`, `ExportMenu.svelte`, `Report.svelte`, tests.

**Interfaces, produces:**
```ts
function sectionsCsv(sections, strokes, pool): string   // BOM, ';', decimal comma, CRLF
interface ShareFile { format: 'swim-pacer-share'; version: 1; name: string; date: string; raw: string; labels: Labels }
function makeShare(r: StoredRecording): string;  function readShare(json: string): ShareFile   // throws ShareError('format'|'version')
```

- [ ] **Step 1: Failing tests:** CSV starts with the BOM, `2,08` not `2.08`, a note with `;`, quotes or a line break is quoted, a note starting with `=`, `+`, `-` or `@` is prefixed with `'`; share round trip is identical; unknown version and foreign JSON are refused with a message; the share file holds no other recording and no settings.
- [ ] **Step 2: Failing e2e test:** exported share file opened in a fresh profile shows the same sections and KPIs; PNG download is not empty; the print view fits A4 and contains title, date, tiles, tracks and section table, no buttons.
- [ ] **Step 3:** Run; expected: fail. **Step 4:** Implement; PDF through the browser's print dialog, PNG from the report's canvas, share menu through `navigator.share` when files are supported, otherwise download. Add "Alles sichern" and "Sicherung laden".
- [ ] **Step 5:** Run; expected: pass. Commit `feat(webapp): export and share`.

### Task 11: Guide and project docs

**Files:** create `webapp/README.md` (English, with a short German start guide), a start command `npm start` that builds, serves on a fixed localhost port and opens Chrome; modify root `README.md`, `CLAUDE.md` (commands, structure, "detection changes go into Python and the port, fixtures regenerated"), `docs/webapp-notes.md` and `docs/firmware-notes.md` (order changed by the user on 2026-12-31).

- [ ] **Step 1:** Write the docs; follow the guide once from a clean clone in a temporary folder.
- [ ] **Step 2:** Run `npm test`, `npm run check`, `npm run e2e`, and `git grep -nE "notes-private/.*(csv|html)" webapp`; expected: all pass, no private data in the tree.
- [ ] **Step 3:** Commit `docs(webapp): guide and project docs`.

## After this plan

Part 2 (own plan): prove Google sign-in from the page, then heart rate, the watch's lengths and time shift. Publishing the page on the internet needs the user's separate yes.
