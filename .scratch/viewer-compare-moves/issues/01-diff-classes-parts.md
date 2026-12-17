# 01: The diff classes parts and shows moves

**What to build:** the compare diff pairs parts by name, classes them, and draws moved parts in the blue tint at
A's place with B's place as blue edges and a label with the true delta; the `c` switch hides shape changes. No
animation yet.

**Blocked by:** none

**Status:** open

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
