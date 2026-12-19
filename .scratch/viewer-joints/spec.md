# Joints and configurations in the live viewer

Felix reviews assemblies that agents build, more and more with moving parts (the letos lamp's wrist: a pitch and
a yaw joint). Today an agent hard-codes each pose in its script (`yoke_loc`, `stage_loc` in
`letos/cad/wrist_gimbal.py`), rebuilds the whole model per pose and shows each pose as its own tab, so Felix
sees frozen snapshots and every agent rewrites the same kinematic chain. This feature lets an agent declare the
joints once; the viewer lets Felix move them himself, see collisions, step through configurations, save his own,
and keep a pose while swapping versions. Decided with Felix on 2026-12-19 (a chat, no prototype); tickets in
`issues/`.

## Scope

**In v1:** revolute and prismatic joints in a tree, with limits; couplings (a joint that follows another by a
ratio); named configurations from the agent; configurations Felix saves; sliders; collision highlight; playback
between configurations; the pose kept per tab across version steps (and copied between tabs by Ctrl+click); parts whose shape depends on the
pose (cables, springs) marked as such. Added 2026-12-19: choices (options that are not a position, picked in the
panel, rebuilt for by the model's own script) and the pose Felix left a tab in, which the server keeps for scripts
to read.

**Not in v1 (TODO, keep the format open to them):** closed loops and a solver (OndselSolver or MuJoCo were the
candidates), IK (drag a part, the joints follow), physics (a separate workflow; a simulation may later feed the
viewer as an animation), a configuration-space map, STEP kinematics (AP242) import or export. The viewer's
existing explode stays as it is (Felix: "does not need to be smart yet").

## What the agent declares

In Python, next to `assembly_parts()`, passed to `show()` (and by ocpview from a module's `assembly_joints()`):

```python
from ocp_viewer import Joint, Pose

joints = [
    Joint("pitch", parts=["yoke*", "pitch drum*", "idler*"], axis=(0, 1, 0), origin=(30, 0, 0),
          at=80, limits=(-40, 136), limit_notes=("cable wrap", "head rim × forearm")),
    Joint("yaw", parent="pitch", parts=["yaw*", "head*"], axis=(0, 0, 1), origin=(48, 0, 0),
          at=40, limits=(-60, 60)),
]
poses = [Pose("task", pitch=80, yaw=40), Pose("up-light", pitch=-40, yaw=0, note="rest pose up-light")]
show(parts, joints=joints, poses=poses, pose="task", pose_dependent=["cable*"])
```

- **`Joint(name, parts, axis, origin, at, limits, *, kind="revolute", parent=None, limit_notes=None,
  follows=None, note=None)`**.
  - `parts`: globs matched like `see_through=` (a part's name, its tree path, or the path's end). The parts a joint
    names move with it; a child joint's parts also move with every joint up its chain. Each part belongs to at
    most one joint; a part no joint names is fixed (the ground).
    A joint may have no parts (`parts=[]`) when it is another joint's `parent`: it then only carries the joints on
    it, e.g. the first of two slides of a part that moves two ways (added 2026-12-19). Its handle stands on the
    parts it carries.
  - `follows=((leader, ...), function)` (added 2026-12-19, Felix: "by us giving the solution as code"): a follower
    whose value is `function(leaders' values)`, for a part held by a constraint the agent can solve in Python (the
    letos neck's sleeve, which sits on two ball studs). One to three leaders, each with a slider. `show()` samples
    the function over the leaders' limits (257, 65 x 65 or 17^3 samples) and sends the table in `follows`
    (`joints`, `axes`, `values`; `joint` is the first leader and `ratio` null, for code that reads a linear
    follower); the page reads it linearly between samples. Dragging such a follower's part drives nothing. This is
    not the solver of "Not in v1": the page solves nothing.
  - `axis`, `origin`: the joint axis as a direction and a point on it, in model coordinates **as the model is
    shown** (as built). `kind="prismatic"` uses `axis` only (direction of travel; `origin` ignored, may be None).
  - `at`: the joint's value in the model as built (deg for revolute, mm for prismatic). The model's geometry is
    the pose where every joint is at its `at`.
  - `limits`: `(lo, hi)`, required; `limit_notes`: optional `(why lo, why hi)`, shown next to the slider. The
    agent measures limits itself (e.g. its own collision sweep); the viewer only displays them.
  - `follows=("pitch", ratio)`: the joint has no slider of its own; its offset from `at` is `ratio` × the
    leader's offset from the leader's `at` (gears, idler couplings). Its own limits still clamp it.
- **`Pose(name, note=None, **values)`**: joint values by name; joints it leaves out stay at `at`.
- **`pose=`**: a pose name (an agent's or one Felix saved) or a dict of values, applied when the model arrives.
  Without it, the page keeps its current pose (below).
- **`pose_dependent=`**: globs of parts that are correct only as built (cables, springs, belts). They are drawn
  normally at the as-built pose and ghosted (the context menu's ghost look) at any other pose, and they are never
  part of the collision check.
- **`Choice(name, options, at, note=None)`**, in `show(choices=[...])` (added 2026-12-19, for the letos base
  layout: drum inside or outside, a motor's side, the spring arrangement, picked in the viewer instead of on a
  command line): an option that is not a position. `options` are two or more texts, `at` the one the model is built
  for. The page changes no geometry for a choice: it shows the row, tells the server what Felix picked (below), and
  the model's own script builds again. A model may have choices and no joints (`pose_dependent=` then names the
  parts to ghost while a choice waits; `poses=` and `pose=` still need joints).
- Python validates and raises `ValueError` naming the problem: a glob that matches no part, a part in two joints,
  an unknown parent or leader, a cycle, a zero axis, `at` or a pose value outside the limits, a duplicate name; for
  a choice, a name twice or one that is also a joint's, fewer than two options, an option twice, `at` not among
  them.

## What travels to the page

The model's root gets `mechanism` next to `annotations`, with every glob resolved to tree paths:

```json
{"joints": [{"name": "pitch", "kind": "revolute", "parent": null, "axis": [0, 1, 0], "origin": [30, 0, 0],
             "at": 80, "limits": [-40, 136], "limit_notes": ["cable wrap", "head rim × forearm"],
             "parts": ["/Group/yoke", "/Group/pitch drum +1"], "follows": null, "note": null}],
 "poses": [{"name": "task", "values": {"pitch": 80, "yaw": 40}, "note": null}],
 "pose_dependent": ["/Group/cable pitch +"],
 "pose": "task",
 "choices": [{"name": "drum", "options": ["outside", "inside"], "at": "outside", "note": null}]}
```

`pose` is a name, a values object, or null. `choices` is always there, empty without any; with choices and no
joints, `joints` and `poses` are empty.

**Placement (the one rule every consumer follows).** A joint's motion `M_j(v)` is a rotation by `v − at` degrees
about `axis` through `origin` (revolute) or a shift by `v − at` mm along the unit `axis` (prismatic), in as-built
coordinates. A part on joint `j` with chain `root … j` is drawn at `M_root ∘ … ∘ M_j` applied to its as-built
geometry (the child's motion first, then each parent's). Because every axis is given as built, no frame
bookkeeping is needed.

## The renderer (three-cad-viewer)

- **Group poses:** a persistent rigid transform per tree group (the compare feature's `GroupMove`: center, axis,
  angle, offset, in model coordinates), set and cleared through the `Viewer` API, drawn until changed. Picking,
  clipping, the bounding box, annotations attached to a group, and Copy for agent see the parts where they are
  drawn. The compare moves loop, the model's own animation and explode end or pause the pose cleanly (the
  implementer picks which and documents it); a new model clears it.
- **Collision check:** on request, the pairs of leaf parts whose drawn triangles intersect **now but not as
  built**, among parts whose transform relative to each other differs from as built (parts that move together
  never collide with each other; a bearing seated in its housing touches it as built and is ignored). The viewer
  tints the colliding parts red and returns the pairs. It must be fast enough to run while a slider is dragged on
  a model like the letos wrist (some 40 parts, ~10⁵ triangles): bounding boxes first, then triangle tests
  (three-mesh-bvh is the expected tool). Known gap, documented: a pair that touches as built (a pin in its bore)
  is never reported, and a part fully inside another without crossing surfaces is not found.

## The page (ocp_viewer)

A **Joints panel** that appears when the model on screen has a `mechanism`, closed otherwise:

- **Choices** (added 2026-12-19): one row per choice above the joints: its name, its options (buttons side by
  side for two or three, a select for more) and the note on hover. The model on screen is built for `at`; when
  Felix picks another option the row says "waiting for a rebuild" and what the model is built for, the
  pose-dependent parts are ghosted as off the as-built pose, and the pick goes to the server with the pose
  (below). When a model arrives, every choice is at that model's `at`: the tab does not keep a pick across models
  as it keeps joint values, since a choice defines the model. "As built" puts every choice back to its `at`. With
  choices and no joints the panel is titled "Choices" and has only these rows.
- One row per joint without `follows`: name, a slider over its limits, a number field, the unit, the limit notes
  at the slider's ends; a child joint indented under its parent. Followers are listed read-only with their value.
- **Configurations list:** "as built", then the agent's poses, then Felix's saved ones (marked), each a click to
  go there (a short eased glide, not a jump). **Save current** asks for a name and stores the pose; saved ones
  can be renamed and deleted. A pose note shows on hover.
- **Play:** glides through the configurations in list order and loops until stopped; one fixed speed, as the
  compare moves loop has.
- **Collisions toggle:** when on, the check runs after every pose change (throttled while dragging) and the panel
  lists the colliding pairs; a click on a pair isolates the two parts.
- **Pose per tab** (changed 2026-12-19; it was one pose carried across tabs): each tab keeps its own current
  values by joint name. A model that arrives in the tab (a version step, a new show into it) takes them for joints
  of the same name, clamped to its limits; other joints start at their `at`. A new show's `pose=` wins; a tab the
  page has not drawn before starts at its show's `pose=`, or as built. A tab switch never carries a pose over: the
  tab switched to gets back its own. So stepping versions keeps the head where Felix put it. "As built" resets.
  The poses live in the page (keyed by tab id) and in the browser tab's sessionStorage, so a reload keeps them; a
  fresh page starts without them. The camera is per tab too (server-side, `server/tabs.py`): a switch restores
  the tab's camera from when it was last left, a tab never left gets its show's camera; a version step keeps it;
  while compare is on a switch keeps the camera, the comparison's.
- **Ctrl+click on a tab** (Cmd+click on macOS) copies that tab's pose (by joint name, clamped, joints it lacks
  unchanged, followers recomputed) and its camera onto the tab on screen, without switching; on a project, from
  the tab a click on it would select. A notice in the strip says what was copied, and what was not (a tab this
  page never drew has no pose here; a tab never left has no kept camera). This is how two tabs are lined up to
  flip between them (baseline against reach).
- **Copy for agent** (the existing right-click line) gains the current pose when it is not as built:
  `| pose: pitch=80 yaw=40` (and the configuration's name when it is one), and every choice when one is not at its
  `at`: `| choices: drum=inside capstan_side=inboard`.
- **The pose reaches the server** (added 2026-12-19, so a script can rebuild what follows from the positions, a
  belt or a rope, when Felix lets go, not only when he saves a configuration): whenever Felix changes the tab's
  pose and lets go (a handle or a part released, a slider released, a number committed, a configuration's glide
  finished, "as built", Play stopped, a pose copied by Ctrl+click, a choice picked), the page sends the leaders'
  values as it holds them (not rounded) and every choice's option: the tab action
  `{"action": "pose", "id": tab, "values": {joint: number}, "choices": {name: option}}`. Not while dragging, not
  on Play's loop, and never for a model that arrives or a tab switched to: a watcher that rebuilds on it must not
  be set off by its own rebuild. Nothing is sent either when the pose is what the tab last sent or arrived with
  (a click that moved nothing). The server keeps the latest per tab with the time it arrived
  (`Tab.current_pose`), in memory only: a restart or closing the tab forgets it. So it is the pose Felix last left
  the tab in by his own hand; a show that poses the tab itself (`pose=`) does not change it.
- Screenshots (`ocpview`) are taken at the pose the show asked for.

**Saved configurations** belong to the tab (project and scene): the server keeps them, persists them with the
tab, and a new show into the tab keeps them. Agents read them back (`python -m ocp_viewer poses`, and through
ocpview) so "look at the pose I saved as 'too close'" works, and can use one in `pose=`. A saved configuration
holds the choices too (added 2026-12-19; `"choices": {name: option}` in each `saved_poses` entry, empty for one
saved before): a click on it picks them, leaving alone a choice it does not name or whose option the model no
longer has, and it is the current one only while they match.

**The current pose** (added 2026-12-19): `ocp_viewer.current_pose(project=None, scene=None, port=None)`, addressed
as `saved_poses` is and with its errors, returns `{"values": {joint: number}, "choices": {name: option}, "time":
epoch seconds}`, or None while the page has sent none for the tab; `python -m ocp_viewer poses --current` prints
it as JSON. It travels in the answer to the `poses` command, as `current` beside `poses`. `values` go to
`show(pose=...)` or into the next build's `at` as they are.

## Agents' side (cad skill, ocpview)

- ocpview picks up a module's `assembly_joints()` (returning joints, poses and pose-dependent globs) whenever it
  shows `module[:function]`, and takes `--pose NAME|pitch=80,yaw=40` for pictures and live views, and `--poses`
  to print a tab's saved configurations.
- The `cad` skill tells agents to declare joints for any assembly with moving parts instead of one function per
  pose, and to keep their range searches but report the limits through `limits` and `limit_notes`.
- A module's `assembly_joints()` may carry `"choices"` (added 2026-12-19), also without `"joints"`; ocpview passes
  them on, also when `--only`/`--hide` leave no joint, and `--list` prints them. A watcher script that rebuilds a
  tab for what Felix did there polls `current_pose` and compares its `time`.
