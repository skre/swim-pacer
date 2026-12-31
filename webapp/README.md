# Swim Pacer web app

Loads the recordings of the M5StickS3 logger, shows and labels them, computes KPIs, and
exports and shares results. A static page: everything runs in the browser, nothing is uploaded.
Design: `docs/superpowers/specs/2026-12-31-webapp-design.md`.

## Kurzanleitung

1. **Starten:** Doppelklick auf `Swim Pacer starten.command`. Die App öffnet sich in Chrome. Das
   schwarze Fenster offen lassen; schließen beendet die App. Beim ersten Mal dauert es etwas länger
   und braucht Internet.
2. **Laden:** Stick anschließen, „Vom Stick laden“, „Stick auswählen“. Oder CSV-Dateien in das Fenster ziehen.
3. **Beschriften:** Aufnahme links anklicken, rechts einen Abschnitt wählen und sagen, was es war.
   Die Griffe im Bild verschieben Anfang und Ende. Alles wird von selbst gespeichert.
4. **Weitergeben:** „Exportieren“ für PDF, Bild oder Excel, „Teilen“ für eine Datei, die andere in der App öffnen.
5. **Sichern:** Die Aufnahmen liegen nur in diesem Chrome auf diesem Computer. „Alles sichern“ speichert sie als Datei.

**Ohne eigene Aufnahmen ausprobieren:** `demo/swim-pacer-demo.json` in das Fenster ziehen. Die Datei enthält
sieben erfundene Aufnahmen, alle beginnen mit „Demo“ und lassen sich einzeln wieder löschen.

Auf den Stick passen insgesamt etwa 10 Minuten. Wer schnell wendet, sieht mehrere Bahnen als einen
Abschnitt: mit „Hier trennen“ teilen oder die Zahl der Bahnen anpassen.

## Development

```sh
npm ci
npm run dev      # development server
npm test         # unit tests, including the comparison with tools/plot_swim_log.py
npm run check    # types
npm run e2e      # whole app in the installed Google Chrome
npm start        # build and serve on http://localhost:4173
```

The browser stores recordings per address, so `npm start` always uses port 4173; the
development server has its own, separate data.

- `src/lib/`: pure logic without browser access: log parser, detection, sections, KPIs, stick protocol, files.
- `src/adapters/`: the browser's database, Web Serial, files.
- `src/draw/`: canvas drawing. `src/ui/`: Svelte views; `state.svelte.ts` holds the state and all actions.

**Detection** is a port of `tools/plot_swim_log.py`, which stays the reference. To change it: edit
the Python, run `.venv/bin/python tools/make_webapp_fixtures.py` from the repository root, then
change `src/lib/detect.ts` until the tests pass. When real logs exist in `notes-private/`, the
tests compare those too.

**Demo file:** `demo/swim-pacer-demo.json` is made up by `tools/make_webapp_demo.py`; run that again
after a change to the detection or the label format.

**Stick:** the commands and markers in `src/lib/stickProtocol.ts` must match `firmware/m5sticks3-log`.

Heart rate and swim data from Google Health are planned as part 2.
