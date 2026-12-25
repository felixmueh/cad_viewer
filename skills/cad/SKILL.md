---
name: cad
description: CAD modelling of parts and assemblies in build123d, OpenSCAD or Onshape (FeatureScript via MCP). Use when designing, changing or checking a model, exporting STEP/GLB for review, writing a hardware list, or briefing a sub-agent for CAD work.
---

# CAD

The project's `AGENTS.md` overrides this skill. Project specifics (dimensions, folders, document IDs) live there.
A part that will be printed: load the `3d-printing` skill when choosing its material, sizing its holes, fits or
nut pockets, choosing its print orientation or exporting it. Resolve material and load direction early when they
affect the geometry, tolerances or joints. Talking a design through with the user: the `cad-discuss` skill.
If the user's own instructions name personal CAD notes (their viewers, printer, shops), read them too; they
override this skill where they conflict.

## Tools
- **build123d** (Python on OpenCascade) for all new CAD. Every build123d project runs in the shared CAD venv
  that `cad_viewer/install-cad-venv` builds (`cad_viewer/.venv`, build123d unpinned), with `cad_viewer/` next
  to the projects: the CAD folder's `.venv` is a relative symlink to it, made with one line, e.g. in
  `<project>/cad`: `ln -s ../../cad_viewer/.venv .venv`. Run scripts with `.venv/bin/python file.py`. In a worktree that
  relative link dangles: run the shared venv's python there; ocpview falls back to it by itself.
- Check signatures with `inspect` before using an API (it changed in 0.14). Don't guess arguments.
- **Printed parts: build every standard printing feature with `b3dprint`** (`cad_viewer/b3dprint/`, in the shared
  venv): holes, screw seats, nut pockets, print-pause inserts, printable edges, named by print orientation. Its
  README lists them; its `tolerance` profile does the hole compensation; `b3dprint.hardware` holds measured parts.
  Two parts that join: `b3dprint.connectors` first (spline, face teeth, lip, dovetail, jigsaw, ball coupling, snap pin,
  clip, bayonet, hinge); both halves, their hardware and a `fit_test` come from one call.
  A visible edge that should look soft: `b3dprint.smooth.edge_smooth`, curvature-continuous where a fillet is not.
  A feature you build by hand that other parts will need too: offer the user to promote it into `b3dprint`.
- **OpenSCAD** only for older parts and for rendering PNGs: export an STL, write a tiny `.scad` that `import()`s it
  (camera, colour, a `difference()` cube for sections), run `openscad -o x.png --camera ... --imgsize ...`
  (`--render` only for closed meshes).
- Wrap fragile OCCT operations: a `safe_fillet` that retries smaller radii and warns, a `safe_chamfer` that skips with
  a warning. Never fail silently. When a fillet won't build, model the round as solids (corner block + torus) instead.

## Code habits
- Units in mm. The file header states the coordinate frame (axes, origin, which way is front and up), how to run it,
  what it writes, the print orientation and the assembly order.
- Parameters at the top of each file; shared dimensions in a common module (e.g. `*_common.py`) that every part
  imports. Comment each parameter with its meaning, source and the date of any decision. Mark unmeasured values
  `UNMEASURED` or `ASSUMED`; replace them as the user measures.
- An `assert` for every clearance, wall and fit that matters, with a message naming the value. A known shortfall
  the user hasn't decided is a printed `WARNING (open)`, never a fudged number; once they accept it, it becomes a
  named, asserted exception with the date.
- `check(shape, name, vol_range)` per part: valid, a single solid, volume (cm³) in range; prints faces, volume, bbox.
- `export_part(shape, name)` writes STEP + STL + 3MF in print orientation.
- Each part module offers `assembly_parts() -> [(label, shape, Color), ...]` in global coordinates.
- **Assembly script**: collects every part (unique labels) and runs a **pairwise interference check** (bounding-box
  prefilter, then `(a & b).volume > 1 mm³`), with an explicit `EXPECTED` set of by-design overlaps (screws in nuts,
  press fits, simplified hardware), each commented. Expected result: none else. Then one STEP and one GLB.
