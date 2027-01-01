# Rev A enclosure: test parts and shell draft

The test parts answer three questions before the real enclosure is ordered: is the size
bearable under a swim cap, is a flat back comfortable, and which insert makes good buttons.
Nothing here has been printed yet, and nothing is proven to be waterproof.

![Overview](out/overview.png)

Design: `docs/superpowers/specs/2026-12-31-rev-a-enclosure-design.md`.

## Draft of the real shells (not for the pool yet)

`draft/` holds front shell and back cover, made by `scripts/draft.py` from `scripts/shells.py`:
67 × 51.5 × 16.7 mm. `opened.step` shows both insides, `section.step` the closed device cut through
the middle button with stand-ins for board, display, switches, cell and coil. The two STL files
already lie the way they are printed.

![Both insides](draft/opened.png)
![Cuts: middle button, coil, metal screws, plastic screws](draft/section.png)

It is built so that a filament printer with a 0.4 mm nozzle can make it (e.g. Bambu Lab P2S, Qidi Q3D):

| What | Size | Why |
|---|---|---|
| Walls outside and beside the seal | at least 1.6 mm | four lines; the dry rib inside the ring has 1.2 mm, beside the screw heads the rounded rim leaves about 0.8 mm |
| Floor over the charging coil | 1.5 mm | thinner leaks easily; whether charging still works has to be tested |
| Plastic around the brass inserts | at least 1.6 mm | room for the heat and the pull |
| Seal | one ring 47 × 2 mm, squeezed by a quarter | a thicker ring forgives more unevenness |
| Closing | eight screws, no hook | a printed hook breaks between its layers |

Still missing: inner frame, window, ribs. Sizes change after the wear test.

**Screws and ring**

| Part | Pieces | Where |
|---|---|---|
| Machine screw M2 × 6, stainless, head at most 3.8 mm wide and 1.4 mm high | 6 | long sides and right end |
| Brass insert M2 × 4, outside 3.6 mm | 6 | in the front shell |
| **Polyamide (nylon)** screw M2.5 × 10, DIN 84, head 4.5 mm | 2, and spares | left end: metal there would disturb the antenna |
| O-ring 47 × 2 mm, soft (60–70 Shore A) | 1, and spares | groove in the cover |

- **Brass inserts:** press them in with an ordinary soldering iron, or drill the holes to 3.7 mm and
  glue them in with epoxy (thread kept free of glue). They end 0.5 mm below the face; nothing may
  stand proud where the seal lies. Try it on a printed test piece first.
- **Plastic screws:** drive a steel M2.5 screw slowly into each of the two holes once, backing it out
  again and again; it forms the thread. Then use only the polyamide screws, tightened gently with
  two fingers on the screwdriver. Replace them when the slot or thread looks worn.
- **Ring:** grease it thinly (silicone grease for EPDM or NBR, never on a silicone ring) and tighten
  all screws crosswise in two rounds.
- The three screws that hold the board cut their own thread in the plastic and are meant to stay in.

**Printing the shells** (starting values, not tested)

- **Front shell on its seal face, cover on its flat back.** The seal face gets smooth from the plate.
  Turn on the slicer's elephant-foot compensation, and do not scratch the face when taking it off.
- ASA (sun and heat) or PETG (easier). **No filament with carbon fibre**: it can disturb radio and charging.
- 0.4 mm nozzle, layers 0.12–0.16 mm, at least 4 walls, 100 % infill, closed chamber for ASA.
- The front shell needs supports inside: under the ceiling and under the three posts and the rest that
  carry the board. Clean the posts so that the board lies flat. The cover's rounded edge may need supports too.
- Layered prints can let water through. Before any electronics go in: seal the outside (e.g. thin
  epoxy, not in the groove, on the seal face or in the threads), then a dive test with dry paper
  inside. A print service (PA12, vapour smoothed) stays the recommendation for the final housing.

## What to print or order

Two ways. The **STEP** files are for a print service (unit **mm**), and Bambu Studio opens them
too; the STL files are a spare.

| File in `out/` | What it is | At home | Print service | Pieces |
|---|---|---|---|---|
| `dummy-large.step` | wear dummy 67 × 51.5 × 16.7 mm, the planned size | PETG or ASA | PA12 MJF, black, vapour smoothed | 1 |
| `dummy-small.step` | wear dummy 56 × 42 × 16.7 mm, for comparison | PETG or ASA | PA12 MJF, black, vapour smoothed | 1 |
| `sample-top.step` | button sample, plate with groove | PETG | PA12 MJF | 1 |
| `sample-base.step` | button sample, base for the switches | PETG | PA12 MJF | 1 |
| `mould-a.step` | casting mould, the half that is filled | PETG | PA12 MJF, vapour smoothed | 3 |
| `mould-b.step` | casting mould, the half pressed on top | PETG | PA12 MJF, vapour smoothed | 3 |
| `insert-tpu-flat.step` | button insert, flat web (optional) | not advised | TPU 88A MJF | 2 |
| `insert-tpu-folded.step` | button insert, folded web (optional) | not advised | TPU 88A MJF | 2 |

The TPU inserts have a web of only 0.5 mm; a service may warn about it or refuse. Start with the
silicone insert, it is the likelier winner, and order TPU only if silicone disappoints.

### Printing at home (any printer that handles PETG, e.g. Bambu Lab A1 mini or P2S)

These are starting values, not tested ones.

- 0.4 mm nozzle, layers 0.12 mm (dummies 0.16 mm is enough), 4 walls.
- **Dummies:** flat back on the plate. The rounded lower edge overhangs at the start; if it gets
  rough, turn on supports there and sand it. In PETG about 75 % infill gives roughly the planned
  48 g for the large one; weigh it.
- **Plate:** groove up. **Base:** pockets up.
- **Mould A:** hollow up. **Mould B:** the side with the three small discs up. Check that both
  faces are flat; sand the outside, not the hollow.

## What to buy

- 5 push buttons Alps Alpine **SKRAALE010** (three are used), as single pieces from a
  distributor; the board's source is LCSC part C84365
- 4 **screws for plastic, 2.0 × 8 mm** (German: Kunststoffschrauben), head at most 3.8 mm wide.
  Not machine screws with M2 thread.
- for the buttons: a 26 g silicone sample in a double cartridge, release spray and tools as listed in [the casting guide](silikontasten-giessen.md) (German)
- self-adhesive foam, 2 mm; thin cord for the eyelet (3 mm hole)
- at hand: small screwdriver, sharp knife, a weight, kitchen scales, swim cap, thin card

## Casting the silicone insert

Step by step, with shopping list and safety notes: [Silikontasten gießen](silikontasten-giessen.md)
(in German). The same insert fits the sample and the shells.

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

The dummies are 16.7 mm thick because the buttons need that height and the cover is 1.5 mm thick. If it feels too thick, say so:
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
.venv/bin/python scripts/draft.py                                     # writes draft/
.venv/bin/python -m unittest discover -s checks -p "test_*.py"        # all checks
```
