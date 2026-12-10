# 01: Shared CAD venv and install script

**What to build:** one command in this project builds the patched `combined` viewer and installs it, together with
unpinned build123d, into this project's `.venv`, the shared CAD venv every build123d project will use. The wheel
carries the local version label `1.4.0+felix.1`, so a patched install is visible in `pip list` and a reinstall from
PyPI is noticeable. The build runs outside synced folders (setuptools writes `*.egg-info` into the source tree).
Rerunning the command after a change on `combined` updates the venv.

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

- [ ] One documented command (re)creates or updates the shared venv from the current `combined` branches of both forks.
- [ ] `pip list` in the shared venv shows `ocp_viewer 1.4.0+felix.1`; build123d is installed unpinned.
- [ ] `python -m ocp_viewer` from the shared venv serves the patched page (SpaceMouse, section planes, annotations)
      on a free test port; Felix's viewer on 3940 is left alone.
- [ ] No generated directory inside a synced folder uses a name `.stignore` does not exclude.
- [ ] This project's AGENTS.md "Build and install" section describes the command instead of the manual steps.
