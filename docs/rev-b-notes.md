# Rev B notes

Wishes and lessons collected while designing Rev A. Nothing here is decided for Rev A.

## Layout

- **Display and buttons both centred on the device.** In Rev A (44 × 30 mm board) the
  button row is centred on the device, but the display sits about 8 mm to one side,
  because the radio module occupies the short end beside it. Centring both needs a
  board about 50 mm long (device about 56 mm), or a different position for the radio
  module. Decided by the user on 2026-12-30: keep 44 mm for Rev A, plan the centred
  arrangement for Rev B.

## Electrical

- **Reverse-polarity protection at the battery connector.** Rev A has none: a cell
  plugged in the wrong way round conducts through Q1's body diode and D2 and reaches
  the charger, the LDO and the display switch (U4, U5, U8). Rev A relies on the
  polarity check in the bring-up (`hardware/rev-a/README.md`, "Bring-up order").
  Rev B: add a series P-FET or another protection, or a keyed battery lead.
- **Keep ≥ 1.5 mm between wire pads and pads of other nets, with a test.** In Rev A
  small parts of other nets sit 0.57–0.9 mm beside the 2 × 3 mm wire pads J4–J7
  (`hardware/rev-a/parts.md`, J4–J7), so a solder bridge can short the 3.0 V rail,
  stop charging or short the Qi coil; Rev A covers this with masking and resistance
  checks only. In Rev B, place the neighbours at least 1.5 mm away and turn
  `test_wire_pad_neighbour_gaps` in `hardware/rev-a/checks/test_placement.py` into a
  "no pad of another net within 1.5 mm of a wire pad" test.

## Enclosure

- **The device should float.** Decided by the user on 2026-12-30 as a Rev B goal, not a
  Rev A requirement. Rough estimate for Rev A (36 × 50 × 14 mm outer, not weighed):
  about 29–30 g against about 22–25 g of displaced water, so it sinks slowly; floating
  needs roughly 5–8 cm³ more enclosed air. This fits the longer Rev B board (see
  Layout): 6 mm more length at a 36 × 14 mm section adds about 3 cm³ of volume, so about
  half of the missing volume comes with the centred layout; the rest from a slightly larger footprint rather than more thickness, which is what
  is felt under a swim cap. Weigh the finished Rev A unit and measure its displacement
  before fixing the Rev B outer size.
