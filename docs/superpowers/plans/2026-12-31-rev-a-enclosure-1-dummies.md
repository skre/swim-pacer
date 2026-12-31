# Rev A Enclosure, Part 1: Outline, Wear Dummies, Button Sample

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Prove by calculation that board, seal and screws fit the outline, and produce print files for two wear dummies and a button sample that the user can order and test.

**Architecture:** A small build123d package in `enclosure/rev-a/`. `params.py` holds every number and takes the board's from `hardware/rev-a/scripts/geometry.py`; `outline.py` does plain 2D maths; `dummies.py` and `button_sample.py` build solids; `export.py` writes the files. Checks are `unittest`, as in `hardware/rev-a/checks`.

**Tech Stack:** Python 3.12 (uv), build123d 0.15.0, unittest.

**Spec:** `docs/superpowers/specs/2026-12-31-rev-a-enclosure-design.md`

**Scope:** steps 1 and 2 of the spec's "Order of work". The full CAD model, the empty test housing and the fit check get their own plan, because the size and the insert material depend on what the user finds with these parts. Do not start them here.

## Global Constraints

- Outline symmetric left to right, superellipse-like, "must not become boxy": exponent at most 3.2. About 62 × 48 mm, may grow by 1–2 mm: at most 64 × 50 mm.
- Thickness about 15.5 mm. Back flat with a broad rounded rim. No sharp edges.
- "So screws sit on the long sides and the right end, never in the corners."
- No metal in board x ≤ 4.15 "and everything left of it".
- Button centres 9.8 / 21.8 / 33.8, 26.5 (board coordinates); openings at most 6 mm across; bump over MID.
- Eyelet at the right end, inside the outline, outside the seal.
- Neutral colour. English code and docs. SPDX header `CERN-OHL-S-2.0`, holder Stefan Kremer, in every new source file.
- Read `geometry.py`, never change anything under `hardware/`.
- Leave `firmware/m5sticks3-log/src/main.cpp.bak` alone. Do not push. Place no orders and upload nothing.
- Device frame used by all code: origin at the board centre, x right and y **up** seen from the front, z = 0 at the outer back face, +z towards the front. `x = bx − 22`, `y = 15 − by`.

## Review Focus

1. The board data changes later: the enclosure must follow or fail a check, not silently keep old numbers → Task 1, `test_board_numbers_come_from_geometry`.
2. Mirrored parts: LEFT and RIGHT or the eyelet end up swapped → Task 2, `test_not_mirrored`.
3. A print service reads STL without units or rejects an open mesh → Task 4, `test_exports_reimport`.
4. An edge that is sharp only at one spot (eyelet, end of the groove) hurts under a cap → Task 2, `test_no_sharp_outside_edges`.
5. Print tolerance ±0.3 mm makes the switches or inserts jam in the button sample → Task 3, `test_pockets_have_clearance`.

---

### Task 1: Numbers and outline study

**Files:**
- Create: `enclosure/rev-a/requirements.txt` (`build123d==0.15.0`), `enclosure/rev-a/scripts/params.py`, `enclosure/rev-a/scripts/outline.py`, `enclosure/rev-a/checks/test_outline.py`
- Delete: `enclosure/.gitkeep`

