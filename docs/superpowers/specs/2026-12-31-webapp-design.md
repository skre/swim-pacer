# Web app, first version: design

Status: approved by the user on 2026-12-31, with start page, grouping by date and KPIs added on request. Background and later ideas: `docs/webapp-notes.md`.

## Intent

The user tests with the M5StickS3 logger now, before the Rev A device exists. The app
turns those recordings into something to look at, label, export and pass on. Labels
also become the material for better detection (stroke type, breathing) later.

**Goals:** load recordings without a terminal; see and correct what was detected; get
the numbers per section; add heart rate from a Pixel Watch or Fitbit Air; export and
share. The person using it is not a programmer. The interface language is German.

**Not in this version:** Bluetooth to the Rev A device, session programmes, AI tips,
accounts, a server, sharing by link, an iPhone or native app.

**Must not happen:** a recording is changed or lost; health data leaves the computer
without the user doing it; numbers differ from `tools/plot_swim_log.py`.

## Decisions by the user (2026-12-31)

- The app comes before the firmware and is used with the M5StickS3.
- Results can be exported and shared.
- Signing in with Google is fine. The stick's firmware stays as it is.
- The look is modern, in the direction of Apple and Salesforce.

## Approaches

1. **Static web page, everything in the browser (chosen).** No running cost, no accounts,
   recordings stay local. Sharing works by file, not by link.
2. Web page with a server: links and sync between devices, but cost, upkeep and duties for
   storing health data.
3. Native app: works on the iPhone, far more work, and USB to the stick is harder.

## What the user sees

A start page, and one window per recording: recordings on the left; the chosen recording in the middle; its sections on
the right. A mock-up was shown together with this document.

- **Start page ("Übersicht").** For a chosen period (7 days, 30 days, all): number of sessions,
  swim time, distance, mean stroke rate, mean pace, mean distance per stroke; a trend chart with
  one point per day for a chosen KPI; below it the latest recordings. An empty app shows the
  two ways to load a recording instead.
- **Recordings list.** Grouped by day ("Heute", "Gestern", then the date), newest first; can be
  sorted by date, duration or stroke rate instead (then without groups). The logger stores no
  date: the app takes the day of loading, marks it "Datum geschätzt", and the user can correct it for one
  recording or for all of one transfer. A matched Google workout sets date and time.
- **Load.** "Vom Stick laden" reads all recordings over USB; opening or dropping CSV files
  works too. A recording already present is recognised by its content and not added twice.
