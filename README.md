# cad_viewer

A patched [OCP CAD Viewer](https://github.com/bernhard-42/ocp_viewer) for
[build123d](https://github.com/gumyr/build123d) work, and the script that builds it
into one Python venv shared by every CAD project.

The patches live in two forks, each with one branch, `felix` (the default branch on
GitHub), on top of the upstream release:

| Fork | From |
| --- | --- |
| [felixmueh/three-cad-viewer](https://github.com/felixmueh/three-cad-viewer), the renderer | 5.2.2 |
| [felixmueh/ocp_viewer](https://github.com/felixmueh/ocp_viewer), the standalone viewer page and server | 1.4.0 |

- **SpaceMouse**: 3Dconnexion SpaceMouse navigation in the browser viewer, through
  the [spacenav-ws](https://github.com/RmStorm/spacenav-ws) driver on Linux.
  Without a SpaceMouse the viewer works as before.
- **Section planes**: Mayo-style cutting planes, placed on a face, with hatched caps.
- **Annotations**: `show(..., dims=, labels=, highlight=, caption=, scale_bar=)`:
  dimension arrows, notes, highlighted edges and faces.
- **Context menu**: right-click on a part or tree node to hide, isolate or ghost it,
  or copy a reference to it for an agent.
- **View cube**: a view cube in the corner of the view replaces the toolbar's preset
  view buttons; its faces, edges and corners turn the camera to look from there.
- **Idle tools**: with a measure or select tool on, the viewer renders on input
  rather than on every frame.
- **Tab title**: `python -m ocp_viewer --title NAME` names the browser tab, so
  several viewers (one per project) can be told apart.
- **Replay last model**: the server keeps the last scene (model, view, later configs,
  or a clear) and sends it to every page that opens or reloads, so a model shown while
  no page was open is not lost.
- **Tabs**: one viewer holds several scenes, in a tab strip above the view.
  `show(part, scene="option B")` shows into a named tab; switching keeps the camera,
  so two versions can be flipped between. The page title follows the tab.
- **File tabs**: the viewer opens STEP, STL, GLB and 3MF files itself (the strip's
  `+`, `ocp_viewer.open_file(path)` or `python -m ocp_viewer --open PATH`) and reloads
  a tab when its file changes. Open files and recent files survive a restart.

## Install

Linux (or WSL2 on Windows), with `git`, [uv](https://docs.astral.sh/uv/), Node.js,
`yarn` and `make`:

```sh
git clone https://github.com/felixmueh/cad_viewer.git
cd cad_viewer
./install-cad-venv
```

It builds the `felix` branches in `~/.cache/cad_viewer/` and installs
the viewer plus build123d into `.venv` here. A patched install shows as
`ocp-viewer 1.4.0+felix.1` in `uv pip list --python .venv`. Rerun it to update.

Without Node.js: install a prebuilt wheel instead,
`uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python ocp_viewer-1.4.0+felix.1-py3-none-any.whl build123d`.

Each CAD project's `.venv` is a symlink to this one, e.g.
`ln -s ../cad_viewer/.venv .venv` in a project beside it.

## Use

```sh
.venv/bin/python -m ocp_viewer --port 3939 --title my_project   # then open http://127.0.0.1:3939/viewer
```

and `from ocp_viewer import show` in a build123d script. The agent tooling that
takes screenshots through this viewer (`ocpview.py`) is part of a separate set of
Claude Code skills, not this repository.

## Changing the viewer

Clone the forks into this folder, where `install-cad-venv` builds from them instead
of GitHub (they are their own repositories; `.gitignore` leaves them out):

```sh
git clone -b felix https://github.com/felixmueh/three-cad-viewer.git
git clone -b felix https://github.com/felixmueh/ocp_viewer.git
```

Commit the change on `felix` and rerun `./install-cad-venv`: it builds the committed
branches, not the working trees. A viewer that is already running serves the new
page on reload.

A new upstream release: rebase `felix` onto it. The history before 2026-12-11, one
branch per feature merged into `combined`, is the tag `archive/feature-branches`
in each fork.
