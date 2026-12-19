# Page: the Joints panel

Status: resolved
Type: task
Blocked by: 01, 02
Repo: ocp_viewer, worktree `ocp_viewer/.worktrees/joints` (branch `joints`), on top of 02

"The page" section of `../spec.md`: the panel (sliders, followers, limit notes), the placement rule computed in
the page and handed to the renderer's group poses, the configurations list with glide, save/rename/delete, play,
the collisions toggle and list, the pose kept across models by joint name, `pose=` from the show, ghosting of
pose-dependent parts off the as-built pose, and the pose in Copy for agent. Uses ticket 01's renderer from the
three-cad-viewer worktree build, copied into this worktree's `static/` (see the Makefile's `assets`).

Done when: Playwright page tests (as `tests/test_compare_bar.py` does) cover a slider moving a part, a follower,
a configuration click, save and reload, the pose kept across a version step, a collision listed; a screenshot of
the panel on a demo mechanism is in the ticket's comments.

## Comments

Done on ocp_viewer `joints` (commit 98ffbbc, on top of 02's d1d08b3). Code: `static/js/joints-panel.js` (the
panel and the placement rule), `static/css/joints-panel.css`, wiring in `templates/viewer.html`, and
`static/js/model-cache.js` now tells `deliver(message, {replay})` whether a model is drawn for a `model_ref`.
Demo: `examples/joints_demo.py`. Tests: `tests/test_joints_panel.py` (17, the real page, real server and real
`show()`, renderer through SwiftShader); full suite 345 passed, 2 skipped. The page needs ticket 01's bundle (`yarn build` in the three-cad-viewer worktree,
`dist/three-cad-viewer.esm.js` and `.css` copied into `static/`); every call into it is guarded.

Screenshot of the panel on the demo (a saved configuration "too close" selected, collisions on, the lamp in the
base plate tinted red and listed, the cable ghosted): `../joints-panel-demo.png`.

**Decisions:**
- Placement: computed in the page (`placementOf`), one `setGroupPoses` call per change with
  `[M_j, …, M_root]` per leaf path; joints at `at` add no move.
- **When the show's `pose=` wins:** for a model that arrives as a new show, and for the first model with a
  mechanism a page draws (a fresh page, a reload, a `?tabs=0` screenshot page; the server sends those a
  replay). A replay on a version step or tab switch keeps the held pose, so stepping versions keeps Felix's
  pose. Without `pose=`, the held pose by joint name, clamped; unknown joints start at `at`.
- A configuration is a whole pose (joints it leaves out go to `at`); unknown joints in saved values are
  ignored, values clamped.
- `pose=` naming a saved configuration the page does not know yet waits for the next `tabs` message (at most
  3 s), screenshots wait with it (`whenSettled`); still unknown, a notice in the panel and the held pose.
- The page refuses to save or rename onto "as built" (any case) or an agent pose's name; saved values are
  rounded to 2 decimals.
- Copy for agent: ` | pose: pitch=80 yaw=40`, or ` | pose "task": pitch=80 yaw=40` at a configuration; all
  leaders listed, followers left out; nothing as built. Done by catching the copy (three-cad-viewer has no
  hook; see SESSION.md).
- Glide 700 ms, eased cubic; Play holds 600 ms at each configuration and loops in list order; any slider or
  configuration click stops it; a new model stops it.
- Collisions: checked now and at most every 80 ms while poses keep changing, with a trailing check;
  pose-dependent parts are `ignore`d; a pair click hides every other part (the context menu's "Show all"
  brings them back).
- Pose-dependent parts are ghosted with the context menu's `_ghost` (private, guarded) while off as built,
  made opaque again at as built unless the toolbar's transparency is on.
- Paused (explode, animation, compare moves loop): the header says "paused: explode" and the sliders grey.
- The panel sits fixed over the bottom right of the view in the compare bar's look (dark theme too), folds to
  its header, is empty (hidden) without a mechanism, and hidden with `?tabs=0` while still posing the model.
- For tests and the console, `window.ocpViewerPage = {viewer(), joints, send()}`; `joints.state()` gives
  `{tab, values, held, current, pending, pairs, ghosted, pausedBy, playing, arrivals}`.

