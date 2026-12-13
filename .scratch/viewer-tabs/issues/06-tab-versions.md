# 06: Versions in a tab, kept on request

**What to build:** a tab can hold several versions of its model, and Felix clicks through them. A version is kept
only when the agent asks for it: `show(..., new_version=True)` keeps what the tab showed so far as an earlier
version and puts the new model on top; a string names the new version (`new_version="thicker wall"`). A plain
`show()` replaces the version on screen, as today, so an agent re-showing while it works does not pile up versions.
ocpview passes it through: `ocpview.py ... --live --new-version ["NAME"]`.

**Blocked by:** none, but build on the two-row strip (2026-12-13, uncommitted in the working tree at the time of
writing): commit that first so the two changes are reviewed apart.

**Status:** open

Decided (Felix, 2026-12-13):

- Explicit, by the agent; no automatic version per `show()`, none on a file tab's reload.
- Versions live in the viewer's memory only: a restart loses them, as it loses shown tabs.

Defaults to use unless they prove wrong:

- A tab holds a list of versions (scene, backend message, time, optional name) and the index on screen;
  `Tab.scene`/`Tab.backend` become the version on screen (`server/tabs.py`).
- At most 10 versions per tab; the oldest goes first.
- Stepping between versions keeps the camera (it is a blink), like switching tabs within a project.
- A `show()` while Felix looks at an older version of that tab: the new model goes on top, Felix stays where he is
  and the tab is marked changed (the rule for shows into another project). `new_version=False` replaces the newest
  version, not the one on screen.
- Page: a stepper on the active tab, `main ‹ 3/7 ›`, only when the tab has more than one version; `[` and `]` step
  (free in the viewer's keymap); the tooltip and the page title name the version (its name, else its time).
- The `tabs` message carries each tab's versions (`{index, name, time}`) and the index on screen; the page asks for
  a version with `{"action": "version", "id", "index"}`.

- [ ] `show(new_version=True)` keeps the previous version; a plain `show()` replaces the newest.
- [ ] The stepper and `[`/`]` step through versions, camera kept; the strip and title name the version.
- [ ] A show into a tab while an older version is on screen marks the tab, does not move Felix.
- [ ] At most 10 versions per tab.
- [ ] ocpview `--new-version [NAME]`; the cad skill's SKILL.md tells agents when to use it (a new iteration Felix
      may want to compare, not every re-show).
- [ ] The tabs spec (`../spec.md`) describes versions and the protocol additions.

## Comments

2026-12-13: Felix wants to click through iterations of a model and compare against an earlier one without opening
it as a tab of its own. Versions are also what the compare feature (`../../viewer-compare/spec.md`) will use as its
default baseline: B = the tab's previous version.
