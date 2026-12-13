# 05: Rearrange tabs

**What to build:** drag a tab in the tab row to move it within its project, and drag a project in the project row to
move it. The server keeps the order (it sends tabs in order already), so every open page and a reload show the new
order; file tabs keep their order across a viewer restart. A tab a `show()` creates still goes to the end.

**Blocked by:** 06 (both change `server/tabs.py` and `static/js/tab-strip.js`; one after the other avoids conflicts)

**Status:** open

- [ ] Dragging a tab moves it within its project's row.
- [ ] Dragging a project moves it in the project row; "other" stays last.
- [ ] The order survives a reload; file tabs keep it across a restart.

## Comments

2026-12-13, Felix asked for it while comparing prototype tabs: a tab closed by accident and shown again landed at
the end, away from its partner.