**For ticket 04:** a screenshot page opened after the show draws the show's `pose=` at once (test
`test_a_page_that_opens_draws_the_shows_pose_at_once`), and a `screenshot` message waits for a pending saved
name. A show while Felix looks at an older version is kept, not drawn (`looking_back`), so its `pose=` shows
only when he steps to the newest version. `examples/joints_demo.py` (`gimbal()`, `JOINTS`, `POSES`) can be
the skill's demo or a template for `assembly_joints()`. Run: start a viewer from the worktree
(`cd ocp_viewer/.worktrees/joints && ../../.venv/bin/python -m ocp_viewer --port N`), then
`PYTHONPATH=$PWD ../../.venv/bin/python examples/joints_demo.py --port N [--pose reach] [--version NAME]`.
Renderer limitation found: faces flush across two joints are reported as colliding once one turns
(SESSION.md); the demo leaves a 0.5 mm gap.

**2026-12-19: pose and view per tab, Ctrl+click copies them** (Felix: "both for the view and for the poses, it's
a bit weird that they're synced between tabs by default"). On ocp_viewer `joints`.

How it was before (found in the code):
- *Camera:* the server decides where the page's camera goes on every switch (`Tabs._camera_for`,
  `Scene.messages(camera=)`), from the camera the page reports with every render (`sockets.page_camera`). Within a
  project a switch sent `KEEP` (the page kept its camera, so two tabs flipped like versions); a switch leaving a
  project remembered the camera *per project* and a switch back restored it; a project never seen got its show's
  camera. A version step keeps the camera. A show that put another tab of the project on screen just relayed the
  show's config (usually `resetCamera: keep`, so the camera carried over). Closing the tab on screen: `KEEP` for a
  neighbour in the project, the remembered camera for another project. The per-project cameras were kept across a
  restart (`tab_store`, index key `cameras`). While compare is on the same rules ran on the composed scene. A
  reload gets the show's camera (`_for_a_new_page`), not the page's last.
- *Pose:* the page held one pose by joint name (`held`) and every model took it, whatever tab it belonged to; the
  show's `pose=` won only for a new show and the page's first model.

What it is now:
- *Camera per tab* (`server/tabs.py`): `Tabs._cameras` is keyed by tab id; a switch remembers the camera of the
  tab it leaves (a show that puts another tab on screen counts) and restores the arriving tab's, or sends its
  show's camera when it was never left. Version steps keep the camera. Closing the tab on screen restores the
  camera of the tab that takes its place; a closed tab's camera is forgotten. While compare is on, a switch keeps
  the camera and remembers none (`keep_camera`, `sockets.comparing`): the camera is the comparison's, and side by
  side's "camera from before" still returns on leaving it (TODO, not done: a tab left during compare has no
  remembered camera afterwards, so it gets its show's view next time). Kept across a restart under the index key
  `tab_cameras` (old `cameras` entries lapse). The `tabs` message carries each tab's `camera` (or null).
- *Pose per tab* (`static/js/joints-panel.js`): `heldByTab`, by tab id (`tabIdOf`, as saved configurations);
  a model takes its own tab's pose; a tab not drawn before starts at its show's `pose=` or as built; a new show's
  `pose=` still wins. Kept in the page, and written to sessionStorage on `pagehide`, so a reload keeps it (a fresh
  page or a `?tabs=0` screenshot page starts without). Not on the server: only the page reads it, and it changes
  every frame of a drag. Decision: the reload keeping the pose replaces "the first model a page draws takes the
  show's pose" for reloads; screenshot pages are fresh, so they still draw the show's pose.
- *Ctrl+click* (Cmd+click; on macOS Ctrl+click is the right click) on a tab in the strip, or a project (its
  selected tab): `copyFromTab` in `templates/viewer.html` copies the tab's pose (`joints.copyPoseFrom`: by name,
  clamped, joints it lacks unchanged, followers recomputed, stops Play) and its camera from the strip
  (`setCameraTarget`, then position, quaternion, zoom, each notifying so the server has it) onto the tab on screen,
  without a switch and without a glide. The strip shows a notice for 4 s (`tabStrip.say`): `pose and view from
  "joints-demo: gimbal"`, or what was missing (`no pose seen for it yet`, `no view kept for it yet: visit it
  once`), or `"…" is the tab on screen`. Tab tooltips name Ctrl+click under the Shift-click line. Shift-click
  pins as before; the strip's key handler ignores Ctrl anyway, and a Ctrl+press without a move starts no drag.
- Tests: `tests/test_joints_panel.py` (section "Each tab's own pose and view, and Ctrl+click": switch does not
  carry the pose, first-seen tab takes its show's pose, poses survive a reload, camera per tab, version step keeps
  the camera, Ctrl+click on a tab and on a project, the notices, Shift-click still pins), server tests for the
  per-tab camera in `test_tabs.py`, `test_tab_projects.py` (incl. closing), `test_tab_store.py`.
