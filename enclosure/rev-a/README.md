# Rev A enclosure, part 1: wear dummies and button sample

These parts answer three questions before the real enclosure is designed: is the size
bearable under a swim cap, is a flat back comfortable, and which insert makes good buttons.
Nothing here is waterproof and nothing contains electronics.

![Overview](out/overview.png)

Design: `docs/superpowers/specs/2026-12-31-rev-a-enclosure-design.md`.

## What to order

From a 3D print service. Upload the **STEP** file, unit **mm** (the STL is a spare). The service
quotes the price after the upload.

| File in `out/` | What it is | Material | Finish | Pieces |
|---|---|---|---|---|
| `dummy-large.step` | wear dummy 63 × 49 × 15.5 mm, the planned size | PA12, MJF | black, vapour smoothed | 1 |
| `dummy-small.step` | wear dummy 56 × 42 × 15.5 mm, for comparison | PA12, MJF | black, vapour smoothed | 1 |
| `sample-top.step` | button sample, plate with groove | PA12, MJF | any | 1 |
| `sample-base.step` | button sample, base for the switches | PA12, MJF | any | 1 |
| `insert-tpu-flat.step` | button insert, flat web | TPU 88A, MJF | any | 2 |
| `insert-tpu-folded.step` | button insert, folded web | TPU 88A, MJF | any | 2 |
| `mould-a.step` | casting mould, the half that is filled | PA12, MJF | vapour smoothed | 1 |
| `mould-b.step` | casting mould, the half pressed on top | PA12, MJF | vapour smoothed | 1 |

The TPU inserts have a web of only 0.5 mm. If the service warns about thin walls, order them
anyway: they are a trial. If it refuses, leave them out and tell me; the silicone insert is the
likelier winner.

## What to buy

- 5 push buttons Alps Alpine **SKRAALE010** (three are used)
- 4 self-tapping screws for plastic, **M2 × 8**
- two-component silicone, **Shore A 30–45**, small pack, and a mould release for it.
  Platinum-cure silicone can stay sticky on some printed parts: try one drop on the mould's
  outside first. Tin-cure silicone does not have this problem.
- self-adhesive foam, 2 mm
- thin cord for the eyelet (3 mm hole)

## Casting the silicone insert

1. Spray both mould halves with release agent.
2. Mix the silicone as its instructions say. The insert needs less than half a millilitre.
3. Fill the long hollow of half A to the brim, including the small dent in the middle. Put a
   drop into each of the three small holes of half B.
4. Press B onto A; the two pins find their holes. The surplus runs into the ring groove.
5. Put a weight on it, let it cure, open it, cut off the thin skin at the edge.

## Putting the sample together

1. Lay the three switches into the pockets of the base, round button up.
2. Put the plate on top and drive in the four screws gently.
3. Lay an insert into the groove, bump up. It stays loose, so inserts can be swapped without
   tools. If the edge sticks, trim it with a knife.

## Wear test

Never swim alone for this, and tie the dummy to the goggle strap through the eyelet: it sinks.

Per dummy: at the side and at the back of the head, bare and with foam on the back; first ten
minutes dry, then one swim. Note:

- pressure mark or pain, and where
- does it rock or slip, also at the push-off and turn
- do you find the groove and the middle bump through the cap, with the left and the right hand

## Button test

Put a swim cap over the sample and press each insert:

- does each button click clearly?
- how hard? Lay the sample on kitchen scales and press until it clicks; read the grams.
  The target is at most 1000 g.
- can you tell the middle button from the others by touch?

## What to report back

| Question | Answer |
|---|---|
| Size: large acceptable, or only small? | |
| Flat back: fine bare / only with foam / not at all | |
| Best place: side or back | |
| Groove and bump found through the cap, left and right hand | |
| Grams until click: TPU flat / TPU folded / silicone | |
| Preferred insert | |

The size decides how the back cover is closed. If only the small one is acceptable, the
screws have to go inside the seal, which means more places that could leak.

## Regenerating the files

Everything is generated from `scripts/params.py`, which reads the board's numbers from
`hardware/rev-a/scripts/geometry.py`.

```sh
cd enclosure/rev-a
uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python -r requirements.txt   # once
.venv/bin/python scripts/export.py                                    # writes out/
.venv/bin/python -m unittest discover -s checks -p "test_*.py"        # all checks
```
