# ocpview and the cad skill

Status: resolved
Type: task
Blocked by: 02, 03
Repo: cad_viewer, worktree `.worktrees/joints` (branch `joints`)

"Agents' side" in `../spec.md`: ocpview takes `assembly_joints()` from a module, `--pose`, `--poses`; a small
demo mechanism for the skill and tests (a two-joint gimbal of boxes and cylinders, with a follower and a
pose-dependent part); the `cad` skill's "Viewing and review files" section says how to declare joints.

Done when: `skills/cad/scripts/test_ocpview.py` covers the new options; a live demo in the viewer works end to
end with the patched viewer from the worktrees.

## Comments

Done on cad_viewer `joints` (worktree `.worktrees/joints`), commit c1bc3da: `skills/cad/scripts/ocpview.py`,
`test_ocpview.py`, `skills/cad/SKILL.md` ("Moving parts: joints, not a function per pose"), and the template
`skills/cad/examples/gimbal.py` (the ocp_viewer demo's gimbal as a module: `assembly_parts()` + `assembly_joints()`).

**Convention.** `assembly_joints()` returns `{"joints": [Joint], "poses": [Pose], "pose_dependent": [globs]}`
("poses" and "pose_dependent" optional; another shape raises naming the right one). The joints describe the parts
as the function builds them (`at` = the built pose). Every function of the module built at that pose (variants)
shares `assembly_joints()`; a function built at another pose has its own `<function>_joints()`, which ocpview takes
first. No arguments: a module that needs one function per pose is what joints replace. Several module inputs:
their joints are concatenated.

**Globs.** ocpview flattens labelled Compounds into `parent/child` parts shown as `parent∕child` directly under the
root, so ocp_viewer's own matching (name, path, path end) would not find `"head"`. ocpview matches the joint and
`pose_dependent` globs on its labels as `--only`/`--transparent` do (label or first segment) and sends the matched
parts' exact names (glob characters escaped). A glob naming no part raises. With `--only`/`--hide`, a joint whose
parts are all hidden is dropped with its values in the poses; if a shown joint hangs on it (parent or follows),
ocpview refuses and suggests `--focus` (its motion would be missing).

**CLI.** `--pose NAME|pitch=80,yaw=40` for pictures and `--live`; `--poses` prints `saved_poses()` of the tab for the
folder (and `--tab`), JSON, asked from the project's python. `--list` prints joints and poses. `shot(...,
joints=, poses=, pose=, pose_dependent=)`; `joints=` also takes the dict `assembly_joints()` returns.

**Saved names on the headless viewer.** show() checks a pose name against the show's own port, and the headless
viewer has no such tab, so ocpview looks a name that is no agent pose up in the live tab (`saved_poses`), fits the
values as the page does (unknown joints and followers left out, clamped) and sends values to the headless viewer
and the name to the live one (its panel then marks the configuration).

**Framing.** Pictures were framed on the as-built shapes, so a raised arm left the frame. `_posed` applies the
placement rule in Python (build123d rotate/translate copies) for the framing box only; the camera distance stays
the viewer's own. Its turning direction agrees with the page's (checked on screen and by a test).

**Also fixed:** the background service now restarts when a request comes from another version of `ocpview.py`
(path + mtime), as it did for another venv; before, it silently ignored new keys like `pose` (SESSION.md entry).
`OCPVIEW_PORT` / `OCPVIEW_LIVE_PORT` run a separate instance (state in `~/.cache/ocpview-<port>`), used for the
end-to-end run below. Degrades: with an older ocp_viewer, importing `Joint` fails with a hint to update the viewer;
`--pose`/`joints=` refuse; a module with joints but no `--pose` would be shown as built with a note.

**Tests:** `test_ocpview.py` 31 tests, all pass with the worktree's ocp_viewer on `PYTHONPATH`; with the installed
viewer the 12 joints tests skip and the rest pass.

**End to end:** a viewer from the ocp_viewer worktree on 3987 as the live viewer, ocpview's own headless one on 3988:
`gimbal --pose reach --live`, `--pose stowed` (framing), `--pose low`, a configuration "too low" saved through the
page's tab action, read back with `--poses`, shown with `--pose "too low"`, and `shot()` with the dict and a saved
name. Pictures: `../ocpview-gimbal-reach.png`, `../ocpview-gimbal-stowed.png`, `../ocpview-gimbal-low.png`,
`../ocpview-gimbal-saved-too-low.png`. The pose-dependent cable is drawn ghosted (lighter) off as built.
