# 02: The renderer loops group moves and labels follow them

**What to build:** three-cad-viewer can play a looping move of groups (translation and rotation about a point)
without showing its animation controls, and a label can be attached to a group so it travels with it.

**Blocked by:** none

**Status:** open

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
