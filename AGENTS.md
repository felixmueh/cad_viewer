# Agent Instructions

Felix's engineering preferences live in the home repo, `../AGENTS.md`. Instructions in this file override them when they conflict.

## Layout

Native SpaceMouse support for the OCP CAD Viewer's standalone browser viewer. The forks are nested repositories, each its own Git repo with `origin` on GitHub upstream (never push there) and `fork` on Felix's public GitHub forks (`felixmueh/three-cad-viewer`, `felixmueh/ocp_viewer`, default branch `combined`). This repository is public as `felixmueh/ocp_viewer_spacemouse`: keep private details out of it.

- `three-cad-viewer/`: the renderer (bernhard-42/three-cad-viewer). The navlib client is `src/camera/spacemouse.ts`, hooked up by `Viewer.setSpaceMouse`.
- `ocp_viewer/`: the standalone viewer page and server (bernhard-42/ocp_viewer). `server/templates/viewer.html` turns the SpaceMouse on.

The driver is `../spacenav-ws` (a systemd user service); its `docs/` specify what the page must answer.

## Branches

Each nested fork has one branch per feature, all from the upstream release (three-cad-viewer 5.2.2, ocp_viewer 1.4.0):
`feature/spacemouse`, `section-planes` (Mayo-style cutting planes, three-cad-viewer only), `annotations` (`show(dims=,
labels=, highlight=, caption=, scale_bar=)`) and `tab-title` (`python -m ocp_viewer --title NAME` names the browser tab,
ocp_viewer only). **`combined`** merges them and is what the shared CAD venv runs.
Change a feature on its branch, then merge it into `combined` again.

## Build and install

`.venv` here is the shared CAD venv: the patched viewer plus unpinned build123d, for every build123d project.
`./install-cad-venv` creates or updates it after a commit on `combined` in either fork. It builds the committed
`combined` branches, not the working trees, in `~/.cache/ocp_viewer_spacemouse/`, outside Syncthing. A patched
install shows as `ocp-viewer 1.4.0+felix.1` in `uv pip list --python .venv`; plain `1.4.0` is PyPI's, without the
patches.

## Agent skills

- Issue tracker: local Markdown under `.scratch/`; see `docs/agents/issue-tracker.md`.
- Triage labels: the default five status strings; see `docs/agents/triage-labels.md`.
- Domain docs: single context; see `docs/agents/domain.md`.
