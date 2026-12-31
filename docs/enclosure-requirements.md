# Enclosure requirements (Rev A)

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
- Back cover at most 1 mm thick under the Qi coil, with a stiffened rim so the O-ring
  is compressed evenly.
- The corner of the board farthest from the three screw holes needs a support rib.
- The board is supported from behind along the button row, so that pressing a button
  does not bend it: two ceramic capacitors sit on the front between the middle and
  the right button and could crack if the 0.8 mm board flexes there.
- The battery must not press on the IMU and the chip-scale parts on the back of the
  board: insulating sheet plus a spacer frame or cut-out.
- Coil wires long enough to fold the battery and coil pack aside.
- Material and process: PA12 by MJF or SLS, ordered from a print service. Signal
  colours need white SLS PA12 that is dyed, or a painted or inlaid accent; MJF parts
  come grey or dyed black.
