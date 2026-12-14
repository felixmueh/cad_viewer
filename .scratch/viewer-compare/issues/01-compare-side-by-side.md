# 01: Compare state, toolbar and pins, with side by side

**What to build:** the comparison itself, end to end, with its first mode. Felix presses `O` (or the toolbar's side
by side button) and sees the tab on screen (A) and its baseline next to it in one view, each labelled; shift-click
on tabs pins more versions into the row (B, C, ...), from any project. The server owns the comparison (pins, mode,
the composed scene) and tells every page about it in the `tabs` message; the page draws the toolbar from it.

**Blocked by:** none (tab versions are `ocp_viewer@a2ee92d`, rearranging `@8db8b2c`)

**Status:** resolved

Spec: `../spec.md` (What is compared, Modes, Protocol).

- [ ] Without a pin, B is the version before the one on screen; a tab with one version, or a file tab, has none and
      the toolbar says so.
- [ ] Shift-click toggles a tab's pin at its version on screen; tabs and projects show the letters; pins survive a
      project switch; the cap never drops a pinned version; a pin on the newest version follows plain shows;
      closing the tab drops its pin.
- [ ] Side by side: A where it is, the others in a row along +X spaced by bounding box, labels over each; entering
      fits the view to the row, leaving restores the camera from before.
- [ ] The comparison follows a tab switch, a version step and a show into A's or B's tab.
- [ ] Toolbar along the bottom: what is compared and the mode buttons (only side by side in this ticket; each later
      ticket adds its own), tooltips with keys; folds to one "compare" button when off. `O` turns compare on in
      side by side, `O` again turns it off.
- [ ] Every open page and a reload show the same comparison.

## Comments

2026-12-14: side by side goes first because it needs nothing from the renderer: the server can compose the row as
one model from the versions' model messages and label it with the fork's `labels=` annotations.

2026-12-14: resolved on integration branch `compare`, ocp_viewer `bae136e` (three-cad-viewer unchanged). Protocol
refinements: one pin per tab (shift-click a pinned tab unpins it); a pin on A's own version is left out of the sides;
`compare.a` and `compare.sides[]` carry a server-written `label`; a project's `pin` is its tabs' letters (`"BC"`);
`modes` holds a reason string (`"no baseline: shift-click a tab"`, `"nothing on screen"`); group names in the
composed model use `∕` (the tree reads `/` as a path). Extension points for 02–04: `server/compare.py` (`MODES`,
`Comparison.why_not`, `_compose`, `describe`, `key`), `server/sockets.py` (`_compare`, `_follow_compare`, `_tab`),
`static/js/compare-bar.js` (`MODES` table).
