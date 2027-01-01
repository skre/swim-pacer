# Swim Pacer web app

Loads the recordings of the M5StickS3 (logger or pacer test), shows and labels them, computes KPIs, and
exports and shares results. Can add heart rate from a Fitbit or Pixel Watch. A static page:
everything runs in the browser, nothing is uploaded; it only reads from Google when the user asks.
Design: `docs/superpowers/specs/2026-12-31-webapp-design.md`.

## Kurzanleitung

1. **Starten:** Doppelklick auf `Swim Pacer starten.command`. Die App öffnet sich in Chrome. Das
   schwarze Fenster offen lassen; schließen beendet die App. Beim ersten Mal dauert es etwas länger
   und braucht Internet.
2. **Laden:** Stick anschließen, „Vom Stick laden“, „Stick auswählen“. Oder CSV-Dateien in das Fenster ziehen.
3. **Beschriften:** Aufnahme links anklicken, rechts einen Abschnitt wählen und sagen, was es war.
   Die Griffe im Bild verschieben Anfang und Ende. Alles wird von selbst gespeichert.
4. **Weitergeben:** „Exportieren“ für PDF, Bild oder Excel, „Teilen“ für eine Datei, die andere in der App öffnen.
5. **Takt vorgeben:** „Programm planen“ legt Phasen mit Zugfrequenz, Signal und Dauer fest und lädt sie
   auf den Stick (braucht die Pacer-Firmware). Nach dem Schwimmen zeigt die Aufnahme je Phase Ziel und geschwommenen Takt.
6. **Sichern:** Die Aufnahmen liegen nur in diesem Chrome auf diesem Computer. „Alles sichern“ speichert sie als Datei.

## Puls und alte Schwimmtrainings von Google

„Von Google holen“ liest die Schwimmtrainings deiner Uhr oder deines Bands mit Puls und Bahnen. Sie
stehen danach als eigene Einträge in der Liste. Bei einer Aufnahme vom Stick holt „Uhr oder Route hinzufügen“ das
passende Training dazu; der Regler darunter schiebt beides übereinander. Die Anmeldung gilt etwa eine
Stunde. Beim Teilen und Exportieren bleibt der Puls weg, solange du ihn nicht ankreuzt;
in „Alles sichern“ ist er enthalten.

In der Übersicht kommen Schwimmzeit, Strecke, Tempo und Puls dann vom ganzen Training, auch wenn der
Stick nur kurz lief. Zugfrequenz, Weg pro Zug und SWOLF kommen vom Stick.

Zuerst wählst du den Zeitraum, danach filterst du die gefundenen Trainings nach Becken oder Freiwasser,
Gerät und Dauer. Puls, Bahnen und Route lassen sich einzeln an- und abwählen. Ein Training, das schon da
ist, kannst du noch einmal holen, um etwas zu ergänzen; der Rest bleibt erhalten.

**Route im Freiwasser:** Uhren und Bänder zeichnen beim Schwimmen oft keine Route auf. Zuverlässiger ist
ein Handy in der Schwimmboje: mit einer Sport-App aufzeichnen, als GPX-Datei exportieren und die Datei in
die App ziehen. Sie kommt zum Training derselben Zeit; gibt es keins, wird sie ein eigenes Training. Holst
du das Training von Google erst danach, bekommt es die Route auch, und die Übersicht zählt beide nur
einmal. Das eigene Training aus der Datei kannst du dann löschen. Hat Google selbst eine Route, erscheint „Route von Google holen“.
Aus der Route schätzt die App Strecke, Tempo und Weg pro Zug. Fehlt ein Teil der Route, steht der Anteil
der Zeit dabei, und das Tempo gilt nur für diesen Teil. Nach dem Ort fragt Google
erst, wenn du dort eine Route holst. Auch die Route wird nur geteilt, wenn du sie ankreuzt; in „Alles sichern“ ist sie enthalten.

**Einmalig einrichten** (Google Cloud Console, mit dem Google-Konto der Uhr):

1. Ein Projekt anlegen und darin die „Google Health API“ aktivieren.
2. Unter „Google Auth Platform“ den Anmeldedialog auf „Extern“ und „Test“ stellen und das eigene Konto
   als Testnutzer eintragen.
3. Einen OAuth-Client vom Typ „Webanwendung“ anlegen, autorisierte JavaScript-Quelle: `http://localhost:4173`.
4. Im Ordner `webapp` eine Datei `.env.local` anlegen, mit der Client-ID (nicht dem Clientschlüssel):
   `VITE_GOOGLE_CLIENT_ID=….apps.googleusercontent.com`. Danach die App neu starten.

## Ausprobieren

**Ohne eigene Aufnahmen ausprobieren:** `demo/swim-pacer-demo.json` in das Fenster ziehen. Die Datei enthält
sieben erfundene Aufnahmen, alle beginnen mit „Demo“ und lassen sich einzeln wieder löschen.

Auf den Stick passen insgesamt etwa 29 Minuten mit der Pacer-Firmware, etwa 9 mit der reinen Aufnahme-Firmware.
Wie herum du ihn am Kopf trägst, ist egal: Die App findet die Drehachse selbst. Wer schnell wendet, sieht mehrere Bahnen als einen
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

**Stick:** the commands and markers in `src/lib/stickProtocol.ts` must match `firmware/m5sticks3-log` and
`firmware/m5sticks3-pacer`. The pacer's `# phase` and `# cue` lines are read in `src/lib/log.ts`; the limits
and the text of a plan in `src/lib/plan.ts` must match `firmware/pacer-core/src/program.h`.

**Google:** `src/adapters/google.ts` signs in and reads, `src/lib/googleHealth.ts` turns the answers into
workouts, `src/lib/watch.ts` holds everything that does not depend on Google, including the proposal
for where a recording lies in a workout. `src/lib/route.ts` reads a GPS route and estimates metres from it, `gpx.ts` does the same for files;
no map is shown, because loading one would tell its provider the place. `npm run e2e` imitates Google; it needs no account.
