# 02: Projects use the shared venv; switching projects no longer restarts ocpview

**What to build:** caro_tisch's CAD folder and tablet_bracket get `.venv` symlinks to the shared CAD venv and drop
their build123d pins. ocpview compares resolved venv paths, so switching between projects that share the venv keeps
its service and cached parts; when it finds no `.venv` walking up (a worktree, a loose file), it uses the shared venv.
Felix's live viewer on 3940 runs from the old caro_tisch venv and must be restarted from the shared one: ask Felix
right before stopping it; he reloads his tab afterwards.

**Blocked by:** 01

**Status:** resolved

- [x] A shot in caro_tisch, then one in tablet_bracket, then one from a caro_tisch worktree without its own `.venv`:
      the service log shows a single service start.
- [x] Both projects' models still build in the shared venv (unpinned build123d) and render correctly.
- [x] The live viewer on 3940 runs from the shared venv, started only after Felix agreed.
- [x] The cad skill states the convention: a build123d project's `.venv` is a symlink to the shared CAD venv.

## Comments

2026-12-10, everything but caro_tisch's switch (home repo 45987dc, 3d_print a7b9150):

- ocpview compares venvs as `realpath(dirname(dirname(python)))` against the service's `realpath(sys.prefix)`, so a
  `.venv` symlink to the shared venv is the shared venv, while two real venvs differ (their `bin/python` links all
  resolve to the same uv base interpreter, so comparing resolved interpreters would not do). Without a `.venv` up the
  tree it uses `ocp_viewer_spacemouse/.venv`, found relative to the script (`parents[4]` of ocpview.py).
- tablet_bracket's `.venv` is tracked in 3d_print (`.venv/` in .gitignore matches directories only, not a symlink);
  it is now relative, `../../../ocp_viewer_spacemouse/.venv`, and requirements.txt says `build123d`. A relative link
  dangles inside a worktree (deeper folder), so a worktree has no `.venv` and ocpview falls back; the cad skill says to
  run the shared python there.
- Checked: one service start for a shot in caro_tisch/b3d (lamp_vertical, with `OCPVIEW_PYTHON` set to the shared
  python, standing in for the link), then tablet_bracket (through its link), then a scratch folder with a STEP; the
  same for tablet_bracket, a 3d_print worktree and a scratch folder. `OCPVIEW_PYTHON` set to caro_tisch's old venv
  did restart the service, as it should. tablet_bracket.py and caro_tisch's lamp_assembly.py (copies in a scratch
  folder) build in the shared venv (build123d 0.14.0, OCP 8.0.1.1.0, as in caro_tisch's venv): assertions pass,
  interference none, same fillet warnings as before. Nothing in caro_tisch or tablet_bracket imports `ocp_vscode`.

Left for the switch (ask Felix first; his viewer on 3940 is pid 753580, `.venv/bin/python -m ocp_viewer --host
127.0.0.1 --port 3940`, cwd caro_tisch/b3d, started from an agent shell with its log in that agent's scratchpad):

1. caro_tisch/b3d: replace the real venv with the link: `mv .venv <scratchpad>/b3d-venv-old` (keep it until the
   switch has proven itself), `ln -s ../../ocp_viewer_spacemouse/.venv .venv`; `requirements.txt`: `build123d`.
   caro_tisch ignores `/b3d/.venv/`, which matches only a directory, so the link shows up untracked: commit it, as
   3d_print does, together with requirements.txt and nothing else (other sessions have uncommitted files there). Moving the old venv away does not disturb the running viewer: its
   files stay open, but stop it promptly.
2. Restart the viewer from the link, detached from any agent session (a transient systemd user unit, clean
   environment, same command line, log in the journal):
   `kill 753580` (wait until port 3940 is free), then
   `cd ~/_Projects/caro_tisch/b3d && systemd-run --user --unit=ocp-viewer-3940 --collect --same-dir sh -c 'exec .venv/bin/python -m ocp_viewer --host 127.0.0.1 --port 3940'`.
   Check `ps -o args= -p $(systemctl --user show -p MainPID --value ocp-viewer-3940)` and
   `journalctl --user -u ocp-viewer-3940`; later stops: `systemctl --user stop ocp-viewer-3940`. Felix reloads his tab.
3. Criterion 1 with the real link: `ocpview.py --stop`, then shots in caro_tisch/b3d, tablet_bracket and a caro_tisch
   worktree; `~/.cache/ocpview/service.log` shows one start. Then delete the old venv.

2026-12-10, the switch (caro_tisch 446e785), after Felix agreed in the session:

- caro_tisch/b3d/.venv is now the relative link `../../ocp_viewer_spacemouse/.venv` (committed with requirements.txt
  `build123d`); the old venv was deleted after the checks below.
- The viewer on 3940 runs as the transient systemd user unit `ocp-viewer-3940` (cwd caro_tisch/b3d, same command line
  `.venv/bin/python -m ocp_viewer --host 127.0.0.1 --port 3940`, no `--title`), loading the shared venv's
  site-packages; `/viewer` answers 200 and its three-cad-viewer.esm.js has `class SpaceMouse`. Stop it with
  `systemctl --user stop ocp-viewer-3940`; `--collect` removes the unit once it stops, so starting it again means
  the same `systemd-run` line. Its output is in `journalctl --user -u ocp-viewer-3940`. Felix reloads his tab.
- Criterion 1: after `ocpview.py --stop`, shots of lamp_vertical in caro_tisch/b3d, `tablet_bracket:bracket_stop`
  in tablet_bracket (its `build()` writes the print files, so not that) and lamp_vertical from a caro_tisch worktree
  without `.venv` (removed afterwards): service.log shows one `service ready` line; all three pictures are right.
