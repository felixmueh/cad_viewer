# 01 Annotations on moving parts

Status: resolved
Spec: ../spec.md, item 2

Branches `explain` in both forks (worktrees `.worktrees/explain`).

## Decided (by the implementing agent)

- Python: `Label(..., on=)`, `Highlight(..., on=)`, `Dim(..., on=)`. `on` is a name or glob as a
  joint's `parts` takes it; a `Dim` takes one for both ends or a pair `(on_a, on_b)`, `None` for an end
  that stays put.
- `on` is resolved when the shapes tree exists (like the mechanism) to **one leaf path**, the first leaf it
  names: a leaf's world matrix carries every group move above it (joints pose leaves; explode and move
  loops may move groups). A glob that names nothing raises; one whose leaves move under different joints
  raises too, since the annotation could follow only one of them.
- Wire (additive): label `group` (exists), dim `groups: [path|null, path|null]` and `measured: true`
  when the text is the length (the page measures it live; older pages show the as-built text), edges and
  faces `group`.
- Renderer: an attached highlight is drawn at `group.matrixWorld · W0⁻¹` (W0 the group's world matrix as
  the model was built), set in its onBeforeRender, frustum culling off. A dim's ends follow their groups;
  its offset turns with them when both ends are on one group.
- The overlay's redraw key takes every attached group's place.

## Comments

- 2026-12-19: done on `explain` in both forks and in cad_viewer (ocpview `on=`, `--label x,y,z@PART:text`,
  `--dim x,y,z@PART:...`, the cad skill). The joints demo carries a label on the arm, one on the lamp and the
  lamp's gap to the base plate; `test_joints_panel.py::test_annotations_on_a_jointed_part_follow_the_slider`
  drives the slider on the real page. Glide and Play go through the same `setGroupPoses`, so they redraw too.