- After a change, run every script that imports the changed module, not only the one you edited.
- Back up a file (to the scratchpad) before a big edit. One commit per change, holding only your files.

## Viewing and review files
- **One GLB per assembly** with named, coloured parts (`shape.label`, `shape.color`, a labelled `Compound`,
  `export_gltf(..., binary=True)`), plus a **STEP** of the same compound for B-rep CAD such as Onshape (measurable).
- **Pictures: `scripts/ocpview.py`**, a screenshot through the OCP CAD Viewer the user watches live (this repo's forks), about
  1 s once the model is built. Use it for every picture: your own checks each iteration (Read the PNG before reporting)
  and the pictures for the user (what they get: `cad-discuss`). One line, run in the folder of the build123d modules,
  model coordinates in mm:
  `scripts/ocpview.py lamp_vertical -o x.png --view right --cut x=0 --focus slider --dim 0,-75.5,-205:0,-75.5,-200`
  - Input: `module[:function]` (default `assembly_parts`) or a file, also outside a project: STEP, STL, 3MF or GLB
    (each 3MF/GLB object is a part, named as in the slicer; Draco-compressed GLBs, such as Blender assets, fail
    with "holds no triangles"). `--list` prints the part names; `--help` the rest (`--only`, `--label`, `--holes`).
    A folder with an `__init__.py` is a package: its modules are imported by their dotted name (as pytest does),
    so variants of a design in one folder share a `common.py` by relative import (`from .common import ...`).
  - The user's live view: one viewer (port 3940), a row of projects over the tabs of the project on screen. `--live`
    shows your scene in your project's tab "main" (in a worktree, a tab named after the worktree), also before they
    open the page; add `--tab NAME` for a tab of its own, one per thing to show side by side (options A and B).
    `--open FILE` opens a STEP/STL/GLB/3MF in a tab that reloads whenever the file changes: use it for the exported
    assembly. While the user looks at another project, your scene does not take the screen: its tab and project get a
    dot. Every `--live` and `--open` call (and `shot(live=True)`) prints `tab link: …`, which gets them to that tab,
    open or closed: whenever you tell them what you showed, give them that tab's link. A `--live` link is a recipe
    link where it can be (one module or file, in a project cloned beside `cad_viewer`): it carries where the scene
    comes from (`&from=cad/lamp:exploded`, the worktree, the scene options), and a viewer that does not hold the tab,
    on another machine or weeks later, builds it from the files. Links in a document that outlives the session must
    be recipe links: copy the printed one whole. Keep the viewer running: its tabs survive a restart, but
    `--stop-live` stops the view the user may be looking at.
  - Versions: `--live --new-version[="NAME"]` (`shot(..., new_version=)`) keeps the tab's scene so far as an
    earlier version and puts yours on top. Use it for a new iteration the user may want to compare with the last (a
    thicker wall, option B of a part in the same tab), named by what changed; leave the name out only when nothing
    short says it, and the page names the version by its time. Plain `--live` replaces the newest version: use it
    for re-shows while you work, so versions don't pile up. Tell the user they step between them with `[` and `]`.
  - See-through parts: `--transparent=PAT` (`shot(..., transparent=)`), not an alpha in the colour, which the user
    cannot undo; these start as their right-click > "Make transparent" leaves them, so they can switch them back.
  - Labels place themselves: `--label x,y,z:text` (`Label(at, text)`) puts the plate beside the model with a line
    to the point, clear of other labels and inside the picture, for any window size and camera. Don't tune pixel
    offsets; when a label should rather sit on one side, say so: `--label x,y,z,left:text` (`side="left"`).
  - Anything the line can't say (shapes from your own script, any `ocp_viewer.show` option): `shot()` in
    `scripts/ocpview.py`; read its docstring.
- **Moving parts: joints, not a function per pose.** An assembly with moving parts builds its parts in one pose (as
  built) and declares the motion in `assembly_joints()` beside `assembly_parts()`, returning `{"joints": [Joint],
  "poses": [Pose], "pose_dependent": [globs]}` (`from ocp_viewer import Joint, Pose`; template: `examples/gimbal.py`).
  ocpview passes them to the viewer, where the user moves the joints, sees collisions and steps through the poses.
  - Each joint's `at` is its value in the built geometry; axes and origins are model coordinates as built; parts are
    globs on labels, as for `--only`. A function that builds the parts at another pose needs its own
    `<function>_joints()`. `--list` prints the joints and poses.
  - A part belongs to one joint and moves with every `parent` up its chain. A part that moves two ways without a
    part in between (a sleeve sliding across and along) sits on the second of two joints; the first has `parts=[]`
    and is the second's `parent`.
  - Followers have no slider. `follows=("pitch", -2)` is a gear: in proportion to one joint. A part whose place
    several joints set, or not in proportion (a part held by a constraint, a link of a four-bar), gets
    `follows=(("pitch", "yaw"), function)`: you solve the constraint in Python and give the solution as
    `function(pitch, yaw) -> this joint's value`; one to three leaders, each a joint with a slider. It must give
    the joint's `at` as built. The viewer samples it over the leaders' limits and reads between the samples.
  - Limits: keep your range sweep (the interference check at each step) and report what it finds as `limits`, with
    `limit_notes` naming what stops each end. The viewer displays them; it does not search for them.
  - `poses`: the configurations worth reviewing (rest, working pose, each extreme), named, with a `note`.
  - `pose_dependent`: parts right only as built (cables, springs, belts); the viewer ghosts them in other poses and
    leaves them out of its collision check.
  - Annotations ride on moving parts with `on=`: `Label(at, "arm", on="arm")`, `Highlight(face, on="arm")`, and a
    `Dim(a, b, on=("head", None))` per end (None stays put), whose length is then measured where the ends are drawn:
    a gap that closes as a joint turns. Points are given as built; `--label x,y,z@PART:text` and
    `--dim x,y,z@PART:x,y,z` on the command line. Use it to explain a tab with sliders.
  - Explanations that follow the sliders: a label's text may be a function of joints
    (`Label(at, lambda pitch: f"{force(pitch):.0f} N")`), and `shot(..., hud=[Hud(figure, cursor="pitch")])`
    pins a matplotlib plot to a corner of the view with a line at the joint's value (`cursor=("pitch", fn)` adds a
    dot on the curve); `Hud(text=...)` for a longer note than the caption, `Hud(..., at=point, on="part")` to point
    at the model. What a function of joints cannot give, the module computes per pose in `assembly_explain(pose)`
    (see "explanations that follow the pose" in `ocpview.py`); `--live --watch` calls it again whenever the user lets
    go of a joint and replaces the tab's annotations without resending the model (from a script of your own:
    `ocp_viewer.annotate(project, scene, labels=...)`).
  - 2D explanations on a plane of the model: `shot(..., drawings=[Drawing(Plane.XZ, [CentreMark(axis),
    Arrow(g, below_g), Distance(a, b, "lever arm"), Angle(axis, 20, 0, -pitch)])])`, items in the plane's (u, v),
    drawn over the model from any side; `items` may be a function of joints (`lambda pitch: [...]`) so the drawing
    follows the slider. Over a cut (`--cut y=0`, view square to it) it reads as a section drawing.
  - Dragging in the view: a part on two slides (x, then a height under it) follows the mouse in their plane when the
    height takes `drag_with="x"`. A joint whose parts should pull the slides that carry them instead of turning it
    (a motor flipped to either side of its wheel) takes `drag_as="height"`; it is then turned by its own handle.
  - Pictures at a pose: `--pose NAME` or `--pose pitch=80,yaw=40` (`shot(..., joints=, pose=)`).
  - The user saves configurations in the viewer: `--poses` prints the tab's as JSON, and `--pose NAME` shows one.
  - Options that are not a position (which side a motor sits on, one of two arrangements): `"choices":
    [Choice("drum", ["outside", "inside"], at="outside", note="...")]` in `assembly_joints()` (`from ocp_viewer
    import Choice`; `"joints"` may then be left out). The user picks an option in the Joints panel; the viewer
    changes no geometry for it. Build the parts for each choice's `at`, and build again when they pick another
    (next bullet). `--list` prints the choices.
  - Following the user: `ocp_viewer.current_pose(project=, scene=)` returns the pose they left the tab in,
    `{"values": {joint: value}, "choices": {name: option}, "time": seconds}`, sent when they let go of a joint or
    pick an option (None before that). For parts that follow from the positions (a belt between two pulleys, a
    cable), run a watcher: poll it, and when `time` is newer, build again with the values as the joints' new `at`
    and the picked options as the choices' `at`, and show the tab again.
