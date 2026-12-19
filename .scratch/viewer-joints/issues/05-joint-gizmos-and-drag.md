# Joint gizmos and dragging joints

Status: resolved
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

## Comments

Done on the `joints` branches: three-cad-viewer ed31008, ocp_viewer 0b24127. Screenshot of the
unlocked demo at "reach", the pointer on the pitch ring (lit, tooltip `pitch 35°`): `../joint-gizmos-demo.png`.

**Split.** The renderer draws, picks and drags; it knows no joint chains. The page computes the joints as drawn and
turns drag values into poses, as for a slider.

**Renderer API** (three-cad-viewer `src/scene/joint-gizmos.ts`, wired in `Viewer`; types exported):

- `setJointGizmos(gizmos: JointGizmo[] | null, callbacks?: JointGizmoCallbacks)`. A `JointGizmo` is
  `{name, kind: "revolute" | "prismatic", axis, origin | null, value, limits, parts: string[], handle?: boolean}`,
  axis and origin as drawn now; `parts` are the tree paths the joint moves directly; `handle: false` draws no gizmo
  but its parts still drag (followers). Callbacks: `onDragStart(name)`, `onDrag(name, value)` (clamped),
  `onDragEnd(name, cancelled)`; kept when a later call leaves them out. The host calls it again after each pose
  change; the drag carries on across calls (its geometry is frozen at the press). Null locks; `clear()` locks too.
- `getJointGizmos()`, `jointGizmoHandles()` → `[{name, handle: [x, y] | null, anchor: [x, y] | null}]` in page
  coordinates (the mark at the value now, the middle of the joint's parts), for hosts and tests.
- `PickingController.setSuspended(flag)` and `partAt(x, y)` (leaf path + GPU point, no shape filter).

**Look.** One colour for all gizmos (magenta 0xc2189b, rare in models; hover 0xff4fd8 and +1.5 px), drawn over the
model (depthTest off: a ring passes through what it turns, and half-hidden lines are hard to grab), LineSegments2 so
widths are screen pixels: the full turn 1.5 px at 40 %, the range between the limits 3 px with caps at both ends,
the mark at the value 4 px across the ring (0.78–1.22 r). Ring: centred where the axis passes level with the
parts' middle, radius 0.65 of the parts' reach from the axis, kept within 6–60 % of the model's radius; the value
points from the centre toward the parts. Prismatic: the travel between the limits with arrowheads at both ends, a
cross at the value. Part boxes are taken in each mesh's own frame, so a gizmo does not wobble as its parts turn.
First screenshot at 0.75 r and the thin turn at 55 % looked busy (the pitch ring a big hoop over empty space);
0.65 and 40 % read better. Hover first lit the whole turn at full strength, hiding the range; now +25 % only.

**Drag.**
- Press order: a gizmo within 8 px on screen wins (it is drawn on top), else the visible part under the pointer
  drives the joint with the longest of its `parts` paths that holds the part's path. A fixed part or the
  background: the press goes on to the controls (orbit, pan) as before.
- The press is taken in the capture phase on the canvas's parent with `stopPropagation` + `preventDefault`: the
  controls, the picking and the select tools' mousedown never see it; moves and the release are followed on
  `window` (outside the canvas too). The wheel, right button and SpaceMouse are untouched.
- Revolute: the angle the pointer sweeps around the axis on the plane through the grab point normal to the axis,
  unwrapped past ±180°. **Deviation from the ticket's wording:** it says fall back to screen space "when the axis
  points at the camera", but then that plane faces the camera, the best case; the degenerate case is the plane
  edge-on (axis within ~15° of the screen plane), so that is when it falls back (the pointer's motion along the
  grab point's screen direction, / px per radian, at least 20 px/rad); also when the grab is a few px from the axis
  on screen (then across the axis's screen line, 20 px per radian).
- Prismatic: the point of the axis line through the grab point nearest the pointer ray; within ~14° of the view
  direction, screen motion along the axis (straight at the camera: drag up for more).
- Clamped in the renderer and the page; coming back from beyond a limit unclamps at once (the raw sweep is kept).
- Escape during a drag: the renderer asks for the start value, then `onDragEnd(name, true)`; the page puts back the
  whole pose from before (exact also for a follower's leader). Escape is kept from the viewer's own (stop animation,
  clear selection).
- Explode, the model's animation, a move loop and Studio: gizmos hidden, presses pass through, picking back; a drag
  under way ends. Checked before every frame, so no event is needed.

**Page** (`static/js/joints-panel.js`, `static/css/joints-panel.css`):
- Header: `● locked` / `○ unlocked` button (on-style when unlocked) and the key **J** (ignored in text fields and
  with modifiers); a disabled **IK** button, shown while unlocked, title naming ticket 06.
- **One lock per page**, not per tab: a way of working, not a property of a model, so it stays across tab switches
  and version steps; not kept across a reload (starts locked). `state().unlocked`; `joints.setUnlocked(flag)`.
- `jointGizmos(mechanism, values)` (exported): each joint's axis/origin carried by its parent chain's motions
  (Rodrigues for revolute, a shift for prismatic), in `placementOf`'s order. Sent after every `pose()`, so sliders,
  glides, Play, Ctrl+click copies and model arrivals all move the gizmos (a child's ring turns with its parent).
- A drag is a user change: it ends a glide or Play; collisions (throttled as for the slider) and ghosting follow.
  A follower's part drives its leader: `leader = at_L + (value − at_F) / ratio`.

**Demo:** `examples/joints_demo.py` has a prismatic `shade` (child of `yaw`, x travel −4…8 mm) on the lamp's top,
0.5 mm clear. Existing panel tests now expect `shade` in values and Copy for agent lines.

**Tests.** vitest: `tests/unit/joint-gizmos.test.js` (14: shape, lines, screen pick, revolute plane drag with
unwrapping and clamping, edge-on and on-axis fallbacks, prismatic projection and along-view fallback),
`tests/integration/joint-gizmos.test.js` (9: locked picks as before; a part press drags without camera motion or
picking; Escape; fixed part/background; deepest joint; handles; null restores picking; explode blocks; clear locks).
Full suite 74 files, 1947 passed, 1 skipped; eslint clean. Playwright, `tests/test_joints_panel.py` section "The
lock" (8): locked by default, button and J, IK disabled; a child's gizmo turns with its parent; gizmo drag (slider,
follower, renderer moves follow, camera still); part drag on the prismatic shade both ways clamps at −4 and 8 and
on the beam turns pitch; a follower's part drives its leader; Escape; locking gives back orbit and click picking;
unlocked a click does not pick. Full ocp_viewer suite: 364 passed, 2 skipped (one run had 363 + the panel-rows test,
which needed the new `shade` row, fixed and rerun). Bundle rebuilt and copied into the worktree's `static/`.
