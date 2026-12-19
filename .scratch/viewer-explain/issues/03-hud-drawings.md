# 03 HUD drawings

Status: resolved (2026-12-20, branches `explain`)
Spec: ../spec.md, item 3

## Decisions

- `Hud(image | text, corner=, width=, at=, on=, cursor=)` in ocp_viewer, `show(hud=[...])`. An image is a
  matplotlib Figure (saved as SVG), SVG text or bytes, PNG bytes, or a file's path; a text is lines on a plate.
  Width defaults to the picture's own, at most 360 px.
- Placement: the four corners, several in one corner stacking away from it; each slides along its edge until it
  is clear of what is already placed (the caption, the scale bar, the view cube, the glass tree and info panel,
  the host's panels: the Joints panel in ocp_viewer). Labels are placed after the HUD and keep off it.
- A leader: with `at`, a line from the picture to that model point; `on` rides the point on a part as for labels.
- The "now" cursor: `cursor="pitch"` draws a vertical line at the joint's value on the plot's first axes (linear
  scales), mapped by the axes' position in the figure and their limits, which Python reads from the Figure;
  `cursor=("pitch", fn)` adds a dot at `fn(pitch)`, tabulated as `Joint(follows=)` is. The page passes the
  Joints panel's values to the renderer (`Viewer.setAnnotationValues`) on every pose.
- The HUD goes to the first side only in compare, as the caption does.

Demo: ocp_viewer `examples/joints_demo.py`, tab gimbal (a plot of the lamp's height over pitch, top left).
