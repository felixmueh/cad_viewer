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
- **Handles** (revised 2026-12-19, see the last comment; first done as gizmos on every joint): unlocked, no
  handle shows at first. A click on a jointed part selects its joint (its parts lightly lit, its panel row marked)
  and shows only that joint's handle, small and in the section planes' Mayo look (amber, constant size on
  screen): a prismatic joint the section arrow along its travel, a revolute joint a short arc around its axis
  with arrowheads and a disc on the axis. Another jointed part switches; empty space or a fixed part deselects; a
  click on a joint's name in the panel selects it. Hover or drag shows the value and, faintly, the limits.
  Followers get no handle; their part selects the leader.
- **Drag the handle:** turns or slides its joint, clamped to the limits; the panel's slider follows; collisions update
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

**2026-12-19: small Mayo-style handles, one for the selected joint** (Felix: "I don't like the gizmos. They're
very large, don't look well, and they should only be visible for the part you click on, not all. Steal the gizmos
that I had another agent implement for mayo"). three-cad-viewer `joints` 61d7aac, ocp_viewer `joints`
05b96d2.

What changed and why:
- **Select to show.** Unlocked, a click (press and release within the 5 px drag threshold) on a jointed part
  selects its joint; only that joint has a handle. Another jointed part switches, a click on a fixed part or the
  background deselects (a drag there still orbits, and keeps the selection). A press on a jointed part that moves
  past the threshold drags its joint as before and selects it too. A follower's part selects the joint named by
  the new `JointGizmo.leader` (the page sets it), while a drag on it still drives the follower (the page turns that
  into the leader's value, as before). The selected joint's parts take the viewer's hover tint (the lighter of the
  existing highlight looks; picking's own hover is off while unlocked, so the flag is free).
- **The look is the section planes'.** The handle is drawn in an SVG overlay over the canvas, not as 3D lines.
  The section handle's look and helpers moved to `src/ui/viewport-handle.ts` (colours, halo, `ArrowGlyph`,
  `freezeCamera`, drag threshold), so both handles share them; `section-plane-handle.ts` uses them unchanged in
  look. The joint handle is `src/ui/joint-handle.ts`:
  - Prismatic: the section arrow (94 px, base disc filled as a selected section's) standing on the clicked point
    of the part, along +axis (toward higher values); seen end-on it points up, matching the drag's screen fallback
    (drag up for more). Its anchor is kept in the frame of the joint's first part, so it rides along as the part
    slides or a parent joint turns it. Chosen over the parts' centre projected on the axis: it stays under the
    cursor where Felix grabbed.
  - Revolute: an arc of ±55° of a circle around the axis, 62 px radius on screen (a constant pixel radius: the
    world radius is recomputed every frame from the camera), centred on the axis point level with the clicked
    point and turned toward it, so the arc turns with the part. Arrowheads at both ends (the section tip), a 4 px
    disc on the axis with a short stub along it, and a faint dashed radius from the disc to the arc's middle, which
    ties the two together as the section arrow's shaft does (without it the disc read as a separate mark). When
    that stretch of circle is seen foreshortened to a stub (it points at or away from the camera; the chord under
    45 % of face-on), the arc moves round to the side facing the camera, the longest on screen.
  - Hovered or dragged: the hot amber, a small label `pitch 21.6°` / `shade 6 mm` beside the tip or beyond the
    arc's middle, and the limits at ~55 % opacity: the travel line along the axis with ticks at the ends, or the arc
    between the limits on the same circle with ticks (none for a full turn).
  - Selected via the panel or `selectJointGizmo` (no click point): the handle stands at the middle of the parts.
- **Drag**: the math is as before (revolute: angle swept on the plane through the grab normal to the axis,
  unwrapped, screen fallback edge-on or near the axis; prismatic: the point of the axis through the grab nearest the
  cursor ray, screen fallback along the view). New: the camera is frozen at the press (as the section handle does),
  and the drag starts from the press point once past the threshold, so nothing jumps by 5 px. A press on the arc
  grabs the arc's sampled point nearest the cursor; on the arrow, the axis through the anchor.
- **API changes** (three-cad-viewer): `JointGizmo.leader?`; `JointGizmoCallbacks.onSelect?(name | null)` (a click,
  `selectJointGizmo`, or the selected joint gone from a later `setJointGizmos`); `Viewer.selectJointGizmo(name |
  null)`, `getSelectedJointGizmo()`; `jointGizmoHandles()` entries now `{name, selected, handle, anchor}` with
  `handle` (a point on the handle to press) only for the selected, shown joint. `HighlightController.setHoverPaths`
  (several tree paths). The host interface lost `scene`/`modelRadius`, gained `frameOf`/`highlightParts`. The
  ring/arrow `LineSegments2` drawing, `gizmoShape`, `gizmoLines`, `pickGizmo` and the floating tooltip are gone.
- **Bug found on screen:** the picking controller's `pointerleave` cleared the hover flag even while suspended; the
  overlay appearing under the pointer counts as leaving the canvas, so the first click's tint vanished. Now gated on
  `suspended` (picking-controller.ts).
- **Page** (`joints-panel.js`, `joints-panel.css`): followers send `leader`; `onSelect` marks the selected row (an
  amber bar at its left, the name bold); while unlocked a click on a joint's name selects it in the view (again:
  none; a follower's name: its leader); locking or a new model drops the selection. `state().selectedJoint`. The
  lock's tooltip says what unlocking does now.
- Explode/animation/moves/Studio hide the handle and the tint and turn dragging off, as before.

Screenshots (`../`): `joint-handle-revolute.png` (pitch selected, beam and hub lit, label on hover),
`joint-handle-prismatic.png` (the shade's arrow), `joint-handle-drag.png` (pitch dragged to 21.6°, limits shown),
`joint-handle-yaw.png` (yaw, the arc seen as an ellipse around the vertical axis), `joint-handle-vs-section.png`
(2× crops: the pitch arc beside a section plane's arrow on the same view), `joint-handle-section-reference.png`.

Tests: vitest `tests/unit/joint-gizmos.test.js` (9: shape placement, the drag math), `tests/integration/
joint-gizmos.test.js` (15: no handle until a click selects, lit parts, revolute arc vs prismatic arrow shown;
background click deselects, a drag there keeps it; part drag past the threshold selects and drags with the camera
still; revolute handle drag; prismatic arrow drag both ways; Escape; fixed part/background; follower selects its
leader; deepest joint; host selection kept across values and dropped with its joint; a handle-less joint lit
without a handle; null locks; explode; clear). Full suite 74 files, 1948 passed, 1 skipped; eslint clean.
Playwright `tests/test_joints_panel.py` "The lock" (11): the earlier ones adapted (select before grabbing a handle;
a part drag selects) plus click-to-show-only-its-handle (switch, follower → leader, empty space deselects), a click
on a joint's name selects it, and the prismatic arrow drag clamping at 8 and −4. Full ocp_viewer suite: 367
passed, 2 skipped. Bundle rebuilt and copied into the worktree's `static/`.
