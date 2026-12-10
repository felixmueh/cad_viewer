# Agent Instructions

Felix's engineering preferences live in the home repo, `../AGENTS.md`. Instructions in this file override them when they conflict.

## Layout

Native SpaceMouse support for the OCP CAD Viewer's standalone browser viewer. The forks are nested repositories, each its own Git repo with `origin` on GitHub upstream (never push there):

- `three-cad-viewer/`: the renderer (bernhard-42/three-cad-viewer). The navlib client is `src/camera/spacemouse.ts`, hooked up by `Viewer.setSpaceMouse`.
- `ocp_viewer/`: the standalone viewer page and server (bernhard-42/ocp_viewer). `server/templates/viewer.html` turns the SpaceMouse on.

The driver is `../spacenav-ws` (a systemd user service); its `docs/` specify what the page must answer.

## Branches

Each nested fork has one branch per feature, all from the upstream release (three-cad-viewer 5.2.2, ocp_viewer 1.4.0):
`feature/spacemouse`, `section-planes` (Mayo-style cutting planes, three-cad-viewer only) and `annotations` (`show(dims=,
labels=, highlight=, caption=, scale_bar=)`). **`combined`** merges them and is what is installed in
`../caro_tisch/b3d/.venv`. Change a feature on its branch, then merge it into `combined` again.

## Build and install

The page's JavaScript is copied into `ocp_viewer/ocp_viewer/server/static/` and is not in Git:

1. `yarn build` in `three-cad-viewer/` writes `dist/`.
2. `make assets` in `ocp_viewer/`, then copy `three-cad-viewer/dist/three-cad-viewer.{esm.js,css}` over the copies in `static/`.
3. Build the wheel from a copy of `ocp_viewer/` outside this folder: setuptools writes `*.egg-info` into the source tree, a name Syncthing does not ignore.

## Agent skills

- Issue tracker: local Markdown under `.scratch/`; see `docs/agents/issue-tracker.md`.
- Triage labels: the default five status strings; see `docs/agents/triage-labels.md`.
- Domain docs: single context; see `docs/agents/domain.md`.
