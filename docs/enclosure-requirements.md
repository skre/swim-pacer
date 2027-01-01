# Enclosure requirements (Rev A)

> Where this list and `docs/superpowers/specs/2026-12-31-rev-a-enclosure-design.md` differ,
> the design counts: no clip but a flush eyelet, a soft groove insert instead of printed
> button membranes, a flat back, no piezo in the first version.

Wishes and constraints for the enclosure, collected while the Rev A board was designed.
The enclosure is a separate project that starts once the board placement is final; the
binding numbers (panel outline, button centres, screw holes, heights) are in
`hardware/rev-a/parts.md`, section "Mechanical interface (for the enclosure)".

## From the user

- **Looks.** The enclosure should be visually appealing, not a plain box.
- **Recesses as haptic guidance.** Recessed or raised features that tell the swimmer by
  touch where the buttons are and which way round the device sits, under a swim cap and
  without looking. The middle button gets its own distinct feature.
- **Visual accents for finding a lost device.** High-contrast or signal-coloured
  elements so the device is easy to spot in the water or on the pool floor. Rev A does
  not float (see `docs/rev-b-notes.md`), so in open water colour alone does not save
  it.
- **Clip or strap loop.** A clip or a loop moulded into the enclosure to hold the
  device on the goggle strap or cap and to take a tether (confirmed by the user as
  probably useful; form to be chosen in the enclosure design). It must not sit over
  the antenna end, the Qi coil area of the back cover, or the O-ring seal.
- **Opened from the back.** The front shell (window, button membranes) stays fixed and
  carries the board; a thin back cover with the O-ring is unscrewed. The programming
  pads and test points on the back of the board are then reachable with the cover off
  and the battery, ferrite and coil folded aside.
- **Buttons below the display**, centred on the device; the display sits about 8 mm to
  one side. A dark window band across the full width makes the offset look intended.

## From the design

- Works at 5 m depth: target IP68 at 5 m, self-tested at 1 bar (10 m) for margin
  against dynamic pressure when pushing off the wall.
- Buttons are sealed by thin membranes that are part of the front shell (about
  0.6–0.8 mm PA12, vapour smoothed). Fallback if printed membranes leak or fatigue: a
  separate silicone or TPU keypad clamped under a frame. An empty test print is
  pressure-tested before any electronics go in.
- Back cover thin under the Qi coil (first planned with at most 1 mm, now 1.5 mm for layered prints; charging to be tested), with a stiffened rim so the O-ring
  is compressed evenly.
- The corner of the board farthest from the three screw holes needs a support rib.
- The board is supported from behind along the button row, so that pressing a button
  does not bend it: two ceramic capacitors sit on the front between the middle and
  the right button and could crack if the 0.8 mm board flexes there.
- The battery must not press on the IMU and the chip-scale parts on the back of the
  board: insulating sheet plus a spacer frame or cut-out.
- Coil wires long enough to fold the battery and coil pack aside.

### Board interface details (from `hardware/rev-a/parts.md`)

Coordinates are board-local millimetres in the front view as the user sees it:
origin at the board's top-left corner, display at the top, buttons at the bottom, x to
the right, y down. Seen from the back everything is mirrored left to right.

- **The back cover is the removable part.** The front shell stays fixed and carries the
  board; programming and test points are reached from the back.
- **Metal-free antenna end.** The radio module's antenna is at the left end of the
  board (x ≤ 4.15, over the whole height; on the right when seen from the back).
  Nothing conductive or magnetic there on either side of the board: no screws, threaded
  inserts, battery, coil, ferrite or other metal.
- **Ferrite sheet shape.** The ferrite sheet between coil and battery covers the cavity
  floor from x ≥ 4.15 to the right edge and leaves the antenna end free; it is cut to
  that shape. The coil (22 mm, placed by the enclosure) and the battery area (x 13.3–40.3) lie inside it.
  This replaces the earlier "whole cavity floor" (final review 2026-12-31). Bluetooth
  range with sheet, battery and coil fitted is checked on the first board.
- **Pockets for the programming cable's guide pins.** The Tag-Connect TC2030-NL cable
  presses onto the back of the board; its three guide pins go through holes (Ø 0.99 mm)
  at (5.18, 17.25), (7.22, 17.25) and (6.2, 22.33) and come out at the **front**,
  between the module and the left button. The front shell needs pockets there, or the
  cable can only be used with the board out of the enclosure. The depth the pins and
  the cable's plug body need is not known yet: check with the real cable.
- **LED light path.** The status LED D1 (0603, red) sits on the front at (15.3, 19.4),
  left of the display; the front shell needs a window or light pipe there.
- **Panel tab rests.** The board is broken out of its production panel at two tabs:
  top edge x 16.9–21.9 and left edge y 18.0–23.0. A small rest of each tab stays;
  it is sanded flush, or the enclosure leaves 0.5 mm of room at both places.
- Material and process: PA12 by MJF or SLS, ordered from a print service. Signal
  colours need white SLS PA12 that is dyed, or a painted or inlaid accent; MJF parts
  come grey or dyed black.
