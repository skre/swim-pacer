# Pacer core

The part of the pacer that needs no hardware: gyro samples in, strokes, stroke rate, lengths and cues
out; and the phases of a swim with their metronome ticks (`src/program.h`). Used by `firmware/m5sticks3-pacer` and meant for the Rev A firmware. Plain C++11, no heap.

- **Strokes** as in `tools/plot_swim_log.py`, but decided live. The axis the head turns about is found
  from the last 15 s of movement, so the device may sit on the head any way round.
- **Rate:** median of the last three stroke intervals; one stroke is a full roll cycle (both arms).
- **Cue:** three strokes in a row more than 2/min over or under target, then at least 10 s of silence.
  It says which way.
- **Plan:** up to 12 phases, each with target, signal and duration, as text `26:M:300;32:D:0`:
  15 to 60 per minute; `M` metronome, `D` cue only when off target, `R` no signal; seconds, 0 = until
  the button is pressed. The metronome ticks for every arm stroke, so twice per roll cycle, also at rests.
- **Length:** counted at a rest of at least 2 s, if there were four strokes before it.

Limits: flip turns without a rest are not seen; kicks may count as strokes in the first length, while
the axis is still being learned; the cue values have not been tried in water. All values are in
`Config` in `src/pacer.h`.

From the repository root:

```sh
.venv/bin/python -m unittest discover -s firmware/pacer-core/tests
```

The tests build `tests/replay.cpp`, which also runs a recording through the core:
`replay LOG.csv pool|openwater TARGET_SPM`.
