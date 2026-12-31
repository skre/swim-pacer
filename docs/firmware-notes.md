# Firmware notes

Ideas and decisions collected before the firmware project starts. This is
input for their design discussions, not a specification. Items marked **decided** were
confirmed by the user; everything else is a proposal.
Ideas for the web app are in `docs/webapp-notes.md`.

## Order of the projects

**Decided (2026-12-31):** Rev A board, then enclosure and sealing, then firmware. The
web page or app follows the firmware. The user wants the hardware including the
enclosure finished first; the web app is not pulled forward, its ideas are collected
in `docs/webapp-notes.md`.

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

