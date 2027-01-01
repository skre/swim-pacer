# Pacer test for the M5StickS3

Gives a tone and a white screen when the stroke rate is over target, and always records the raw data
(50 Hz, same files and serial commands as `m5sticks3-log`, plus `# target_spm=`, `# cue t_ms=` and `# roll_axis=` lines).
With the target off it is a plain logger.

Bench test on 2027-01-01, turned by hand: the cues came when turning fast and stayed away when turning
slowly, and replaying the recording gave the same cues. Not yet tried in water.

The stick may sit on the head any way round: the firmware finds the axis the head turns about most and
follows it. During the first length it is still learning, so a few kicks there may count as strokes.

**Save the recordings before the first flash.** This firmware divides the memory differently (about
29 instead of 9 minutes of raw data); flashing it, or going back to `m5sticks3-log`, erases them.

| Button | Before the swim | While swimming |
|---|---|---|
| A | start | hold 2 s: stop |
| B | short: target off, 15 to 60 per minute | nothing |
| B | hold: `25m`, `50m`, `ow` | nothing |

One stroke is a full roll cycle, left and right arm together: 30 here are 60 arm strokes per minute.
The cue at the start shows that sound and light work. When the memory is full the recording ends and
the pacing goes on.

```sh
pio run -d firmware/m5sticks3-pacer              # build
pio run -d firmware/m5sticks3-pacer -t upload    # flash
```
