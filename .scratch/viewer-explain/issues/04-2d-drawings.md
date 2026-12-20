# 04 2D drawings on a plane, section-style views

Status: resolved (2026-12-20, branches `explain`): route A (Felix, 2026-12-20)
Spec: ../spec.md, item 4 (prototype both section-style routes before choosing)

## The drawing vocabulary (built)

- ocp_viewer `drawing.py`: `Drawing(plane, items, on=, color=, width=)` with `show(drawings=[...])` and
  `annotate(drawings=)`. The plane is a build123d `Plane` or `(origin, normal[, x_dir])`; items are in its (u, v):
  `Line`, `Polyline` (closed, fill), `Arrow` (both), `Distance` (arrows both ends and its length or a text),
  `Circle`, `Arc` (arrow), `Angle` (arrows and its value), `CentreMark`, `Text`, `Hatch` (outline and lines at an
  angle and spacing); each with `color`, `width` (screen px) and `dash`.
- Python turns them into paths of model points and texts; the renderer's overlay draws them over the model,
  readable from any side (texts on a light backing, arrowheads in screen space). Not hidden by the model: a
  depth-tested option ("hidden unless asked") is not built.
- `on=` rides the whole drawing on a part. `items` may be a function of joints: tabulated (61 samples for one
  joint, 13 for two, 7 for three) and read between samples where the frames agree item for item, so a force
  arrow stays vertical while the arm it acts on turns.

## The two section-style routes (prototyped)

Demo: ocp_viewer `examples/lever_arm_demo.py`, project joints-demo, tab "lever arm: section view" (A); route B
was its tab "lever arm: inset" until the decision (in the history of the ocp_viewer `explain` branch, 1386d22).

- A, a camera preset onto the cut model: clip plane at the drawing's plane, ortho camera square to it, the
  drawing live over the cut model. Follows the slider in the page, with no script running. Costs: the cut works
  only while the Clip tab is open, so its panel and the section plane's drag handle show; the 3D view becomes the
  explanation (no 3D beside it); the parts behind the plane show unhatched, which can confuse the section.
- B, a true 2D inset in the HUD: Python sections the posed parts (build123d `section`) and draws them with the
  drawing in matplotlib, a picture beside the normal 3D view; a dashed outline marks the plane in 3D. Costs: a
  picture of one pose, redrawn by a script per pose (`--watch` there, `annotate`), about a second each; the
  section's posing is the script's (the demo rotates the arm's leaves itself); small text at HUD size.

## Decision

Route A, the drawing live over the cut model seen square (Felix, 2026-12-20). Route B's prototype (the
matplotlib section inset) was dropped from the demo; the drawing vocabulary serves A as it is. Its first cost
is gone: the Clip tab became a Sections tool in the toolbar (Felix, 2026-12-20), and a cut holds on any tab with
the tool closed, so the demo shows no panel and no handle. The other two costs above stand.
