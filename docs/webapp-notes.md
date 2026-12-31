# Web app notes

Ideas and decisions for the web app, collected before that project starts. This is
input for its design discussion, not a specification. Items marked **decided** were
confirmed by the user; everything else is a proposal. The split of work between
device and app, the metrics and the patterns to detect are in
`docs/firmware-notes.md`.

## When

**Decided (2026-12-31, replaces the earlier "not now"):** before the firmware, so that it
serves the tests with the M5StickS3. The first version is designed in
`docs/superpowers/specs/2026-12-31-webapp-design.md`; what is below and not in it stays an idea.

## What it is for

1. **Labelling view** (first version): a waveform view of a recording in which
   sections are marked and named.
2. **Session view for the swimmer:** the same view, zoomed to lengths, strokes,
   breaths and turns, with the metrics of the session.
3. **Transfer from the device** by Bluetooth, and putting together session programmes
   that are loaded onto the device.
4. **Tips on the last sessions** from a language model, later.

## Labelling recordings

**Agreed direction:** recordings get labels for sections, in addition to the one tag
per file (`25m`, `50m`, `ow`) the logger writes today.

- Three levels: whole session (one line of notes), section (time range plus what was
  swum), single event (for example one breath; only with video or semi-automatically:
  a rule proposes, a person confirms samples).
- Sources of labels: a note written after the session and matched to the detected
  rests; a marker set with the middle button while swimming (a time stamp in the
  recording, for example at every change of stroke); a planned programme the device
  already knows; video from the pool deck for a few lengths.
- Raw data stays untouched. Labels live in a small companion file per recording
  (time ranges and names), kept private next to the logs in `notes-private/`.
- From now on: note for every M5StickS3 recording what was swum, in order, with the
  stroke type.

## Labelling tool: a waveform editor

User idea (2026-12-31): label recordings in something like a wave editor: the sensor
traces as waveforms over time, with marked and named regions.

- This is the usual way to label time series. Detected strokes, turns and rests are
  drawn as proposed regions; the person corrects and names them.
- **Decided (2026-12-31):** an own view as a web app from the start, because it is
  easier to use than a detour through an audio editor. (Considered and not chosen as
  the start: exporting the traces as a multi-channel WAV file and labelling them in
  an audio editor with a label track.)
- First version works on the CSV files of the M5StickS3 logger, locally in the
  browser, without Bluetooth and without a server: open a file, see the traces, see
  the detected strokes, turns and rests as proposed regions, correct and name them,
  save the companion file. The detection must give the same results as
  `tools/plot_swim_log.py`.
- The same view later becomes the session view for the swimmer (zoom into a length,
  see strokes, breaths and turns) and gets the Bluetooth transfer from the device.
## Web page or app

- The device transfers stored sessions by Bluetooth once it is out of the water;
  Bluetooth does not work under water.
- A web page with a direct Bluetooth connection is the least effort and needs no app
  store. It works in Chrome on Android and on a computer, not on the iPhone. A native
  app is needed for the iPhone and costs far more work. The `webapp/` directory is
  reserved for this.
- One hour of raw data is just under 3 MB.

## Heart rate and power

- ANT+ is not needed and would not help: 2.4 GHz radio, Bluetooth and ANT+ alike,
  reaches only a few centimetres under water.
- Proposed: the watch or swim strap records on its own, and the app lays its heart
  rate over the pacer's data afterwards (import). No hardware change.
- Alternatives: an optical sensor on the goggle strap a few centimetres away by
  Bluetooth (needs a test), or a heart-rate sensor in the device itself (new board
  and enclosure, Rev B at the earliest).
- No common standard for swimming power is known. Distance per stroke together with
  pace, and heart rate if available, is the substitute.

## Machine learning and AI tips

- Two different things: pattern recognition on raw data (needs many recordings with
  known content) and a language model that turns the findings of the last sessions
  into readable tips (needs only the metrics). They are meant to work together.
- In order of effort: (1) without learning: drift, asymmetry and change against the
  swimmer's own average; (2) with a little labelling: stroke type, breaths, turn
  type; (3) with a lot of labelling: real technique assessment, a research project.
- A model trained on one swimmer's data works for that swimmer only.
- The language model needs a small server that holds the access key; the key must
  not be in the web page. Training data leaves the device, so this belongs in the
  privacy notice and must be optional.
- The sensor sits on the head: it sees roll, head position, rhythm and breathing
  well, but neither the arm pull nor the kick directly.


## Integration with Garmin and others

Not needed for the app to be useful; it becomes interesting for heart rate (see
above) and for swimmers who keep their training log elsewhere. **Decided
(2026-12-31): step 1 is enough.** The further steps are listed for later:

1. **File import and export, no partner needed.** Import an activity file exported
   from the watch maker's portal (FIT, TCX) to lay heart rate and lap times over the
   pacer's data; export the pacer's sessions as CSV or FIT.
2. **An open platform as a bridge.** A training platform with a public programming
   interface already collects the activities of most watch brands; one integration
   there covers many devices. Needs a server for the login flow.
3. **Direct interfaces of the watch makers.** These usually need an application to a
   developer programme and are aimed at companies; check the terms before planning
   on them.
4. **Phone health stores** (Apple Health, Health Connect) are reachable only from a
   native app, not from a web page.

Terms, limits and access rules of these services change; verify them when the web
app is designed.

## Time and synchronisation

Laying a watch's heart rate over the pacer's data needs both on one time line.

- **Coarse alignment by the clock.** The device keeps time from its 32.768 kHz
  crystal (±20 ppm, about 2 seconds per day). Every Bluetooth connection to the app
  sets the device clock from the phone or computer, and the app records the offset it
  found, so earlier sessions can be corrected afterwards.
- **Fine alignment by events.** Both devices see the same turns and rests; the app
  shifts the watch data until they match. A few seconds of clock error are then
  harmless. A manual shift in the waveform view is the fallback.
- **Inside a session** time comes from the sample counter, not from the clock, so
  setting the clock never tears a recording.
- **Stored as UTC** with the time zone added by the app.
- **Unknown time.** After a reset or an empty battery the device does not know the
  time. Sessions recorded then are marked "time unknown" and get their date at the
  next connection (counted back from the running counter) or from the user.

## Data donations for better models (idea, 2026-12-31)

Raised by the user: offer a server where swimmers can donate recordings to improve the models,
privacy-compliant and anonymous. Proposal, not decided:

- **Useful, but late.** Models need many swimmers, strokes and paces. First collect files from a
  few people with written consent, without a server, and see how much more data helps.
- **"Anonymous" is hard to promise.** Movement patterns are individual, and date, place or an
  account make people identifiable again; training data may count as health data. Plan for
  pseudonymous data with consent, access and deletion (GDPR), not for "anonymous".
- **In the app:** opt-in, off by default; show exactly what is sent; remove name, place and
  calendar date on the user's own device, keep only relative times and coarse details that the
  model needs (stroke, pool length, roughly the level).
- **Server only once there are users:** in the EU, minimal data, a deletion code instead of an
  account, separate consent for publishing a data set. Legal review before launch.
