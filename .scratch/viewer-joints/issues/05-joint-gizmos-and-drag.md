# Joint gizmos and dragging joints

Status: open
Type: task
Blocked by: per-tab pose and view (in progress on the `joints` branches)
Repos: three-cad-viewer and ocp_viewer, worktrees `.worktrees/joints`

Felix (2026-12-19): "an option to show the gizmos on the joints, so I can move them from the gizmo or grab the
joints and drag them. There's maybe a lock, and if I unlock, it shows the gizmos, and I can drag the joints
themselves." IK is explicitly not yet (ticket 06).

- **Lock:** a lock toggle in the Joints panel header (and a key). Locked (default): the model behaves as today,
  clicks pick and select. Unlocked: gizmos show and dragging moves joints; orbiting still works off the model.
- **Gizmos** on every joint with a slider, drawn at the joint's current (posed) axis: a revolute joint as a ring
  around its axis through its origin, with the limits as an arc sector and a tick at the current value; a
  prismatic joint as an arrow along its axis with the travel marked. Sized to the model, constant thickness on
  screen, hover highlights, a tooltip with name and value. Followers get no gizmo.
- **Drag a gizmo:** turns or slides its joint, clamped to the limits; the panel's slider follows; collisions update
  as for the slider.
- **Drag a part:** with the lock open, grabbing any part on a joint drives that part's own joint (the deepest
  joint its path belongs to): for revolute, the angle the grab point sweeps around the axis, projected onto the
  plane normal to the axis (fall back to screen-space motion when the axis points at the camera); for prismatic,
  the drag projected onto the axis. Grabbing a fixed part does nothing (it orbits as usual).
- **IK button** reserved in the panel, disabled, labelled for ticket 06.
- Undo: Escape during a drag returns to the pose before it.

Done when: Playwright tests drive a gizmo drag and a part drag (revolute and prismatic), limits clamp, the lock
hides gizmos and restores picking; a screenshot of the unlocked demo is in the comments.
