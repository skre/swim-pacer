# Pacer test for the M5StickS3

Gives the stroke rate by tone and always records the raw data (50 Hz, same files and serial commands as
`m5sticks3-log`, plus `# phase`, `# cue` and `# roll_axis=` lines). Four ways to pace:

| Pace | What it does |
|---|---|
| off (log only) | records, no signal |
| cue if off | tone and white screen when off target: high tone too fast, low tone too slow |
| metronome | a short tick for every arm stroke, without a pause |
| plan | the phases sent by the web app ("Programm planen"), each with its own target and signal |

In a plan, two rising notes announce the next phase, two falling ones its end; the recording goes on.

Metronome, plan and the low tone have only been tested on the computer, not on the stick.
Bench test of the cue when too fast on 2027-01-01, turned by hand: the cues came when turning fast and stayed away when turning
slowly, and replaying the recording gave the same cues. Not yet tried in water.

The stick may sit on the head any way round: the firmware finds the axis the head turns about most and
follows it. During the first length it is still learning, so a few kicks there may count as strokes.

**Save the recordings before the first flash.** This firmware divides the memory differently (about
29 instead of 9 minutes of raw data); flashing it, or going back to `m5sticks3-log`, erases them.

| Button | Before the swim | While swimming |
|---|---|---|
| A | short: start | hold 2 s: stop |
| A | hold: way to pace | |
| B | short: target, 15 to 60 per minute | with a plan: next phase |
| B | hold: `25m`, `50m`, `ow` | nothing |

One stroke is a full roll cycle, left and right arm together: 30 here are 60 arm strokes per minute.
The cue at the start shows that sound and light work. When the memory is full the recording ends and
the pacing goes on.

Serial command besides those of the logger: `PLAN 26:M:300;32:D:0` stores a plan and selects it, `PLAN OFF`
removes it, `PLAN` shows it (format: `firmware/pacer-core/README.md`).

```sh
pio run -d firmware/m5sticks3-pacer              # build
pio run -d firmware/m5sticks3-pacer -t upload    # flash
```
