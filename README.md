# ocp_viewer_spacemouse

A patched [OCP CAD Viewer](https://github.com/bernhard-42/ocp_viewer) for
[build123d](https://github.com/gumyr/build123d) work, and the script that builds it
into one Python venv shared by every CAD project.

The patches live in two forks, each with one branch per feature and a `combined`
branch that merges them (the default branch on GitHub):

| Fork | Branches |
| --- | --- |
| [felixmueh/three-cad-viewer](https://github.com/felixmueh/three-cad-viewer) (the renderer, from 5.2.2) | `feature/spacemouse`, `section-planes`, `annotations` |
| [felixmueh/ocp_viewer](https://github.com/felixmueh/ocp_viewer) (the standalone viewer page and server, from 1.4.0) | `feature/spacemouse`, `annotations`, `tab-title` |

- **spacemouse**: 3Dconnexion SpaceMouse navigation in the browser viewer, through
  the [spacenav-ws](https://github.com/RmStorm/spacenav-ws) driver on Linux.
  Without a SpaceMouse the viewer works as before.
- **section-planes**: Mayo-style cutting planes, placed on a face, with hatched caps.
- **annotations**: `show(..., dims=, labels=, highlight=, caption=, scale_bar=)`:
  dimension arrows, notes, highlighted edges and faces.
- **tab-title**: `python -m ocp_viewer --title NAME` names the browser tab, so
  several viewers (one per project) can be told apart.

## Install

Linux (or WSL2 on Windows), with `git`, [uv](https://docs.astral.sh/uv/), Node.js,
`yarn` and `make`:

```sh
git clone https://github.com/felixmueh/ocp_viewer_spacemouse.git
cd ocp_viewer_spacemouse
./install-cad-venv
```

It builds the `combined` branches in `~/.cache/ocp_viewer_spacemouse/` and installs
the viewer plus build123d into `.venv` here. A patched install shows as
`ocp-viewer 1.4.0+felix.1` in `uv pip list --python .venv`. Rerun it to update.

Without Node.js: install a prebuilt wheel instead,
`uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python ocp_viewer-1.4.0+felix.1-py3-none-any.whl build123d`.

Each CAD project's `.venv` is a symlink to this one, e.g.
`ln -s ../ocp_viewer_spacemouse/.venv .venv` in a project beside it.

## Use

```sh
.venv/bin/python -m ocp_viewer --port 3939 --title my_project   # then open http://127.0.0.1:3939/viewer
```

and `from ocp_viewer import show` in a build123d script. The agent tooling that
takes screenshots through this viewer (`ocpview.py`) is part of a separate set of
Claude Code skills, not this repository.
