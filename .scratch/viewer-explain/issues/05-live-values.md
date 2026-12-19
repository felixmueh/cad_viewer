# 05 Explanations follow the pose

Status: resolved (2026-12-20, branches `explain`)
Spec: ../spec.md, item 5
Blocked by: 01

## Decisions

- In the page: a `Label`'s text may be a function of joints (its parameter names name them) or `(names, fn)`;
  Python tabulates it as `Joint(follows=)` is (`TABLE_SAMPLES`), and the renderer shows the text at the nearest
  sample of the joints' values. A HUD cursor and its dot are tabulated the same way (ticket 03). Drawings'
  points (item 4) are not done yet.
- From a script: `ocp_viewer.annotate(project, scene, dims=, labels=, highlight=, caption=, hud=)` replaces the
  annotations of a tab's newest version and leaves its model, camera and pose. The server resolves `on=` against
  the model it holds (`annotations` command; the `mechanism` command gives the joints to tabulate live texts
  against), keeps the message after the model in the tab's scene (replayed to a page that opens, saved with the
  tab, dropped by the next model) and relays it when the tab is on screen. The page calls
  `Viewer.setAnnotations`, which swaps the annotation layer only, its followers made at the as-built pose.
  The commands time out after 10 s, so a viewer from before them is named rather than waited on.
- ocpview: a module declares `assembly_explain(pose)` (or `<function>_explain`) beside its parts, returning
  show()'s annotation keywords for `pose` = {"values", "choices"}; ocpview shows them at the scene's pose (as
  built or `--pose`). `--live --watch` keeps running: when the user lets go of a joint it explains that pose
  with `annotate`; when a .py file changes it shows the scene again at the pose the user left the tab in. A pose
  the tab held before the watch's own show is ignored (the show put the joints back).
- Not done: a choice picked in the panel is passed to `assembly_explain` but does not rebuild the parts (ocpview
  has no way to build a module for another option); the demo's own `--watch` does that for its model.