- **A pasted viewer line** (the user's right-click > Copy for agent: `[project] /Group/slider face#246 Cylinder centre=…
  | click=… | view: --view … --cut …`) names a part, face, edge or vertex: get the build123d object with
  `find(parts, line)` from `scripts/ocpview.py` (by index while the model is unchanged, else by the signature). Its
  `view:` part is ocpview options for the same picture; a `pose:` part (the joint values it was posed at) goes to
  `--pose`. The signature is the as-built part's, the click point where it was drawn.

## Hardware lists
- In build123d, look in [bd_warehouse](https://bd-warehouse.readthedocs.io/en/latest/) first for standard hardware.
  Use the exact standard, series and size. Check the mating dimensions against the actual hardware or supplier drawing.
  If a part is missing, use supplier CAD or a dimensioned reference and consider contributing a generic part upstream.
  Apply local print compensation to holes and pockets.
- Gears: [py_gearworks](https://py-gearworks.readthedocs.io/en/latest/) (in the shared venv) draws spur, helical,
  herringbone, bevel, cycloid and internal ring gears and planetary sets, and places a pair in mesh (`mesh_to`) with
  a given `backlash`. It checks no strength. Worm gears: bd_warehouse. Don't write involutes by hand.
- A table per assembly: part, per unit, total, with norms (DIN/ISO) and the shape; cut lengths and tools needed;
  drilling notes for every hole drilled by hand (drill size, which screw, countersink).
- Order lists: the user's currency and shops, with links. Mark prices **(p)** read on the product page, **(s)** from a search
  snippet, **(est.)** estimated. Watch pack sizes and shipping thresholds.
- Ask what the user already has at home before listing it; measured hardware replaces nominal sizes in the code.

## Sub-agents
- Start a **fresh** agent (not a fork) for a CAD change, a review or a side task. Forks inherit discarded ideas and
  misreadings.
- Brief: the goal, the confirmed decisions (parts named by DIN number and shape), the files it owns, the files to
  read (`AGENTS.md`, the CAD files) instead of retelling history, the checks to run, and what to report.
- For creative exploration, give the constraints only; don't seed it with your own ideas.
- Two agents never edit the same file at once. Parallel sessions on one project work in separate **git worktrees**
  (follow the project's git guidance).

## Onshape via MCP (if available)
- Every call uses the user's Onshape API allocation: test in small steps. Auth problems: the user re-runs `/mcp`.
- Workflow: `test_featurescript` for the library version, iterate with `test_feature` until it evaluates, then
  `create_geometry` (or `put_featurescript` into their own Feature Studio).
- FeatureScript gotchas (each failed with only "no features found"): quote map keys; no `color(...)`; define helpers
  **above** the feature and don't name them after built-ins (`box`); give each parameter its **own** bound spec whose
  middle value matches the defaults map (the UI takes the bound spec's default, `test_feature` the map).
- No assemblies with mates through the MCP (Part Studio features only): add mate connectors for the user to use.
