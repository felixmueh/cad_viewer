# 02 Labels place themselves

Status: resolved
Spec: ../spec.md, item 1

## Decided (by the implementing agent)

- `Label(at, text)` alone: the page places the plate (`place: "auto"` on the wire). `side="left"`, ... says
  where it would rather go (`place: "left"`); `distance=` is a factor on the leader's length. `leader=(dx, dy)`
  or a model point places it by hand as before; `leader=False` puts the plate on its point (the old default);
  `leader=True` is the default now. A page from before `place` draws the plate on its point.
- Renderer (`drawPlacedLabel`): 16 directions × 8 gaps, scored: covering parts (each leaf's box corners
  projected, their convex hull, the plate sampled 5×3), crossing dimension lines, leaders and plates, leader
  length, turning from the preferred side (asked for: strong; default away from the model's centre: weak).
  Hard rules: inside the frame, over no other plate. The last frame's choice is kept while it breaks no hard
  rule and costs at most 2.5 more, so plates do not jitter while the camera turns.
- Plates placed by hand go first, placed ones after; dimension texts keep off the leaders.
- Keep-out areas: `Viewer.setAnnotationKeepOut(() => elements)`; the view cube always, ocp_viewer's Joints panel
  from `viewer.html`. Used only when the frame is the live canvas's size (a capture has no panels over it).
- ocpview: `--label x,y,z,SIDE@PART:text`; the cad skill says not to tune pixel offsets.

## Comments

- 2026-12-19: checked by eye on the joints demo at 1300×800 and 900×600, as built and at pitch 40
  (screenshots in the session's scratchpad, not kept).
