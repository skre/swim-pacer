# Rev A enclosure: design

Status: approved by the user on 2026-12-31. Cell size and button forces corrected from data sheets
while planning. Sizes marked "estimate" are hand calculations,
not CAD results.

**Changed on 2027-01-01 at the user's request, so that the shells can also be printed in layers at
home** (details and sizes: `enclosure/rev-a/README.md`): walls of at least 1.6 mm, cover 1.5 mm under
the coil, O-ring 47 × 2 mm, two polyamide screws instead of the hook at the antenna end, 1.6 mm
around the brass inserts, screw heads below the rounded rim. The outline grows to
67 × 51.5 × 16.7 mm. Where the text below differs, this counts.

## Intent

Build the housing for the Rev A board (`hardware/rev-a/`): a small device the swimmer wears
at the side or back of the head **under a swim cap**, operates blind through the cap, and
likes to hold. It should make real pool tests possible and already feel like a product, not
like a prototype. The user orders prints and assembles without fine soldering.

## What the user decided

- Worn at the side or back of the head, under the cap; the cap holds it.
- Equally usable by left- and right-handers.
- No sharp edges; it should feel like a hand-flatterer (a smooth pebble).
- Shape B, "pebble with finger groove": one continuous groove leads the finger to all three
  buttons, a bump marks the middle one.
- Domed front outwards; the back towards the head is **flat** with a broad rounded rim. A
  hollow back was considered and dropped because it adds thickness.
- Battery of 150 mAh, to save thickness.
- No piezo in the first version; vibration is the signal. The pads J6 on the board stay free.
- Small tether eyelet, flush in the outline. No clip. Optional accessory: a wide elastic band.
- First version in a neutral colour; form and function first, signal colour later. Yellow can
  look cheap; the result must look like a quality product.
- Buttons sealed by one soft insert glued into the groove from outside.
- Screws outside the O-ring, accepting about 62 × 48 mm.
- First step: two wear dummies in both candidate sizes.
- Opened from the back (earlier decision, `docs/enclosure-requirements.md`).

## Goals

1. Watertight at 5 m; self-tested at 1 bar overpressure (10 m) before electronics go in.
2. All three buttons found and pressed by feel through a cap, with no press caused by water
   pressure at 5 m or by cap tension.
3. Reopenable without damage: battery, programming pads and test points reachable.
4. Charges through the closed back on a Qi pad.
5. Comfortable under a cap for a full session.

## Non-goals

- Floating (Rev B), signal colour, potting, series production, injection moulding.
- Mounting without cap or band. The band itself is only described here, not designed.
- Changing the Rev A board.

Anti-goals: a housing that seals only once; a boxy look; any step the user cannot do by hand.

## Parts

| Part | Material and process | Function |
|---|---|---|
| Front shell | PA12 (MJF), dyed black or dark grey, vapour smoothed | carries board, window and groove insert; stays closed |
| Window | clear PMMA or PC, 1.5 mm, back-printed or masked black except display and LED | dark band across the front; hides the off-centre display |
| Groove insert | matt, dark; TPU or cast silicone, decided by the button sample (Order of work, 2) | presses and seals the three buttons |
| Inner frame | PA12 or similar | holds the cell clear of the board, supports the board behind the buttons, holds the motor |
| Back cover | as front shell | flat back, O-ring face, thin area under the coil |
| O-ring cord or ring | soft elastomer, about 1.5 mm | single face seal |
| Screws | cover: M2 stainless into brass inserts (user decision, for frequent opening); board: self-tapping | cover screws outside the seal |

## Shape and layout

Coordinates are the board coordinates of `hardware/rev-a/parts.md`, "Mechanical interface",
which stays the binding source for every board-side number.

- **Outline:** superellipse-like (exponent about 3), symmetric left to right, about 62 × 48 mm
  (estimate). The board centre is the device centre, so the middle button sits on the centre
  line. The straight sides offer 9 mm beside the board and need about 9.1 mm for seal and
  screw; the corners offer only about 7 mm. So screws sit on the long sides and the right end,
  never in the corners, and the outline may grow by 1–2 mm. It must not become boxy.
