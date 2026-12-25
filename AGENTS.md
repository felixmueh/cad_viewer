# Agent Instructions

Your person's own instructions (their user-level `CLAUDE.md`, a parent folder's `AGENTS.md`) apply too; this file overrides them when they conflict.

## Layout

Felix's CAD viewer: the OCP CAD Viewer with his patches, and the shared build123d venv that runs it. The forks are nested repositories, each its own Git repo with `origin` on GitHub upstream (never push there) and `fork` on Felix's public GitHub forks (`felixmueh/three-cad-viewer`, `felixmueh/ocp_viewer`, default branch `felix`). This repository is public as `felixmueh/cad_viewer`: keep private details out of it.

- `three-cad-viewer/`: the renderer in the browser (bernhard-42/three-cad-viewer).
- `ocp_viewer/`: the standalone viewer page and server that `show()` talks to (bernhard-42/ocp_viewer).

The SpaceMouse driver is `../spacenav-ws` (a systemd user service); its `docs/` specify what the page must answer.
The agent skills for CAD work are in `skills/` (`cad`, `cad-discuss`, `3d-printing`); `skills/cad/scripts/ocpview.py` takes pictures through this viewer. They are public: write them for any user, never with private details; Felix's own facts for them live in his home repo.

## Branches

Each fork has one branch, **`felix`**, from the upstream release (three-cad-viewer 5.2.2, ocp_viewer 1.4.0), with
one commit or a few per feature. Commit changes there; on a new upstream release, rebase `felix` onto it. To offer a
feature upstream, cherry-pick its commits onto a fresh branch from upstream. The features:

- SpaceMouse navigation (both forks): `three-cad-viewer/src/camera/spacemouse.ts`, hooked up by
  `Viewer.setSpaceMouse`; `ocp_viewer/ocp_viewer/server/templates/viewer.html` turns it on.
- Section planes, Mayo-style cutting planes (three-cad-viewer): a tool of the toolbar, not a tab (key C); open, it
  shows a window of the planes and their handles and takes clicks on faces; closed, the cuts stay, on any tab
  but Studio (`src/ui/section-planes.ts`).
- Annotations, `show(dims=, labels=, highlight=, caption=, scale_bar=)` (both). Explaining a design in the viewer
  (spec and tickets in `.scratch/viewer-explain/`): `on=` attaches a label, a
  dimension end or a highlight to a part, which it then rides on (joints, explode), and a dimension on parts
  measures its length where its ends are drawn (ocp_viewer `annotations.py` `resolve_attachments`; three-cad-viewer
  `src/scene/annotations.ts` `GroupFollower`); labels place themselves beside the model, clear of the host's
  panels (`Viewer.setAnnotationKeepOut`); `show(hud=[Hud(...)])` pins plots, pictures and notes to the view, a plot's
  cursor following a joint; a label's text may be a function of joints (`Viewer.setAnnotationValues`); and
  `ocp_viewer.annotate()` replaces a tab's annotations without its model (`Viewer.setAnnotations`; server
  `annotations` command), which `ocpview.py --live --watch` uses to explain each pose (`assembly_explain(pose)`);
  `show(drawings=[Drawing(plane, items)])` draws 2D explanations on a plane of the model (ocp_viewer `drawing.py`),
  live over joints too; over the model cut and seen square it is a section drawing (demo: ocp_viewer
  `examples/lever_arm_demo.py`).
- Context menu, right-click on a part or tree node: hide, isolate, ghost, Copy for agent (three-cad-viewer);
  on a tab: Copy for agent, Copy name (ocp_viewer, `tab-strip.js`).
- Turntable rotation, the default mouse control: a rotate drag keeps the up axis upright and never rolls the view; a
  view rolled with the SpaceMouse keeps its roll through zoom and pan, and the next rotate drag levels it gradually
  (three-cad-viewer `CADTrackballControls.turntable`, `control: "turntable"`; ocp_viewer `server/settings.py`,
  `--control trackball` for the free one).
- View cube in the view's corner, in place of the toolbar's preset view buttons (three-cad-viewer).
- Idle tools: tools render on input, not every frame (three-cad-viewer).
- Tab title, `python -m ocp_viewer --title NAME` (ocp_viewer).
- Replay last model: the server sends the last scene to every page that opens or reloads (ocp_viewer).
- Tabs, `show(scene="name")`, and file tabs that reload STEP/STL/GLB/3MF files (`open_file`, `--open`), in a
  tab strip above the view, grouped by project, rearranged by dragging; a tab keeps versions on request
  (`show(new_version=)`); each tab keeps its own camera, and Ctrl+click on a tab copies its camera (and joints
  pose) onto the tab on screen (ocp_viewer, `server/tabs.py`, `server/file_tabs.py`; spec in `.scratch/viewer-tabs/`).
