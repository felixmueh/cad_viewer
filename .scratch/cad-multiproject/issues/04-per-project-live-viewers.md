# 04: Per-project live viewers, started on demand

**What to build:** the first ocpview call in a project (picture, `--list` or `--live`) starts that project's live
viewer if it is not running: detached from the agent's session, on the project's fixed port, titled with the project
name, from the shared venv, with no idle stop. It prints the viewer's URL once, when it starts it. Ports come from a
small registry: caro_tisch keeps 3940, 3941 stays the headless screenshot viewer, new projects get 3942 and up. A
project is the Git top-level folder of the working directory; a worktree is its own project (title like
`caro_tisch:x`). `--live` shows in the current project's viewer; a new option stops it. A viewer already listening on
the project's port (Felix's hand-started one) counts as running.

**Blocked by:** 02, 03

**Status:** resolved

- [x] Shots in two projects start two live viewers on their registry ports, each printing its URL once.
- [x] `--live` in each project shows only in that project's viewer; the other's scene and camera are untouched.
- [x] The viewers survive the agent session that started them; the stop option ends one.
- [x] The existing caro_tisch viewer on 3940 is adopted, not restarted.
- [x] The cad skill tells agents about the live viewers in one or two short lines.

## Comments

2026-12-10, home repo 8def662 (`ocpview.py`, cad skill):

- Project = `git rev-parse --path-format=absolute --show-toplevel` of the working folder; a worktree is titled
  `main:worktree` (main = parent of `--git-common-dir`). Outside Git there is no live viewer (`--live` says so).
- Ports: `~/.cache/ocpview/live-ports.json`, `{project folder: port}`, under a flock; seeded with caro_tisch 3940,
  new projects get the lowest free port from 3942 (skipping 3941 and anything listening). When a new project is
  added, entries whose folder is gone (removed worktrees) are dropped and their unit stopped, so the port is reused.
  ocpview does not use `~/.ocpvscode` for this.
- Running = the port is listening (read from `/proc/net/tcp*`, not by connecting, so Felix's viewer log gets no
  failed handshakes) or the unit `ocp-viewer-PORT` is active. Otherwise ocpview runs
  `systemd-run --user --unit=ocp-viewer-PORT --collect --working-directory=<project> --setenv=PYTHONUNBUFFERED=1
  <shared venv>/bin/python -m ocp_viewer --host 127.0.0.1 --port PORT --title <project>` (the shared venv whatever
  the project runs) and prints `live viewer of <project> started: <URL>` once. A viewer started by a `--live` call
  has no page yet and would drop the scene, so that call skips the live show and says "open it, then repeat
  --live". `shot()` does the same for its folder; `live=True` uses the project's viewer.
- `--stop-live` stops the project's unit (a hand-started viewer without a unit is reported, not killed).
  `~/.ocpvscode`: SIGTERM skips ocp_viewer's `del_port`, so ocpview drops ports nobody listens on when it starts a
  live viewer, after `--stop-live` and when its headless service stops. `OCPVIEW_LIVE_PORT` is gone.
- Checked: a shot and `--list` in caro_tisch/b3d adopted 3940 (no URL printed, unit MainPID 908131 and start time
  15:09:51 unchanged, nothing shown into it). `tablet_bracket:bracket_stop` in 3d_print started 3942 (title
  `3d_print`), a 3d_print worktree started 3943 (title `3d_print:ocpview-test`), each printing its URL once only.
  With a headless Chromium on each, `--live` (front, then top, with distinct captions) landed in the right viewer
  (status model_seq and screenshots through each page); a second `--live` in the worktree left 3942 byte-identical
  (model_seq 1). `shot(live=True)` from the worktree went to 3943. The units run in their own cgroups under
  `app.slice`, not the agent's scope. `--stop-live` stopped 3943; `--live` then restarted it with the repeat hint;
  removing that worktree and adding another stopped the old unit and gave the new one 3943. Afterwards all test
  viewers stopped, worktrees removed, `~/.ocpvscode` lists only 3940 (3939, 3942, 3943, 3960 and 3941 pruned).
- Left: caro_tisch's 3940 viewer (hand-started, no `--title`, no `PYTHONUNBUFFERED`) keeps its plain title until it
  is stopped and the next ocpview call in caro_tisch starts it the new way; ask Felix before that. Live viewers have
  no idle stop: a project's viewer runs until `--stop-live` or logout, and one of a removed worktree until another
  project takes a port.
