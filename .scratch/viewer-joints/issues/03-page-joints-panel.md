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
