# 03: Project name in the viewer's tab title

**What to build:** the standalone viewer server takes an option that sets the page title, so Felix can tell two
project viewers apart by their browser tabs. A small fork patch on its own feature branch in the fork that owns the
page template, merged into `combined` and installed into the shared venv with ticket 01's command.

**Blocked by:** 01

**Status:** resolved

- [x] A viewer started with a name shows that name in its tab title; without the option the title is unchanged.
- [x] The change lives on its own branch and is merged into `combined`; the branch list in AGENTS.md names it.
- [x] The shared venv has the rebuilt viewer.

## Comments

Done on 2026-12-10. `python -m ocp_viewer --title caro_tisch` serves `<title>caro_tisch</title>`; without it the
title stays `OCP Viewer`. The title is HTML-escaped and, like `--port`, a server parameter without a config file entry
(that file is shared by every viewer). ocp_viewer `tab-title` 8306a2b (from v1.4.0), merged into `combined` 6f3b4f0;
fork tests 104 passed. Verified after `./install-cad-venv` (`1.4.0+felix.1`) with viewers on 3961 (`--title
caro_tisch`) and 3962 (no option).
