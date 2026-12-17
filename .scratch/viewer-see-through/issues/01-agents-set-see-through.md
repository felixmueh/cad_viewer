# 01: Agents set parts see-through with the viewer's own switch

**What to build:** an agent can ask for parts to start see-through using the viewer's per-part transparency
(right-click > "Make transparent"), instead of baking an alpha into the part's colour, so Felix can switch it back:
right-click > "Make opaque", "Show all", or the toolbar's transparency button (`t`).

**Blocked by:** none

**Status:** resolved

Why (Felix, 2026-12-17): a mock-up agent built transparency into a carriage's colour, which Felix could not undo.
"They should have the option to set transparency state ... a lot more helpful than custom transparency as I can
easily toggle it."

- [ ] three-cad-viewer: a leaf part in the model data may say it starts transparent; it renders as the context
      menu's "Make transparent" leaves it (faces see-through, edges faded, `GHOST_EDGE_OPACITY`), and the menu offers
      "Make opaque" for it; `t` and "Show all" reset it as they reset ghosting. Studio mode as ghosting handles it.
- [ ] ocp_viewer `show()`: a new keyword (upstream's bool `transparent=`, the toolbar's state, stays as it is)
      naming the parts that start see-through, by name or glob on name/path. Kept in the tab's versions and across a
      viewer restart, like any part data. Also works for a file tab? Not needed.
- [ ] ocpview (home repo `.agentic/skills/cad/scripts/ocpview.py`): `--transparent [PAT]` (bare: the toolbar's
      transparency on, i.e. `transparent=True`; with PAT: those parts see-through) and `shot(transparent=...)`
      (True, a glob string, or a list). Docs in the module docstring and `shot()`'s docstring.
- [ ] cad `SKILL.md`: for see-through parts, use this, not an alpha in the colour, so Felix can switch it back.

## Comments

- 2026-12-17 (agent, branches `see-through` in three-cad-viewer, ocp_viewer and the home repo; not merged):
  - Leaf field: `see_through: true` (three-cad-viewer `Shapes.see_through`, `ObjectGroup.startsSeeThrough`,
    applied by `Viewer._ghostSeeThrough` after the toolbar's transparency at render, and in `addPart`).
  - show keyword: `see_through=` (a name or list of globs on a part's name or tree path, or the path's end,
    `"axis/rail"`; a group's name takes its subtree; a pattern naming nothing warns). Upstream's bool
    `transparent=` is untouched. Persists across versions and restarts as part of the model (checked by hand: a
    restarted viewer showed the carriage see-through again).
  - ocpview: `--transparent` bare = `transparent=True`; `--transparent=PAT` (globs, comma-separated, matched on
    labels as `--only/--hide`; PAT only with `=`, as `--new-version`) -> `show(see_through=[matched labels])`;
    `shot(transparent=True | glob | list)`. An unmatched PAT is an error, as `--focus`.
  - Needs `./install-cad-venv` after the fork branches land on `felix`; until then ocpview's `--transparent=PAT`
    fails with `TypeError: unexpected keyword argument 'see_through'`.
  - Studio mode: not handled specially; a see-through part is as a ghosted one there.

2026-12-17: landed: three-cad-viewer `felix` `c320e75`, ocp_viewer `felix` `8a2e4f2`, home `main` `5042aa2`; CAD venv installed.
