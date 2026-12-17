# 02: The renderer loops group moves and labels follow them

**What to build:** three-cad-viewer can play a looping move of groups (translation and rotation about a point)
without showing its animation controls, and a label can be attached to a group so it travels with it.

**Blocked by:** none

**Status:** resolved

Spec: `../spec.md` (Animate moves). The renderer already has keyframe tracks (`Viewer.addPositionTrack`,
`addQuaternionTrack`, `initAnimation`, `src/scene/animation.ts`), used by `show(animation)` and explode; their
slider and play buttons must not show for this (Felix: no speed, no scrubbing), and Space/Escape and explode must
not fight it. Labels: `src/scene/annotations.ts` (`AnnotationLabel.at` is a fixed model point today).

- [ ] An API to start and stop a ping-pong loop over given groups' poses (pause at each end, eased move), with no
      controls shown; stopping puts every group back where it was.
- [ ] Rendering only while it plays (the idle-tools rule): no frames once stopped.
- [ ] A label on a group follows the group's moves.
- [ ] Explode and a model's own animation still work; starting one stops the other cleanly.
- [ ] Unit tests, plus the ocp_viewer page's renderer assets rebuilt.

## Comments

**2026-12-17, moves-02 (`289c31c`):** API for ticket 03.

- `viewer.startMoves({ moves, pause?, duration?, onStop? })`, `viewer.stopMoves()`, `viewer.hasMoves()`.
  `moves`: `GroupMove[]`, each `{ path, center: [x,y,z], axis: [x,y,z], angle /* degrees */, offset: [x,y,z] }`:
  the rigid transform in model coordinates that maps where the group came from (B) onto where it is drawn (A):
  turn `angle` about `axis` through `center` (a point at B's place, e.g. B's centre), then shift by `offset`.
  `path` is a key of `nestedGroup.groups` (as in `setSplit`); unknown paths are skipped. Defaults: `duration` 2.2 s
  each way, `pause` 1 s, smoothstep. The loop starts where the groups are drawn: A -> B, rest, B -> A, rest. For `q`
  (swapped), pass the inverse move; for the ×10 exaggeration, scale `angle` and `offset`.
- `onStop(reason)` is called only when the viewer ends the loop itself: `"explode"` (explode turned on),
  `"animation"` (the model's animation played or scrubbed), `"model"` (`clear()`, i.e. every new model). The page
  should turn its `m` toggle off on the first two, and call `startMoves` again after a new model if `m` is on.
  `startMoves` itself turns explode off and stops a started model animation. Space/Escape do not touch the loop.
  No slider or play buttons show; the render loop runs only while groups move (stops in the rests).
- Labels: `AnnotationLabel.group` (`shapes.annotations.labels[i].group`, a group path): `at` and a model-point
  `leader` are where the label sits with the group at its drawn place; the label follows the group's transform.
- Types exported from the package: `GroupMove`, `MovesOptions`, `MovesStopReason`. `Displacement` gains `"moves"`.
- Renderer assets: `dist/` built in the moves-02 worktree; not copied into an ocp_viewer worktree (ticket 03's
  page work should copy `dist/three-cad-viewer.esm.js` and `.css` as build-and-test notes describe).

2026-12-17: merged into three-cad-viewer `moves` as `289c31c`. The renderer assets still have to be copied into ocp_viewer (ticket 03).

2026-12-17, after review (`d848e35`): `pause` and `duration` are fixed constants, no longer options, and `hasMoves()` is gone.