- **Thickness:** about 16.2 mm (estimate, `STACK` in `enclosure/rev-a/scripts/params.py`): front
  6.2 mm above the board (switch, pusher, insert and a 1.2 mm deep groove), board 0.8, parts and
  foam under the cell 1.35, cell 4.5 plus 0.5 for swelling, ferrite and coil about 1.2, free gap
  to the cover 0.6, cover 1.0. A shallower groove saves about 0.5 mm.
- **Window band:** across most of the width, over the display and the status LED. It sits on
  a ledge from outside, flush with the surface, so water pressure seats it. It bends up to
  about 0.25 mm at 1 bar (estimate), so the clearance to the display is at least 0.5 mm. Only
  1.0 mm lies between the panel edge (y 22.5) and a 6 mm button opening (y 23.5): the lower
  window seat overlaps the panel's inactive border (2.1 mm) in front of the glass.
- **Groove:** in a row below the display over the button centres (9.8 / 21.8 / 33.8, 26.5).
  The openings under the insert are at most 6 mm across: at 5 m water pressure adds about
  1.4 N there and at 10 m about 2.8 N, below the switches' 3.92 N. The insert has a raised
  bump over MID and sits below the surrounding surface so a stretched cap does not press it.
- **Eyelet:** right end (away from the antenna), inside the outline, outside the seal.
- **Antenna end** (x ≤ 4.15 and everything left of it): no metal, no ferrite. The cover hooks
  in there with a printed tongue instead of a screw.
- **Board fixing:** three M2 screws from the back through H1–H3 into posts of the front shell,
  plus an unscrewed rest near (40, 3). The posts are at most 4 mm across (copper-free radius
  2.0), too thin for heat-set inserts: self-tapping or tapped holes.
- **Support behind the buttons:** the spots straight behind them hold J2 and the wire pads J7
  and J4, so the inner frame supports the board with small pads beside them, on free board
  only, never on a part, a wire pad or a test point.
- **Cell:** 150 mAh (user decision), at most 27 × 20.5 × 4.5 mm **including its protection board**
  (distributor listings for size 402025 packs; some are 22 mm wide and do not fit), at y 0.5–21,
  with insulating sheet. The frame keeps the plug of J2 off U4. Nothing presses on U2, U4 or U8.
- **Motor:** coin type, 8 mm (10 mm does not fit), below the cell at about x 23–31,
  y 21.5–29.5, carried by the frame.
- **Coil and ferrite:** reference coil TDK WR222230 (22 mm, 0.87 thick), centred on the cell
  as far as the ferrite limit allows; on the cover, wires long enough to fold the cover aside.
- Room for the flex fold, C15/C16, the panel tab rests, the display spacers and the guide pins
  of the programming cable, all as listed in the mechanical interface.

## Approaches

**Buttons.** (A) *Soft insert glued in from outside — chosen.* Water pressure presses it onto
its seat; the risk is the bond, so TPU comes first because it bonds better than silicone.
(B) Soft keypad clamped from inside: no glue, but water pressure lifts it and the frame costs
size. (C) Plungers with small O-rings: best feel, three moving seals, sensitive to sand.
The earlier plan, membranes printed into the shell, is dropped: at 0.6–0.7 mm PA12 and the
switch travel of 0.35 mm they need about 30–50 N (estimate) against the switch's 3.92 N.

**Closing the back.** (1) *Screws outside one O-ring, hook at the antenna end — chosen.* One
seal, even pressure, 3 mm more on each side. (2) Screws through the three board holes, each
with its own seal: smaller (about 56 × 42 mm), but four seals and one corner without a screw.