- **Overview.** The whole recording as a strip with a movable window.
- **Tracks (user's idea, 2026-12-31).** Below it, as in a recording studio, one track per kind
  of data on a shared time line: sections, head roll with stroke marks, stroke rate, heart
  rate, the watch's lengths. More can be added (other axes, temperature); each can be hidden and
  reordered. Dragging the heart-rate or watch track sideways sets its time shift; both move together.
- **Compare lengths.** A second view puts the swim sections under each other, all starting at
  zero and on the same scale, to compare rhythm, stroke count and time.
- **Sections.** Swim, wall and rest sections are proposed from the detection. The user moves
  edges, splits, merges, deletes, adds, and names them: Kraul, Rücken, Brust, Delfin, Lagen,
  Beine, Technik, Pause, Wende, Sonstiges, plus a free note. Strokes can be added or removed.
  Undo and redo. "Zurück zum Vorschlag" restores the detection. Everything saves itself.
- **KPIs** for the recording and per section, defined below.
- **Export.** Report as PDF (print) and PNG; section table as CSV that German Excel opens
  directly (semicolon, decimal comma, UTF-8 with BOM).
- **Share.** One file with recording and labels that another person opens in the app. Heart
  rate is included only if ticked; the default is off. On devices with a share menu the app uses it.

## KPIs

A stroke is one full roll cycle (both arms), as in the detection. Pauses never count.

| Shown as | Definition |
|---|---|
| Schwimmzeit | sum of the swim sections |
| Strecke | lengths × pool length |
| Zugfrequenz | strokes per minute of swim time |
| Züge pro Bahn | strokes / lengths, whole lengths only |
| Weg pro Zug | pool length / strokes per length; push-off and glide are included, so it is an upper bound |
| Tempo | time per 100 m |
| SWOLF | seconds + strokes, per length |
| Ermüdung | stroke rate of the last third of the lengths minus that of the first third; from 3 lengths |
| Im Zielbereich | share of swim time with the stroke rate at or below target + tolerance; the time above it is shown too |
| Puls | mean and highest, when heart rate is present |

- **Target** stroke rate and tolerance (default 2) are set by the user; without a target the tile asks for one.
- **Lengths per section** are editable. Proposal: 1 for a swim section lasting at least 0.4 s per metre of
  pool length (10 s for 25 m), otherwise 0, shown as "Teilstück". The existing recordings contain
  sections of 6 to 10 s, which cannot be full lengths. Partial sections count for time and stroke
  rate only.
- A KPI without a valid basis shows "–" with the reason, never a zero. Open water shows only swim
  time, stroke rate, target zone and heart rate.
- Each tile explains its KPI in one sentence on demand.

## Look

System font, white and light-grey surfaces, one blue accent, rounded cards, few lines, large
numbers, calm motion. Dark mode follows the system. Section colours are distinguishable for
colour-blind people and always come with a name. Usable by keyboard; contrast WCAG AA.

## How it is built (my calls)

- TypeScript, Vite and Svelte in `webapp/`; traces drawn on canvas; no chart library.
  Tests with Vitest, one end-to-end run in Chrome with Playwright. Licence GPL-3.0-or-later.
- Runs in Chrome and Edge on a computer. Other browsers can open files but not the stick; the app says so.
- **Modules:** `log` (parse CSV), `detect` (signal processing), `stick` (USB), `sections`
  (labels and undo), `metrics`, `library` (dates, groups, overview), `google` (sign-in and data), `align` (time shift), `store`
  (browser database), `export`, and the views. Only `stick`, `google` and `store` touch the outside.
- **Detection** is a port of `load_log`, `lowpass_1pole`, `bandpass_fft`, `detect_turns`,
  `detect_strokes` and `resolve_mode` with the same defaults. A Python script writes expected
  results for synthetic recordings (pool, open water, gaps, stray marker lines) into the test
  data; the port must match strokes and turns to 1 ms. The private recordings are compared
  too when present, never committed.
- **Stick:** sends `LS` and `DUMP` at 115200 baud and parses the existing `--- FILE … ---`
  markers by byte count. A transfer is kept only if every file has its full length. Errors
  ("recording is running", cable pulled) are shown in plain words. "Stick leeren" (`CLEAR`)
  appears only after a complete, saved transfer and asks first.
- **Storage:** browser database (IndexedDB) with the raw text unchanged and labels beside it.
  Because clearing browser data deletes it, the app requests persistent storage and offers
  "Alles sichern" as one file.
- **Label file** (`.swimlabels.json`, version field): recording name and checksum, date and whether it is estimated, pool length,
  sections (start, end, type, lengths, note, source: proposed, corrected or watch), stroke corrections,
  heart-rate shift. The share file is this plus the raw text.

## Heart rate and swim data from Google

- Google Health API v4, called straight from the page. Tested on 2026-12-31: the service
  allows calls from a browser page (CORS preflight 200 for a localhost origin).
- Sign-in with Google's browser token flow; the token lives about an hour, in memory only.
  Google's guide describes only a server flow, so **this is the first thing to prove**, before
  anything else of the Google part is built. If it fails: a small local helper, decided with the user.
- Read-only scopes `googlehealth.activity_and_fitness.readonly` and
  `googlehealth.health_metrics_and_measurements.readonly`.
- Read: the swim workout (`exercise`), heart rate (`heart-rate`, stored at up to one value per
  second) and `swim-lengths-data`: start, end, stroke type and stroke count of each length.
  The lengths are offered as label proposals; they never overwrite a corrected section.
- **Not confirmed by Google's documentation:** that heart rate is delivered for swims, and from
  both devices. A real swim decides. Without heart rate the app works in full.
- The user creates a Google Cloud project and client ID once (guide in German). The app stays in
  test mode (at most 100 invited people); public use would need Google's review.
- **Time line.** The stick stores no clock time. The user picks the workout; the app proposes the
  shift that best matches rests and lengths, and the user can drag the heart-rate curve. No good
  match means no automatic shift, and the app says so.

### Proven on 2026-12-31, and what follows from it

- The browser token flow works (Google's own sign-in script, loaded only when the user connects).
  So does reading `exercise`, `heart-rate` and `swim-lengths-data`.
- The user's Fitbit Air delivered heart rate for swims every 1 to 3 seconds without a gap, and
  27 to 72 lengths or parts per swim, but no stroke types. Whether the values are right in water is open.
- **Added on request:** swims from Google become entries of their own (date, duration, heart-rate
  curve, the watch's lengths). They count as sessions and swim time in the overview, except when
  attached to a stick recording, so nothing counts twice. They have no stroke rate.
- A recording keeps its own copy of the attached swim. Attaching sets the recording's date and time.
- The client ID comes from `webapp/.env.local` (`VITE_GOOGLE_CLIENT_ID`), which is not committed.
- Not built yet: taking over the watch's lengths as sections; location and route for open water
  (scope `googlehealth.location.readonly`), to be asked for per swim and left out when sharing.

## Limits to state in the app

- The stick holds about 10 minutes in total (1.5 MB at 2.7 kB/s). The app shows how full it was
  at the last transfer.
- A wall contact counts only if the head is quiet for 2 seconds. Quick turns are not found, so
  several lengths can appear as one; the user splits them, or the watch's lengths do.

## Where it runs

During development on the user's computer. Publishing it as a page of the public GitHub project
gives a fixed address without installation; recordings still stay in the browser. That step
needs the user's separate yes.

## Order of work

1. Load files, traces, detection equal to Python. 2. Sections, KPIs, saving, list and start page.
3. Stick over USB (tested with the real stick). 4. Export and share. 5. Google proof, then heart rate
and lengths, in a plan of its own.
Each step is usable on its own.
