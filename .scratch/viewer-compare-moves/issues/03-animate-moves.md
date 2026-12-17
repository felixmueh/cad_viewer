# 03: Animate moves toggle

**What to build:** `m` (and a toolbar switch) animates moved parts from B's place to A's and back until turned
off; tiny moves are exaggerated in the animation, labelled `(shown ×10)`.

**Blocked by:** 01, 02

**Status:** resolved

Spec: `../spec.md` (Animate moves). Prototype: `../../compare-prototype/animate.html` (`pose`, `loopPhase`, `smooth`,
the ×10 rule where `parts` are built). Page: ocp_viewer `static/js/compare-bar.js`.

- [ ] `m` turns the loop on and off; the state is the server's, so every page and a reload agree.
- [ ] Moved and moved-and-changed parts glide with their pieces and labels; red, green and grey stay put.
- [ ] Tiny moves exaggerated per the spec, only while animating; at rest everything is at its true place.
- [ ] Greyed with its reason outside diff mode and when there are no moved parts; leaving diff stops it.
- [ ] No speed control, no slider.

## Comments

### 2026-12-17, implementation (ocp_viewer branch `moves-03`, commit e84784a; three-cad-viewer branch `moves-03`, commit 6b713a2)

- **Server:** `compare.animate` (bool) in the `tabs` message; page action `{"action": "animate", "on": bool}`.
  Only takes in the diff; any mode change away from `diff` (off included) turns it off. No scene is redrawn.
- **Moves:** each entry of `compare.moves` gains `shown`, the factor the loop scales angle and shift by (1, or up
  to 10 for a tiny move: shift < 1 % of the diff's `bb` diagonal and angle < 2°, capped at 5 % / 30°, as the
  prototype's `k`). The true move is unchanged. The moves' labels carry `group` (their `/diff/<part>/moved`);
  a merged label (`×2`) goes with the first part's group.
- **Page:** `compare-bar.js` `movesOf(compare)` maps the server's moves onto `GroupMove` as they are (`centre` ->
  `center`, `shift` -> `offset`; the directions already agree, swap included), scaled by `shown`, with
  `labelNote: "(shown ×10)"` when the rounded factor is > 1. `viewer.html` starts/stops the loop when `movesOf`
  changes, and again after every `render` while on (a new model ends the renderer's loop); `onStop("explode" |
  "animation")` sends `animate: false`. Switch "animate moves" / key `m`, greyed "in the diff only" or "no moved
  parts" (stays usable to turn off).
- **Renderer change (three-cad-viewer `moves-03`):** `GroupMove.labelNote`, shown after the text of labels
  attached to the group while the loop plays (via the group's `userData`, part of the overlay's redraw signature).
  The ocp_viewer page needs it for the `(shown ×10)` text; the loop itself works with `moves` as is.
- **Frames:** `test_each_move_starts_at_the_old_place_and_ends_where_the_part_is_drawn` applies the renderer's
  start pose (`scene/moves.ts`) to the drawn moving body and checks it lands on the ghost's edges, for a turn by
  location, a baked shift and a baked turn, and swapped. Headless check (swiftshader, port 3967) with a tiny
  0.1 mm move, a 25° turn and a moved-and-changed part: screenshots mid-glide, at the old place with
  `(shown ×10)`, swapped while animating (keeps looping across the new scene), and stopped.
- Not built from a separate `moves-build` worktree: the assets came from the three-cad-viewer `moves-03`
  worktree (moves + the label note), copied into the ocp_viewer worktree's static files.

2026-12-17: merged into ocp_viewer `moves` (`e84784a`) and three-cad-viewer `moves` (`6b713a2`); code-review fixes `57ea013`, `477f32d` (ocp_viewer) and `d848e35` (three-cad-viewer).

2026-12-17: landed: ocp_viewer `felix` `8fa912c` (with a label for moves too small to print), three-cad-viewer `felix` `d848e35`; CAD venv installed, viewer 3940 restarted.
