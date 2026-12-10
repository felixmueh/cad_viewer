# 07: Retire cadview

**What to build:** with ocpview covering meshes, the Blender-based cadview goes: its scripts and every skill line
that points to it are removed, and the home wiki page "CAD workflow for agents" gets a dated entry marking cadview
superseded (old entries stay, as history). The Blender flatpak stays installed.

**Blocked by:** 06

**Status:** resolved

- [x] No reference to cadview remains in skills, scripts or AGENTS files; the wiki keeps it only as history.
- [x] `~/.cache/cad-view/` is removed.

## Comments

2026-12-10 (home repo 0200012):

- Deleted `.agentic/skills/cad/scripts/cadview.py` and `cadview_blender.py` (the real files; `.claude/skills/cad` and
  `.agents/skills/cad` are symlinks to `.agentic/skills/cad`) and the `cad` skill's cadview line. The skill now says
  Draco-compressed GLBs fail. `~/.cache/cad-view/` (one `probe.py`) removed; the Blender flatpak stays.
- Wiki "CAD workflow for agents": new dated entry marking cadview retired, with the Draco gap; the older cadview
  entries stay, the first marked superseded. The index summary was still right.
- Checked before deleting: no project used cadview. `bed` renders with its own Blender scripts (`scripts/*.py`,
  flatpak) and loads its Draco BlenderKit GLBs in Blender, never through cadview, so the Draco gap blocks nothing.
- Evidence: `rg -i 'cadview|cad-view([^e]|$)'` over `_Projects` (without `.worktrees`, venvs, `node_modules`, mesh
  files) finds only the wiki history, this tracker, and three-cad-viewer's unrelated `cadView` DOM element in the
  forks; nothing in `~/.claude/skills`, `~/agentic` or `~/.local/bin`.
