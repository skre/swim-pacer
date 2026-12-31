# Rev A enclosure, part 1: wear dummies and button sample

These parts answer three questions before the real enclosure is designed: is the size
bearable under a swim cap, is a flat back comfortable, and which insert makes good buttons.
Nothing here is waterproof and nothing contains electronics.

![Overview](out/overview.png)

Design: `docs/superpowers/specs/2026-12-31-rev-a-enclosure-design.md`.

## Draft of the real shells (for looking at, not for ordering)

`draft/` holds a first draft of front shell and back cover, made by `scripts/draft.py` from
`scripts/shells.py`. `opened.step` shows both insides, `section.step` the closed device cut through
the middle button with stand-ins for board, display, switches, cell and coil. Still missing: inner
frame, window, button insert, ribs. Known flaw: the screw heads cut into the rounded back rim.

The cover is held by six machine screws M2 × 6 in brass inserts M2 × 4 (outside 3.6 mm), so it can be
opened often. Press the inserts in with an ordinary soldering iron, or drill the holes to 3.7 mm and
glue them in with epoxy (thread kept free of glue). Either way they end 0.5 mm below the face, and
nothing may stand proud where the seal lies. Try it on a printed test piece first. The three screws
that hold the board cut their own thread in the plastic and are meant to stay in.
Sizes change after the wear test.

![Both insides](draft/opened.png)

## What to print or order

Two ways. The **STEP** files are for a print service (unit **mm**), and Bambu Studio opens them
too; the STL files are a spare.

| File in `out/` | What it is | At home | Print service | Pieces |
|---|---|---|---|---|
| `dummy-large.step` | wear dummy 63 × 49 × 16.2 mm, the planned size | PETG or ASA | PA12 MJF, black, vapour smoothed | 1 |
| `dummy-small.step` | wear dummy 56 × 42 × 16.2 mm, for comparison | PETG or ASA | PA12 MJF, black, vapour smoothed | 1 |
| `sample-top.step` | button sample, plate with groove | PETG | PA12 MJF | 1 |
| `sample-base.step` | button sample, base for the switches | PETG | PA12 MJF | 1 |
| `mould-a.step` | casting mould, the half that is filled | PETG | PA12 MJF, vapour smoothed | 1 |
| `mould-b.step` | casting mould, the half pressed on top | PETG | PA12 MJF, vapour smoothed | 1 |
| `insert-tpu-flat.step` | button insert, flat web (optional) | not advised | TPU 88A MJF | 2 |
| `insert-tpu-folded.step` | button insert, folded web (optional) | not advised | TPU 88A MJF | 2 |

The TPU inserts have a web of only 0.5 mm; a service may warn about it or refuse. Start with the
silicone insert, it is the likelier winner, and order TPU only if silicone disappoints.

### Printing at home (any printer that handles PETG, e.g. Bambu Lab A1 mini or P2S)

These are starting values, not tested ones.

- 0.4 mm nozzle, layers 0.12 mm (dummies 0.16 mm is enough), 4 walls.
- **Dummies:** flat back on the plate. The rounded lower edge overhangs at the start; if it gets
  rough, turn on supports there and sand it. In PETG about 75 % infill gives roughly the planned
  40 g for the large one; weigh it.
- **Plate:** groove up. **Base:** pockets up.
- **Mould A:** hollow up. **Mould B:** the side with the three small discs up. Check that both
  faces are flat; sand the outside, not the hollow.
- These prints are for trying out only. The final housing should come from a print service:
  layered prints can let water through under pressure.

## What to buy

- 5 push buttons Alps Alpine **SKRAALE010** (three are used), as single pieces from a
  distributor; the board's source is LCSC part C84365
- 4 **screws for plastic, 2.0 × 8 mm** (German: Kunststoffschrauben), head at most 3.8 mm wide.
  Not machine screws with M2 thread.
- two-component silicone, **Shore A 30–45**, small pack, and a mould release for it.
  Platinum-cure silicone can stay sticky on some printed parts: try one drop on the mould's
  outside first. Tin-cure silicone does not have this problem.
- mixing cup, stick and gloves
- self-adhesive foam, 2 mm; thin cord for the eyelet (3 mm hole)
- at hand: small screwdriver, sharp knife, a weight, kitchen scales, swim cap, thin card

## Casting the silicone insert

1. Put the empty halves together once. If a pin is tight, scrape it a little.
2. Spray both halves with release agent.
3. Mix at least the smallest amount the maker allows. The insert itself needs only about 0.3 ml.
4. Fill the long hollow of half A to the brim, including the small dent in the middle. Put a
   drop into each of the three small holes of half B.
5. Press B onto A; the two pins find their holes. The surplus runs into the ring groove.
6. Put a weight on it and let it cure. Open it with a screwdriver in the notch at the end, then
   cut off the thin skin at the edge.

## Putting the sample together

1. Lay the three switches into the pockets of the base, round button up, the metal legs
   pointing along the long side of the base.
2. Put the plate on top and drive in the four screws gently.
3. **Check before inserting anything:** press each switch through its opening with a thin stick.
   Each must click.
   - The plate does not close, or a switch is already pressed: put thin card between plate and
     base, with the openings cut out.
4. Lay an insert into the groove, bump up. It stays loose, so inserts can be swapped without
   tools. If the edge sticks, trim it with a knife.
   - A button clicks only after a very deep press: put a piece of card under that switch.
5. Leave the card in place for all inserts, otherwise the comparison is unfair.

## Wear test

Never swim alone for this, and tie the dummy to the goggle strap through the eyelet: do not count on it floating.

Per dummy: at the side and at the back of the head, bare and with foam on the back; first ten
minutes dry, then one swim. Note:

- pressure mark or pain, and where
- does it rock or slip, also at the push-off and turn
- do you find the groove and the middle bump through the cap, with the left and the right hand

## Button test

Press each insert, first without and then with a swim cap over the sample:

- does each button click clearly?
- how hard? Lay the sample on kitchen scales and press until it clicks; read the grams.
  The target is at most 1000 g. Use the same finger, three presses each, and compare the inserts
  with each other: part of the finger's force lands on the plate, so the scales read a little high.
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

The dummies are 16.2 mm thick because the buttons need that height. If it feels too thick, say so:
a shallower groove or a thinner cell can save about 0.5 mm each.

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