- Recipe links: a tab link that says where its scene comes from (`/go?project=…&tab=…&from=cad/lamp:exploded`,
  `&worktree=`, ocpview's scene options) is built when the viewer does not hold the tab, by running `ocpview.py`
  in that folder of the project; a link followed from another site's page asks first (ocp_viewer
  `server/recipes.py`, `server/pages.py`, started with `--projects` and `--ocpview`; `ocpview.py` prints such
  links and starts the live viewer with the folder `cad_viewer` is cloned in as `--projects`).
- Machines: a switch at the right of the tab strip shows the live viewer of another machine in this page, over SSH
  (ocp_viewer `server/machines.py`, `static/js/machines.js`). The page is this server's, at `/viewer?machine=NAME`;
  only its websocket is relayed, through one `ssh -W` per connection, so the other viewer stays on its loopback,
  needs no change and no port is forwarded. The machines are the SSH names in `~/.config/ocp_viewer/machines` (`NAME`
  or `NAME:PORT`, one per line; the switch's `+` and right-click edit it); no other host is contacted. Links take
  `&machine=NAME`. Both machines should run the same `felix` build: the page and the other server talk directly.
- Model cache: the page keeps the models it drew, up to 1.5 GB, for every machine it showed, so a version step, a
  switch back or a machine switch is drawn from memory (ocp_viewer `static/js/model-cache.js`). The server sends a
  `model_ref` (key + config, `server/scene.py`) and the page fetches what it lacks from `/model?key=` (`pages.py`),
  never over the websocket, where the next click would wait behind it; the tab spins meanwhile, and a model whose tab
  was left still arrives for the next click. Another machine's models are fetched gzipped by this server and kept in
  `~/.cache/ocp_viewer/models` (3 GB; `machines.py`). A model new from a show still comes whole over the websocket.
  `preload all` after the `+` fetches every tab's model before its first click, one at a time and only while there is
  room (`static/js/preload.js`); the rest of another machine's go to the disk copy.
  The measure tools' model is loaded when such a tool is used, not on every switch (`sockets.py` `measure_due`).
  `Viewer.batchUpdates` paints a model's render and the setters after it once, and `clear()` disposes the old model
  after the next paint, so shader programs carry over (three-cad-viewer). The server unloads a model on disk after
  5 minutes unused and reads it back when needed (`scene.py`, `tab_store.py`).
- Joints (both; branches `joints` until merged, spec and tickets in `.scratch/viewer-joints/`): an agent declares
  revolute/prismatic joints, poses and pose-dependent parts with `show(joints=, poses=, pose=, pose_dependent=)`
  (ocp_viewer `mechanism.py`; saved configurations per tab in `server/tabs.py`, `python -m ocp_viewer poses`); a
  Joints panel with sliders, configurations (glide, Play, save), a collisions toggle, the pose kept per tab and
  copied by Ctrl+click on a tab, and a lock (J) that unlocks dragging joints in the view: a click on a jointed part
  selects its joint and shows its small Mayo-style handle (an arrow or an arc, in the section planes' look), dragged
  or by the part itself (ocp_viewer `static/js/joints-panel.js`), a slide with its parent slide in their plane
  (`Joint(drag_with=)`, `JointGizmo.dragWith`) and a joint's parts as an ancestor's (`drag_as`, `dragAs`); the
  renderer's group poses, collision check and joint handles (three-cad-viewer `Viewer.setGroupPoses`,
  `checkCollisions`, `setJointGizmos`; `src/scene/poses.ts`, `collisions.ts`, `joint-gizmos.ts`,
  `src/ui/joint-handle.ts`, shared look in `src/ui/viewport-handle.ts`). Demo: ocp_viewer `examples/joints_demo.py`.
  In compare (not its diff) one set of sliders moves the joints of every side (`.scratch/viewer-compare/spec.md`).
  Choices and the current pose (ocp_viewer and `ocpview.py`; branches `live-pose` until merged): `show(choices=)`
  with `Choice(name, options, at)`, an option picked in the panel that changes no geometry and that the model's own
  script rebuilds for; and the pose the user left a tab in, sent by the page when they let go and kept per tab by
  the server (`Tab.current_pose`, not across a restart), read with `ocp_viewer.current_pose` or
  `python -m ocp_viewer poses --current`. The demo's `--watch` rebuilds on it.

The history before 2026-12-11 (a branch per feature, merged into `combined`) is the tag `archive/feature-branches`
in each fork.

## Build and install

`.venv` here is the shared CAD venv: the patched viewer plus unpinned build123d, for every build123d project.
`./install-cad-venv` creates or updates it after a commit on `felix` in either fork. It builds the committed
`felix` branches, not the working trees, in `~/.cache/cad_viewer/`, outside Syncthing. A patched install shows as
`ocp-viewer 1.4.0+felix.1` in `uv pip list --python .venv`; plain `1.4.0` is PyPI's, without the patches. Running
viewers serve the new page on reload.

## Agent skills

- Issue tracker: local Markdown under `.scratch/`; see `docs/agents/issue-tracker.md`.
- Triage labels: the default five status strings; see `docs/agents/triage-labels.md`.
- Domain docs: single context; see `docs/agents/domain.md`.
