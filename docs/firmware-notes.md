# Firmware notes

Ideas and decisions collected before the firmware project starts. This is input for
its design discussion, not a specification. Items marked **decided** were confirmed by
the user; everything else is a proposal. Ideas for the web app are in
`docs/webapp-notes.md`.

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

## Hardware constraints from the Rev A board

Taken from `hardware/rev-a/README.md` ("Firmware duties") and `hardware/rev-a/parts.md`.

- **Charging while the system runs.** The charger (BQ25101) feeds cell and system
  together and ends a charge only when its output current falls to 10 % of the
  fast-charge current, 9 mA. The display alone draws about 25.6 mA from the battery,
  so with the display on the charge never ends normally; only the charger's 10 h
  safety timer stops it. Below 2.5 V the charger pre-charges at 18 mA, and if the load
  takes more than that the 30 min pre-charge timer ends the charge. So while the Qi
  pad supplies power (QI_PG low) the firmware keeps the load low: display off or
  dimmed after a short time, radio idle.
- **Two-button reset cannot be masked.** Holding LEFT and RIGHT together resets the
  device in hardware after 6.0–9.0 s (about 8 s; TPS3421EG), whatever the firmware
  does. No function may need those two buttons held together.
- **First flash.** The radio module arrives with Raytac's test code; the first SWD
  action is a full chip erase, then bootloader and UICR (README, "Bring-up order").

## Clock

- The app needs sessions with a wall-clock time (see `docs/webapp-notes.md`, "Time
  and synchronisation").
- **Conflict to settle in the firmware design:** the Rev A sleep budget
  (`hardware/rev-a/parts.md`, constraint 12) assumes nRF52840 system-off, in which
  the low-frequency clock and the RTC stop, so the time of day would be lost every
  time the device sleeps. Keeping the time means sleeping in System ON with the RTC
  running from the crystal Y1 instead; that costs roughly 1 to 3 µA more (verify in
  the nRF52840 product specification and measure) and uses up most or all of the
  margin to the 15 µA target (worst case 13.65 µA at 25 °C, `parts.md` constraint 12). The hardware allows both.
- Time stamps inside a session come from the sample counter; the clock is set at
  every Bluetooth connection; after a reset the time is unknown until then.
