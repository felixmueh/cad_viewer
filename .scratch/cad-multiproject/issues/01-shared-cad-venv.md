# 01: Shared CAD venv and install script

**What to build:** one command in this project builds the patched `combined` viewer and installs it, together with
unpinned build123d, into this project's `.venv`, the shared CAD venv every build123d project will use. The wheel
carries the local version label `1.4.0+felix.1`, so a patched install is visible in `pip list` and a reinstall from
PyPI is noticeable. The build runs outside synced folders (setuptools writes `*.egg-info` into the source tree).
Rerunning the command after a change on `combined` updates the venv.

**Blocked by:** None (can start immediately).

**Status:** resolved

- [x] One documented command (re)creates or updates the shared venv from the current `combined` branches of both forks.
- [x] `pip list` in the shared venv shows `ocp_viewer 1.4.0+felix.1`; build123d is installed unpinned.
- [x] `python -m ocp_viewer` from the shared venv serves the patched page (SpaceMouse, section planes, annotations)
      on a free test port; Felix's viewer on 3940 is left alone.
- [x] No generated directory inside a synced folder uses a name `.stignore` does not exclude.
- [x] This project's AGENTS.md "Build and install" section describes the command instead of the manual steps.

## Comments

- 2026-12-10: the command is `./install-cad-venv`. The label `+felix.1` is applied at build time to the build copy's
  `pyproject.toml` and `_version.py`, so the fork branches keep upstream's version lines and merge upstream releases
  without conflicts; the base version is read from `combined`, so a rebase onto 1.5.0 yields `1.5.0+felix.1`. Every
  run reinstalls the viewer (`--reinstall-package`), so the label need not change per build.
- A full build from empty clones takes about 18 s with warm yarn and uv caches; a rerun about 17 s, most of it
  rollup. three-cad-viewer's `prepare` script rebuilt the renderer on every `yarn install`, doubling that; the script
  installs with `--ignore-scripts` (no dependency of 5.2.2 has an install script).
- The new venv lacks `ocp_vscode`, which caro_tisch's venv has: nothing in caro_tisch or ocpview imports it.
- Checked on port 3960: `/viewer` contains `PageViewer`/`setSpaceMouse`, and the served `three-cad-viewer.esm.js`
  contains `class SpaceMouse`, `class SectionPlanes`, `class Annotations` (npm's 5.2.2 has none of them);
  `ocp_viewer.show` takes `dims, labels, highlight, caption, scale_bar`.
