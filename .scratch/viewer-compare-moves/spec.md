# Moved parts in the compare diff

The compare diff (`../viewer-compare/`) treats an assembly as one whole per side, so a part that only moved shows
as a red slab and a green slab. This shows moves apart from shape changes: a moved part is drawn in its own colour
at its new place, with the old place as a ghost, a label with the true delta, and, behind a toggle, an animation of
the move. Prototype (2026-12-16/17): `../compare-prototype/animate.html` and `build_animation.py`, on a real
carriage (2 moved, 1 moved and changed, 27 changed). Decided with Felix on 2026-12-17; tickets in `issues/`.

## Classing parts

- **Pairs by name.** The diff pairs A's and B's leaf parts by their path in the model tree; when each side has
  one part, those two pair whatever their names. Each pair is classed identical, moved, changed, or moved and
  changed; a part on one side only is added or removed. Parts that do not pair (a rename, a duplicate path) go
  into one whole-against-whole diff, as today's diff does, so a renamed but unchanged part still shows grey.
- **A move is a rigid transform**, rotation included, that maps B's part onto A's. Looked for in this order: the
  change of the part's location; a shift of the centre of mass (a move baked into the geometry); a fit of the
  principal axes of inertia (a baked rotation; the smallest turn wins for symmetric parts). A candidate counts
  when it maps B's vertices onto A's and volume and area agree. A location change whose candidate does not map
  the shape is a move with a shape change.
- **Booleans only for changed parts**, in B's frame (A brought back by the inverse transform), so a moved and
  changed part's pieces share one transform. Identical and moved parts need none. On the carriage: classing 2.3 s,
  booleans 22 s in the prototype against 12 s for today's whole-against-whole diff; the build keeps one shared
  PaveFiller where it can.

## The look (diff mode)

| Class | Drawn |
|-------|-------|
| identical | grey, as common is today (~18 %) |
| changed | common grey, removed red, added green, as today |
| moved | **blue tint**: body ~35 % blue, its edges solid blue, at A's place; B's place as blue edges only |
| moved and changed | its common piece in the blue tint, its red and green pieces with it, at A's place; B's place as blue edges only |
| added / removed | green / red, as today |

- **Move is apart from red and green** (Felix): a moved part is never coloured red or green for the move; the
  colours mark shape changes only. The tint lets a red piece inside a moved part show through.
- **Labels:** one small blue label per moved part with the true delta (`Δz −1.00`, `turned 15° about Z`); equal
  labels close together merge into one (`×2`).
- **Shape changes toggle:** a switch (key `c`) draws changed parts like identical ones, so only moves stand out.
  Moved and changed parts keep their red and green.
- **Legend:** gains "moved" in blue.
- `q` swaps as today: the diff then reads from A to B, and so do the moves (parts at B's place, A's as the ghost).

## Animate moves

- **One toggle, key `m`**, in the compare toolbar next to the shape changes switch: off shows the look above;
  on, moved parts glide from B's place to A's and back, pausing at each end (about 1 s pause, 2.2 s move, eased),
  until it is turned off. **No speed control and no scrubbing** (Felix). Red, green and grey stay put; only moved
  parts and their pieces travel, with their labels.
- **Tiny moves are exaggerated** in the animation only: a move under 1 % of the model's size (and under 2°) is
  shown up to ×10, capped at 5 % of the model, so ×5 to ×10 (a turn under 2° needs no cap: ×10 is under 20°); its
  label then says `(shown ×N)` with the factor used, rounded. At rest the parts are where they really are.
- Greyed outside diff mode, and while the diff has no moved parts ("no moved parts").

## Later

- Animate moves in the edges overlay (B's edges travel with moved parts; the prototype has it).
- An onion trail of faint copies along the move as the static look (prototype variant `onion`).
- Moves for STL, 3MF and GLB tabs (needs mesh booleans, see the compare spec).
- Rejected: morphing the moved part's colour between B's and A's (Felix: a moved part may also have changed);
  solid or edges-only looks for moved parts (solid hides red pieces inside, edges-only is too faint on small parts).
