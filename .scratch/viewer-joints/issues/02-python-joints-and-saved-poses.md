# Python and server: Joint, Pose, show(joints=) and saved configurations

Status: resolved
Type: task
Repo: ocp_viewer, worktree `ocp_viewer/.worktrees/joints` (branch `joints`)

The "What the agent declares", "What travels to the page" and "Saved configurations" parts of `../spec.md`:
`Joint`, `Pose` and the keywords `joints=`, `poses=`, `pose=`, `pose_dependent=` on `show()` (in the manner of
`annotations.py` and `with_annotations`), validation with `ValueError`, the `mechanism` on the model root; the
server keeps saved configurations per tab, persisted with it (`tab_store.py`), kept across new shows, changed by
page messages (save, rename, delete) that ticket 03 will send, and readable by agents (`python -m ocp_viewer
poses [--project P] [--scene S]`, JSON out, plus a Python function).

Done when: pytest covers the encoding, every validation error, the saved-pose messages and persistence across a
restart; `make check` is clean for the new code.

## Comments

Done on ocp_viewer `joints` (commit d1d08b3). Code: `ocp_viewer/mechanism.py` (Joint, Pose, checking, glob
resolution), the show hook in `annotations.py`, `saved_poses` / `ask_saved_poses` in `show.py`, the `poses`
subcommand in `__main__.py`, `Tab.saved_poses` in `server/tabs.py`, `_saved_pose` / `_poses` / the carry-over in
`server/sockets.py`, persistence in `server/tab_store.py`. Tests: `tests/test_mechanism.py`,
`tests/test_saved_poses.py`.

**Python API.** `Joint(name, parts, axis, origin, at, limits, kind="revolute", parent=None, limit_notes=None,
follows=None, note=None)`, `Pose(name, note=None, **values)`, `show(..., joints=, poses=, pose=,
pose_dependent=)`, `saved_poses(project=None, scene=None, port=None) -> [{"name", "values", "note", "time"}]`
(RuntimeError for no viewer or no tab). All exported from `ocp_viewer`.

**Mechanism on the wire** (`data.shapes.mechanism`), exactly the spec's shape, with these rulings:
- `parts` and `pose_dependent` are **leaf** paths (a glob naming a group takes the leaves under it), deduplicated,
  in glob order. "A part in two joints" is checked on leaves.
- `axis` is normalised to unit length; `origin` is `null` for a prismatic joint given none.
- `follows` is `{"joint": "pitch", "ratio": -2.0}` or `null`. A follower may not follow another follower (one
  step only; TODO for gear trains), and a pose (agent's or `pose=` dict) may not set a follower's value.
- `pose`: a string, a values object (checked: known joints, within limits), or `null`. Numbers are floats.
- Mistakes raise ValueError: everything the spec lists, plus a bad kind, `lo > hi`, a non-number, a missing
  revolute origin, an unknown joint in a pose, `poses=`/`pose=`/`pose_dependent=` without `joints=`.
  `pose_dependent` globs that match nothing raise (see_through only warns).

**Saved configurations.** A saved pose is `{"name", "values": {joint: float}, "note": str|null, "time": epoch
s}`, kept on the `Tab` (not the version), so new shows, new versions and version steps keep them.
- Page → server, as tab actions (`U:{"command": "tab", "text": {...}}`), always naming the tab id so a switch
  crossing the message cannot misfile it:
  `{"action": "save_pose", "id": tab, "name": n, "values": {...}, "note": text|null}` (same name replaces in
  place), `{"action": "rename_pose", "id": tab, "name": n, "new_name": m}`, `{"action": "delete_pose", "id": tab,
  "name": n}`. Malformed requests are dropped with a server warning; refusals (rename onto a taken name, unknown
  name) come back as the `tabs` message's `notice`.
- Server → page: every entry of `tabs.tabs[]` carries `"saved_poses": [...]`; the server sends the `tabs`
  message after every change. Not merged into the mechanism: models are relayed as the bytes Python sent, never
  re-encoded, and saved poses change without a new model.
- Persisted in the tab store's index entry (`saved_poses`), FORMAT left at 1: older viewers ignore the key, and
  raising it would drop every kept tab. A closed tab keeps them; a show into a closed tab's name takes them over
  (closing to tidy must not lose them).
- Agents: command `C:{"type": "poses", "project": P, "scene": S}` answered `{"command": "poses", "ok": true,
  "tab", "project", "scene", "closed", "poses"}` or `{"ok": false, "tab_exists": false, "error"}`. Neither
  project nor scene = the tab on screen; project alone = the tab that project last had on screen. CLI: `python -m
  ocp_viewer poses [--project P] [--scene S] [--port N]` prints that answer (minus command/ok) as JSON; `main`
  became a click group with `invoke_without_command`, so `python -m ocp_viewer --port N` is unchanged.

**`pose=` naming a saved configuration** resolves in the page. Python checks it first: a name that is no agent
pose is looked up in the show's tab on the show's port; not there → ValueError listing both; no viewer → sent as
is. (Skipped in the core's offline test mode unless `port=` is given.)

For ticket 03 (page):
- Resolve a string `pose` against `mechanism.poses`, then the saved poses of the tab the model is for: compute
  its id from the model root's `project`/`scene` (`project + "\x1f" + (scene || "show")`, or the scene alone for
  no project), not from the last `tabs.active`: on a tab switch the server sends the model **before** the
  `tabs` message. A new tab that took over a closed tab's saved poses also gets its `tabs` message after the
  model; if a name is not found, keep it pending until the next `tabs` message, then drop it with a notice.
- A stored model replayed on a tab switch or reload still carries its `pose`; decide whether it wins again
  (the spec says a `pose=` in the show wins "when the model arrives").
- The server does not check saved values against the joints; refuse to save under an agent pose's name or "as
  built" on the page if that matters (the server allows any non-empty name).
- Page assets were copied into the worktree's `static/` (gitignored) from the main checkout; refresh
  `three-cad-viewer.esm.js` from ticket 01's build.