**Interfaces:**
- Consumes: `geometry.py`: `BOARD_W, BOARD_H, CORNER_R, HOLES, PLACEMENT["SW1".."SW3"]` (first two values are x, y), `ANT_KEEPOUT`.
- Produces, `params.py`: `to_device(bx: float, by: float) -> tuple[float, float]`; `Outline = NamedTuple(a: float, b: float, n: float)` (half axes, exponent); `LARGE: Outline`, `SMALL = Outline(28.0, 21.0, 3.0)`; `THICKNESS = 15.5`; `BUTTONS: dict[str, tuple[float, float]]` with keys `LEFT, MID, RIGHT`; `EYELET: tuple[float, float]`; `SCREWS: list[tuple[float, float]]`; budget constants below.
- Produces, `outline.py`: `points(o: Outline, k: int = 96) -> list[tuple[float, float]]`; `board_gap(x: float, y: float) -> float` (signed distance from the board's rounded rectangle, positive outside); `min_gap(o: Outline) -> float`; `screw_room(o: Outline, sx: float, sy: float) -> float` (distance from the screw centre to the outline).

Budgets in mm, measured outwards from the board edge: clearance 0.5, inner land 1.0, groove 2.0 (1.5 mm ring), outer land 0.8, wall 1.0, back-rim rounding 1.5. Sum without screw: 6.8. Screw head 3.8, wall outside a screw head 1.0. A screw centre is therefore at least 0.5 + 1.0 + 2.0 + 0.8 + 1.9 = 6.2 from the board and at least 2.9 from the outline.

- [ ] **Step 1: Create the environment**

```sh
cd enclosure/rev-a && uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python -r requirements.txt
```
`.venv/` is already ignored by the root `.gitignore`.

- [ ] **Step 2: Write the failing tests** in `checks/test_outline.py`

```python
def test_board_numbers_come_from_geometry(self):
    self.assertEqual(P.to_device(g.BOARD_W / 2, g.BOARD_H / 2), (0, 0))
    for name, ref in (("LEFT", "SW1"), ("MID", "SW2"), ("RIGHT", "SW3")):
        self.assertEqual(P.BUTTONS[name], P.to_device(*g.PLACEMENT[ref][:2]))

def test_seal_fits_all_round(self):
    self.assertGreaterEqual(O.min_gap(P.LARGE), 6.8)

def test_screws_fit(self):
    for s in P.SCREWS:
        self.assertGreaterEqual(O.board_gap(*s), 6.2)
        self.assertGreaterEqual(O.screw_room(P.LARGE, *s), 2.9)

def test_screws_clear_of_antenna_and_eyelet(self):
    for x, y in P.SCREWS:
        self.assertGreaterEqual(x - 1.9, P.to_device(4.15, 0)[0])
        self.assertGreaterEqual(math.dist((x, y), P.EYELET), 1.9 + 1.5 + 1.0)

def test_screw_pattern_is_symmetric_top_to_bottom(self):
    self.assertEqual({(x, y) for x, y in P.SCREWS}, {(x, -y) for x, y in P.SCREWS})

def test_outline_limits(self):
    self.assertLessEqual(2 * P.LARGE.a, 64)
    self.assertLessEqual(2 * P.LARGE.b, 50)
    self.assertLessEqual(P.LARGE.n, 3.2)

def test_eyelet_outside_seal_inside_outline(self):
    self.assertGreaterEqual(O.board_gap(*P.EYELET), 4.3 + 1.5)      # hole radius 1.5
    self.assertGreaterEqual(O.screw_room(P.LARGE, *P.EYELET), 1.5 + 1.5)
```

- [ ] **Step 3: Run them.** `cd enclosure/rev-a && .venv/bin/python -m unittest discover -s checks -p "test_*.py"`. Expected: import errors.

- [ ] **Step 4: Implement both modules.** Choose `LARGE` as the smallest half axes in 0.5 mm steps, exponent 3.0, that pass, starting from (31, 24). Six screws: two on each long side with |x| ≤ 14, two at the right end above and below the eyelet; the eyelet is a 3 mm hole at y = 0. If nothing up to 64 × 50 passes, stop and report the budget that fails; do not lower a budget.

- [ ] **Step 5: Run the tests.** Expected: 7 tests, OK.

- [ ] **Step 6: Commit** `enclosure(rev-a): outline study with seal and screw budget`

---

### Task 2: Wear dummies

**Files:**
- Create: `enclosure/rev-a/scripts/dummies.py`, `enclosure/rev-a/checks/test_dummies.py`

**Interfaces:**
- Consumes: `params` and `outline` from Task 1.
- Produces: `pebble(o: Outline, thickness: float = THICKNESS) -> Part` (body without features; Part 2 reuses it); `dummy(o: Outline) -> Part`; constants `FRONT_R = 7.0`, `BACK_R = 3.0`, `GROOVE = (34.2, 7.4, 1.2)` (length, width, depth), `BUMP = (3.0, 0.7)` (diameter, height above the groove floor).

`pebble`: closed periodic spline through `outline.points`, extruded, front edge rounded with `FRONT_R`, back edge with `BACK_R` (tried in build123d 0.15.0, gives valid solids for both sizes). `dummy` adds: the groove with rounded ends, centred on the MID button; three shallow round dishes 6 mm wide and 0.4 mm deep in the groove floor at `BUTTONS`; the bump over MID; a window band recessed 0.3 mm as a visual mark; the 3 mm eyelet hole through the thickness, moved inwards for `SMALL` so that 1.5 mm of wall stays. No lettering. Every outside edge of groove, eyelet and window is rounded.

- [ ] **Step 1: Write the failing tests**

```python
def test_solid_and_size(self):            # for LARGE and SMALL
    d = D.dummy(o); s = d.bounding_box().size
    self.assertTrue(d.is_valid); self.assertEqual(len(d.solids()), 1)
    self.assertAlmostEqual(s.X, 2 * o.a, delta=0.1)
    self.assertAlmostEqual(s.Y, 2 * o.b, delta=0.1)
    self.assertAlmostEqual(s.Z, P.THICKNESS, delta=0.01)

def test_back_is_flat(self):              # largest planar face at z = 0
    self.assertGreater(back_face_area(d), 0.6 * outline_area(o))

def test_not_mirrored(self):
    # material is missing at the eyelet on +x and present at the mirrored spot
    self.assertFalse(d.is_inside((ex, 0, 8))); self.assertTrue(d.is_inside((-ex, 0, 8)))
    # groove lies on the button side (y < 0)
    self.assertFalse(d.is_inside((8, P.BUTTONS["MID"][1], P.THICKNESS - 0.5)))
    self.assertTrue(d.is_inside((8, -P.BUTTONS["MID"][1], P.THICKNESS - 0.5)))

def test_bump_only_at_mid(self):
    z = P.THICKNESS - 1.2 + 0.3           # just above the groove floor
    self.assertTrue(d.is_inside((*P.BUTTONS["MID"], z)))
    for k in ("LEFT", "RIGHT"): self.assertFalse(d.is_inside((*P.BUTTONS[k], z)))

def test_bump_below_surface(self):
    self.assertLessEqual(D.BUMP[1], D.GROOVE[2] - 0.4)

def test_no_sharp_outside_edges(self):
    # no convex edge with a tangent break above 30 degrees reaches the outer skin
    self.assertEqual(sharp_convex_edges(d, max_deg=30), [])
```
`back_face_area`, `outline_area` and `sharp_convex_edges` are helpers in the test file; the last one samples the two face normals at each edge's midpoint.

- [ ] **Step 2: Run them.** Expected: import error for `dummies`.
- [ ] **Step 3: Implement `dummies.py`.**
- [ ] **Step 4: Run the tests.** Expected: all OK. Then render front, back and side of both dummies to PNG and look at them: the shape must match "B · Kiesel mit Griffmulde" (rounded pebble, one groove, visible bump). Any visible facet or kink is a defect.
- [ ] **Step 5: Commit** `enclosure(rev-a): wear dummies in two sizes`

---

### Task 3: Button sample

A hand-held block that shows how the three candidate inserts feel over the real switch, without electronics or soldering.

**Files:**
- Create: `enclosure/rev-a/scripts/button_sample.py`, `enclosure/rev-a/checks/test_button_sample.py`

**Interfaces:**
- Consumes: `params.BUTTONS`, `dummies.GROOVE`, `dummies.BUMP`.
- Produces: `sample_top() -> Part`, `sample_base() -> Part`, `insert_tpu(web: float, folded: bool) -> Part`, `mould() -> tuple[Part, Part]` (two halves for casting the silicone insert), `silicone_insert() -> Part`.

Design: `sample_top` is a 50 × 22 mm plate with the real groove, a 1.2 mm deep seat for the insert and three 6.0 mm openings at 12.0 mm pitch. `sample_base` screws to it with four M2 × 8 self-tapping screws and holds three loose Alps SKRAALE010 switches (body 6.2 × 6.2, 2.5 high, stem top 3.4, stem Ø 2.9) in pockets so that the stem top is 0.1–0.3 mm below the pusher. The three insert variants are interchangeable: `insert_tpu(0.5, False)`, `insert_tpu(0.5, True)` (one 0.8 mm high annular fold), `silicone_insert()` with a 1.0 mm web. Pushers are 2.0 mm across, hanging from the web; the insert's outer rim is 1.2 mm thick and MID carries the bump. The mould is in two halves with 2 mm alignment pins and a filling groove; no dimension of the cavity depends on the user's skill.

- [ ] **Step 1: Write the failing tests**

```python
def test_all_parts_valid(self): ...       # every part: is_valid, exactly one solid

def test_openings(self):                  # three 6.0 mm holes at the real pitch
    self.assertEqual(hole_centres(B.sample_top(), 6.0), [-12.0, 0.0, 12.0])

def test_pockets_have_clearance(self):    # MJF tolerance +-0.3
    self.assertGreaterEqual(B.POCKET - 6.2, 0.4)
    self.assertGreaterEqual(B.SEAT_CLEARANCE, 0.2)      # insert rim to seat, per side

def test_stem_gap(self):                  # assembled stack
    self.assertTrue(0.1 <= B.stem_gap() <= 0.3)

def test_web_thickness(self):             # measured on the solid beside the pusher
    self.assertAlmostEqual(web_at(B.insert_tpu(0.5, False), r=2.0), 0.5, delta=0.02)
    self.assertAlmostEqual(web_at(B.silicone_insert(), r=2.0), 1.0, delta=0.02)

def test_mould_makes_the_insert(self):    # closed mould cavity equals the insert
    self.assertAlmostEqual(cavity_volume(*B.mould()), B.silicone_insert().volume, delta=15)

def test_assembly_does_not_collide(self): # top, base and each insert
    self.assertLess(overlap_volume(), 0.01)
```

- [ ] **Step 2: Run them.** Expected: import error for `button_sample`.
- [ ] **Step 3: Implement `button_sample.py`** with `POCKET`, `SEAT_CLEARANCE` and `stem_gap() -> float` as module members.
- [ ] **Step 4: Run the tests.** Expected: all OK. Render an exploded view and look at it.
- [ ] **Step 5: Commit** `enclosure(rev-a): button sample with three insert variants`

---

### Task 4: Print files, order list and test guide

**Files:**
- Create: `enclosure/rev-a/scripts/export.py`, `enclosure/rev-a/checks/test_exports.py`, `enclosure/rev-a/README.md`, `enclosure/rev-a/out/` (STEP and STL per part, one overview PNG)
- Modify: root `README.md` (enclosure status row, document map), `CLAUDE.md` (one paragraph: environment, test command, generated model)

**Interfaces:**
- Consumes: all part functions of Tasks 2 and 3.
- Produces: `export.PARTS: dict[str, Callable[[], Part]]`, file stem → builder: `dummy-large`, `dummy-small`, `sample-top`, `sample-base`, `insert-tpu-flat`, `insert-tpu-folded`, `mould-a`, `mould-b`.

- [ ] **Step 1: Write the failing test**

```python
def test_exports_reimport(self):
    for stem, build in E.PARTS.items():
        part = build(); step = import_step(OUT / f"{stem}.step"); mesh = Mesher().read(OUT / f"{stem}.stl")[0]
        self.assertAlmostEqual(step.volume / part.volume, 1, delta=0.001)
        self.assertAlmostEqual(mesh.volume / part.volume, 1, delta=0.01)   # closed, in mm
        self.assertAlmostEqual(mesh.bounding_box().size.X, part.bounding_box().size.X, delta=0.1)
```

- [ ] **Step 2: Run it.** Expected: missing module and files.
- [ ] **Step 3: Implement `export.py`** (STL deviation at most 0.02 mm) and run it.
- [ ] **Step 4: Run the whole suite.** Expected: all OK.
- [ ] **Step 5: Write `enclosure/rev-a/README.md`** for a reader who does not program, with exactly these sections:
  - **What to order:** table of file, material, finish, quantity. Dummies: MJF PA12, black, vapour smoothed, one each. Sample top and base: MJF PA12, one each. TPU inserts: TPU 88A, two each. Mould halves: PA12, vapour smoothed, one each. Upload STEP, unit mm. Name no price; say that the service quotes on upload.
  - **What to buy:** 5 Alps SKRAALE010 switches, 4 screws M2 × 8 self-tapping for plastic, platinum- or tin-cure silicone Shore A 30–45 with a compatible mould release (a warning that platinum silicone can fail to cure on some printed parts: test a drop first), 2 mm self-adhesive foam.
  - **Putting the sample together**, numbered.
  - **Wear test:** each dummy side and back, bare and with foam, ten minutes dry, then one swim on a tether through the eyelet. Record per dummy: pressure mark, rocking, slipping, finding the groove and bump through the cap, left hand and right hand.
  - **Button test:** each insert through a cap; does it click, how hard on kitchen scales (press the sample on the scales until it clicks and read grams; target at most 1000 g), can MID be told apart.
  - **What to report back**, as a short table to fill in: chosen size, chosen insert, comfort on a flat back.
  - **Regenerating the files:** environment, export and test commands.
- [ ] **Step 6: Update root `README.md` and `CLAUDE.md`.**
- [ ] **Step 7: Commit** `enclosure(rev-a): print files, order list and test guide`

**Stop here.** The user orders and tests. Part 2 starts from the filled-in table.
