# 02: Projects use the shared venv; switching projects no longer restarts ocpview

**What to build:** caro_tisch's CAD folder and tablet_bracket get `.venv` symlinks to the shared CAD venv and drop
their build123d pins. ocpview compares resolved venv paths, so switching between projects that share the venv keeps
its service and cached parts; when it finds no `.venv` walking up (a worktree, a loose file), it uses the shared venv.
Felix's live viewer on 3940 runs from the old caro_tisch venv and must be restarted from the shared one: ask Felix
right before stopping it; he reloads his tab afterwards.

**Blocked by:** 01

**Status:** ready-for-agent

- [ ] A shot in caro_tisch, then one in tablet_bracket, then one from a caro_tisch worktree without its own `.venv`:
      the service log shows a single service start.
- [ ] Both projects' models still build in the shared venv (unpinned build123d) and render correctly.
- [ ] The live viewer on 3940 runs from the shared venv, started only after Felix agreed.
- [ ] The cad skill states the convention: a build123d project's `.venv` is a symlink to the shared CAD venv.
