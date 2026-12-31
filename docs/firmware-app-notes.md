# Firmware and app notes

Ideas and decisions collected before the firmware and app projects start. This is
input for their design discussions, not a specification. Items marked **decided** were
confirmed by the user; everything else is a proposal.

## Order of the projects

**Decided (2026-12-31):** Rev A board, then enclosure and sealing, then firmware. The
web page or app follows the firmware.

## Split between device and app

**Agreed direction:** the device computes only what it needs in the water and stores
compact per-stroke data; the app computes everything else afterwards.

- On the device: stroke detection and current stroke rate (the cue depends on it),
  wall and turn detection, and the few values shown on the display (stroke rate,
  strokes per length, length time, length count).
- Stored per stroke: time stamp, roll amplitude to each side, head pitch; plus every
  turn with its time stamp. A few bytes per stroke, so the 8 MB flash holds hundreds
  of hours. What is not stored cannot be computed later, so store generously.
- In the app: distance per stroke, pace per 100 m, SWOLF, time in zone, fatigue
  drift, stroke-rate consistency, breathing pattern, roll symmetry, glide time, turn
  time and underwater phase, set and rest detection, stroke type, threshold pace,
  comparisons across sessions.
- A raw-data mode (all sensor values at 50 Hz, as the M5StickS3 logger does) for
  development; the flash holds about 2–3 hours of it.

## Metrics by discipline (wish list)

| Discipline | Metric |
|---|---|
| Freestyle | breathing side and rhythm; head lift when breathing |
| Freestyle, backstroke | left/right roll symmetry |
| Breaststroke | glide time per stroke |
| Breaststroke, butterfly | rhythm of head lift and entry |
| All | turn time, underwater phase after push-off, splits and pace consistency, rest times and automatic set detection, stroke-rate consistency within a length |
| Open water | sighting frequency |
| App | threshold pace from a test swim (400 m and 200 m) |

Not measurable with this device: distance and pace in open water (no GPS), speed
within a length, heart rate, power.

## Patterns to detect

1. **In the prototype today, goes into the first firmware:** stroke (one full roll
   cycle), wall pause and turn; from these stroke rate, strokes per length, length
   time.
2. **Reachable with simple rules, proposed for the first app version:** breath and
   breathing side, roll symmetry, push-off and underwater phase, flip or open turn,
   sets and rests, sighting in open water.
3. **Needs labelled recordings:** stroke type (proposed as the first learned
   pattern), breaststroke glide time, drills versus normal swimming, signs of fatigue
   in the movement itself.
4. **Unclear whether head data can show it at all:** body position, quality of the
   pull, kick rhythm.

Levels 2 to 4 have not been tried on any recording yet. Try the level 2 rules on the
existing logs before planning them in.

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

## Training patterns

- Typical session: warm-up, technique, main set, cool-down; the main set is nearly
  always intervals.
- Patterns the device can support: intervals with a send-off time, holding a
  threshold pace, holding a stroke rate (the core use), stroke-rate ladders, stroke
  counting ("golf"), negative split and build, breathing-pattern sets, test swims,
  sprints and underwater phases, long steady open-water swims.
- Two kinds of cue: a continuous beat on every stroke, or a cue only when off target
  (this project's approach). A switchable continuous beat would help for ladders but
  costs much more battery.
- A session programme (a sequence of sections, each with its own target) could be
  put together in the app and loaded onto the device; on the device only choose,
  start and confirm the next section.
- Enough for a start: free swimming with a target stroke rate, and simple intervals
  with a send-off cue.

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