**Back shape.** (1) *Flat — chosen.* Thinnest, easiest to seal and to charge; it touches a
round head in the middle and may rock a little under the cap. (2) Hollow: 1.5 mm would not match
the head anyway (a head of 80–120 mm radius is 4–6 mm deep over 62 mm) and adds its depth to the
thickness and to the charging distance. (3) Soft pad: comes off for charging. If the flat back
is uncomfortable, the elastic band gets a soft pocket.

## Order of work

1. **Outline study in CAD:** seal, screws and board in one section, so that the dummies have a
   size that can be built.
2. **Wear dummies and button sample,** ordered together. Dummies: the large
   outline and 56 × 42 mm for comparison, both flat and as thick as the device; solid PA12, which
   gives roughly the real weight, worn while swimming at side and back, once bare and once with
   self-adhesive foam on the back. Button sample: a flat
   piece with the groove and three openings over loose switches, to compare insert materials
   and web thickness. Estimates for a 6 mm opening, web
   force plus the switch's 3.92 N: printed TPU 88A (75 MPa), 0.5 mm web, 2 mm pusher about
   11 N; 1 mm silicone (about 3 MPa), 2 mm pusher about 6 N.
   If the large outline is unacceptable, closing method (2) is reopened with the user.
3. **Full CAD model,** checked against the board model for collisions.
4. **Empty test housing:** real parts without electronics. Leak test, repeated opening.
   Improve until it passes.
5. **Fit check with the board,** then the charging test, then the first closed unit, which also
   shows on its display whether water pressure or a cap closes a button.

## Checks that decide

| Check | Pass |
|---|---|
| Leak test 1, empty, overnight in a bucket, dry paper inside | paper dry |
| Leak test 2, empty, 1 bar overpressure under water, 30 min | paper dry, also after 10 open/close cycles |
| Press force through a cap | each button works with a normal thumb press; target at most 10 N |
| No false press | no button closed at 0.5 bar overpressure or under a tight cap |
| Charging through the cover (coil about 2 mm from the pad) | charges on two different pads |
| Bluetooth range closed and worn, above water | usable at 5 m distance |
| Wearing | one full session without a pressure mark that hurts |

## Constraints and risks

- **Thin cover under the coil.** 1 mm PA12 over a free span of 30 mm bends about 0.5 mm at
  1 bar (estimate), over 40 mm about 1.5 mm. The thin area stays as small as the coil allows,
  the rest is thicker or ribbed, and it must never press on the cell. The 0.6 mm gap in the
  stack covers this only for a span up to about 30 mm; the model has to show it.
- **Pressure test at home.** The user has no pressure vessel. Plan: a garden pressure sprayer
  with hand pump, safety valve and a filler opening of at least 56 mm (the device goes in
  endwise, 51.5 × 16.7 mm), filled almost completely with water, only up to its rated pressure and
  at 1 bar for the test, pressure released before opening. A gauge is needed. Fallback without
  margin: lowered on a cord in 4–5 m deep water; the depth reached is then the depth claimed.
- **Bonded joints** (window, insert) depend on the smoothed PA12 surface; tested on the empty
  housing before use.
- **Never charge a unit that has leaked.** Lithium cell in a sealed housing: no metal pressing
  on the cell, room for swelling, NTC on the cell.
- **Size** is dictated by seal and screws; it is what the dummies test.

- **Findings from part 1 for the full model:** the outline is 63 × 49 mm. A screw head ends 1 mm
  from the outline, where a 3 mm back rim has already dropped 0.8 mm: recess the screws or tighten
  the rim there. The seal's left end has no screw between the hook and x = −10.

## Left to the builder

O-ring section and groove, number and place of screws (none at the antenna end), inserts or
tapped bosses, adhesive, wall thicknesses, exact curves, frame details. The model is generated
by a script (build123d, viewed in FreeCAD), takes board dimensions from
`hardware/rev-a/scripts/geometry.py`, and exports STEP and STL to `enclosure/rev-a/`. build123d
needs a newer Python than the repository's `.venv` (3.9), so it gets its own environment.
Licence: `CERN-OHL-S v2`, as for all of `enclosure/`.
