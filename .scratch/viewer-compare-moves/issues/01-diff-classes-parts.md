# 01: The diff classes parts and shows moves

**What to build:** the compare diff pairs parts by name, classes them, and draws moved parts in the blue tint at
A's place with B's place as blue edges and a label with the true delta; the `c` switch hides shape changes. No
animation yet.

**Blocked by:** none

**Status:** resolved

Spec: `../spec.md` (Classing parts, The look). Prototype: `../../compare-prototype/build_animation.py` (pairing,
`candidate_transforms`, `maps_onto`, `motion`, `delta_text`) and `animate.html` (`LOOKS.diff`, `movedBody`,
`movedGhost`). Server: ocp_viewer `server/diff.py` (`boolean_diff`, `_solids`, `DiffResult.drawn`), `server/compare.py`;
page: `static/js/compare-bar.js`.

- [ ] Two versions of an assembly where one part moved, one moved and changed, one changed and one is unchanged:
      each drawn as the spec's table says; the moved part has no red or green.
- [ ] A rotated part is found (location change, baked shift, baked rotation) and labelled with its turn.
- [ ] Unpaired parts (a rename) fall back to the whole-against-whole diff and show grey when unchanged.
- [ ] Single-part models diff as today.
- [ ] `c` (and its toolbar switch, tooltip naming the key) draws changed parts like identical ones; the state is
      the server's, like the divider, so every page shows the same.
- [ ] The diff result carries each moved part's motion (centre, shift, axis, angle) and label, for ticket 03.
- [ ] `q` reads the moves the other way too.
- [ ] The legend says "moved" in blue. Time for the carriage recorded in Comments.

## Comments

### 2026-12-17, implementation (ocp_viewer branch `moves-01`, commit c9157fc)

**Motion data for ticket 03.** The `tabs` message's `compare` entry carries `moves`: `[]` unless the diff is on
screen and computed, else one entry per moved and per moved-and-changed part, in the direction the diff reads
(swap included):

```json
{"path": "/diff/slider/moved", "centre": [-20, 0, 5], "shift": [0, 0, -1],
 "axis": [0, 0, 1], "angle": 0.0, "label": "Δz −1.00"}
```

- `path` is a group of the drawn model: everything that travels (the blue body, and for moved and changed
  parts their red and green pieces) is in it; the old place (edges only, leaf `<part>/B`, or `<part>/A`
  swapped) and the grey/red/green of other parts are outside it.
- The group's own `loc` is its rest pose: the part at the place it has in the version read to. With the
  group at no `loc` (identity), its leaves sit at the place in the version read from, where the animation
  starts.
- Pose `s` (0 = from, 1 = rest): turn by `s · angle` degrees about `axis` through `centre`, then shift by
  `s · shift`. `centre` is the part's centre of mass at the from-place; `angle` ≥ 0 (direction in `axis`).
  three-cad-viewer's position/quaternion tracks are relative to the group's base pose, which is the rest
  pose here, so the page has to express the poses relative to that loc (or reset the base first).
- Labels are in the model's `annotations.labels` (blue, `leader [0, 40]`, at the top centre of the part's
  box at the to-place), merged when equal and within 5 % of the diagonal (`×2`); `label` in `moves` is the
  unmerged text.

**Tree of the drawn diff:** root `/diff`; a paired part is a group at its path below the model root
(`/diff/sub/bracket`), holding `A∩B` (identical: grey; changed: grey common), `A−B`/`B−A`, or, while shape
changes are hidden, the to-version's whole part named by its letter (`A`). Unpaired parts' pieces stay at the
top (`/diff/A∩B` ...), as before. Shape changes switch: page sends `{"action": "changes", "shown": bool}`;
`compare.changes` says the state; compare off resets it to shown.

**Timing** (no carriage here; a generic stand-in: 30 filleted plates with 6 holes each, 2 moved, 1 moved and
changed, 27 changed by a 1 mm hole shift): part by part 2.6–3.9 s, today's whole-against-whole 3.6–4.2 s;
classing alone 0.3 s. Per-pair booleans with one shared filler each did not come out slower than one big
filler here, unlike the prototype's 22 s vs 12 s (which used build123d's `-`, a filler per boolean).

**Where it departs from the spec:**
- *Location change with a shape change.* The spec says a location change whose transform does not map the
  shape is "moved and changed". A show sends a plain primitive (`Pos(...) * Box(...)`) with its leaf `loc`
  at a corner of its box, but a boolean result at its own location, so any part that goes from primitive to
  boolean (or a centred primitive that is resized) shows a location change that is no move. Guarded: the
  location change counts only if it brings B's part's bounding box closer to A's (overlap ratio) than
  leaving it in place; otherwise "changed". Felix may want a different rule.
- *Pairing path* is the leaf id below the model's root (the root is the model's own name, `Group` for a
  bare part), so renaming the top assembly does not unpair everything.
- *Legend:* "moved" is always in the diff's legend, also when nothing moved.
- *Principal axes:* only parts with three distinct moments get rotation candidates (as the prototype); a
  baked tilt of a turned part (two equal moments) is not found and reads as changed (TODO in the code).
- `maps_onto` uses a grid of 1e-3 mm cells instead of scipy's k-d tree (scipy is not an ocp_viewer
  dependency), so "near" means within about 2√3 · 1e-3 mm.

2026-12-17: merged into ocp_viewer `moves` as `c9157fc` (then `felix` merged in, `ad9f742`).
