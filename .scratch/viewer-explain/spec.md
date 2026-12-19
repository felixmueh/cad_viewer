# Explaining a design in the viewer: labels that place themselves, HUD drawings, 2D drawings

Status: open (handoff for the implementing agent; nothing built, no tickets cut yet)

Felix asked for this on 2026-12-19 after a guided tour of ten labelled tabs explained a mechanism to him
(`show(labels=, dims=, highlight=, caption=)`, one `ocpview.shot(..., live=True, tab=...)` per stop). He likes
it much more than sheets of rendered pictures and wants it to become the normal way an agent explains a design.
Four things stood in the way. This file says what he wants and where the code is; the design inside each item
is yours. Cut tickets under `issues/` as you go.

## What exists

- Python: `ocp_viewer/ocp_viewer/annotations.py` (`Label(at, text, color, leader)`, `Dim`, `Highlight`,
  `encode_annotations`, `show()`'s docstring). `skills/cad/scripts/ocpview.py` passes them on (`shot(labels=,
  dims=, highlight=, caption=)`, `--label`, `--dim`, `--caption`) and `skills/cad/SKILL.md` documents them.
- Renderer: `three-cad-viewer/src/scene/annotations.ts`. Dims and labels are drawn on a 2D canvas over the
  frame, anchored to model points, and screenshots carry them. Highlights are lines and faces in the scene.
  `place()` already moves a plate off other plates (dims fully; a label only tries the asked place, then
  above, below, right, left of it).
- `AnnotationLabel.group` (renderer only): a label attached to a model-tree group travels with it in move
  loops, explode and animation. Python's `Label` has no such field.
- Joints: `ocp_viewer/ocp_viewer/mechanism.py`, `server/static/js/joints-panel.js`, renderer
  `src/scene/poses.ts` (`Viewer.setGroupPoses`). A joint can follow others by a Python function that is
  sampled into a table the page interpolates (`Joint(follows=)`, `TABLE_SAMPLES`). The page reports the pose a
  tab was left in (`current_pose`, `python -m ocp_viewer poses --current`; `examples/joints_demo.py --watch`).

## 1. Labels place themselves; saying where is one word

Today a label with a leader needs `leader=(dx, dy)` in screen pixels (y up). The author renders, looks,
adjusts and renders again, per label and per stop; the result still overlaps at another window size or camera.

Wanted:

- `Label(at, text)` alone gives a readable result: the plate beside the model, not on it, with a leader line,
  clear of other plates, leaders and dims, and inside the frame. Chosen in the renderer per frame, since only
  it knows the camera and window. It must not jitter while the camera turns (keep a side until it fails).
- When the author cares, a hint without pixels: a side (`side="left"`, `"up-right"`, ...) and perhaps a
  distance word or a factor. Pixel and model-point leaders keep working.
- `ocpview.py`'s `--label` and the skill text get the same.

## 2. Labels, dims and highlights ride on moving parts

A tab with joint sliders can carry no labels today, because they stay where the part was built.

Wanted:

- `Label(..., on="part or group name")`, resolved like a joint's `parts` (names, globs), sent as `group`.
  Check that a slider, a configuration's glide and Play redraw the overlay; it is keyed on the groups' places.
- The same for a `Dim` end (each end on its own part, the text measured live when none is given: a gap that
  closes as the joint turns) and for a `Highlight`.
- A label's text may show a joint's value (see 5).

## 3. HUD drawings

A drawing pinned to the screen, not to the model: a small plot (force against angle), a sketch, a legend, a
longer text than the one-line caption.

Wanted:

- `show(hud=[...])` or similar: an SVG or PNG (matplotlib writes both) in a corner or at a given place, with a
  size, drawn in the overlay so screenshots carry it; several per tab. Optionally tied to a model point by a
  leader line.
- A way to mark "now" on a plot from the joints (see 5), without a round trip to Python per slider step.

## 4. 2D drawings, section-style

Explanations are often 2D: the model cut by a plane, seen flat, with lines drawn on it (a lever arm, an angle
arc, a force arrow, a centre mark, a dimension). Today that is hand-built build123d edges passed as
`Highlight`s, in the scene only.

Wanted:

- A small Python drawing vocabulary on a plane: line, polyline, arc, circle, arrow, angle arc with its value,
  cross or centre mark, text, hatch or fill; with colour, width and dash. Drawn in the scene on that plane,
  readable from any side and not hidden by the model unless asked; attachable to a part like a label (2).
- A section-style view: the model's outline on a plane (the cut faces, as the section planes show them) as a
  flat 2D picture with such a drawing on top. Either a camera preset onto the cut model, or a true 2D inset
  in the HUD (3) beside the 3D view. Felix's words: "have a 3D thing in the view and then add a 2D drawing on
  top for the explanation". Prototype both before choosing.

## 5. All of it updates when the assembly moves

Felix wants to drag a slider and see the explanation follow: the label's number, the plot's cursor, the
drawing's lines. Two routes, both needed:

- In the page, instant: a value given as a Python function of joints is sampled into a table, as
  `Joint(follows=)` does. Use it for a label's text (`text=lambda pitch: f"{force(pitch):.0f} N"`), a plot's
  cursor, and a drawing's points.
- From the script, for what a table cannot hold: the script reads the pose the tab was left in and sends new
  annotations. That needs an update of a tab's annotations (labels, HUD, drawings) alone, without resending
  the model, and `ocpview.py --live` needs a watch mode like the demo's `--watch`.

## Done when

- The guided tour can be rebuilt with no pixel offsets and reads well at two window sizes.
- A tab with sliders shows labels on its moving parts, a live gap dimension and a plot whose cursor follows
  the slider.
- One stop explains a lever arm as a section-style 2D drawing.
- `skills/cad/SKILL.md` teaches all of it briefly; tests in both forks and `test_ocpview.py`.

## Order and limits

2 is small and unblocks slider tabs: do it first. Then 1, 3, 4; 5 runs through 2 to 4. No physics and no
constraint solving in the viewer: it shows what Python declares. Keep the JSON additive, so older pages and
saved tabs still load.
