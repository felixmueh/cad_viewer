# 04: ocpview shows into tabs of one live viewer

**What to build:** in the home repo's `ocpview.py`, `--live` shows into one live viewer, in a tab named after the
project (and worktree), instead of a viewer per project. The cad skill says so in a line.

**Blocked by:** 01, 02

**Status:** resolved

## Comments

2026-12-12, home repo b7892d5: `--live` shows into the tab named after the project (worktree "main:worktree",
outside Git the folder name) of the one viewer on 3940, titled "CAD"; `--tab NAME` makes the tab "project: NAME",
so an agent can show two things side by side (Felix asked for that); `--open FILE` opens file tabs. The per-project
port registry is gone. The headless screenshot page loads with `?tabs=0` (ocp_viewer 19e386e), so pictures keep
their size (1580 x 853). Live viewer restarted with Felix's OK.
