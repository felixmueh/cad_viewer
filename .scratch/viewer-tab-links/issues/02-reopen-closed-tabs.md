# 02: Reopen closed tabs

**What to build:** `u` and the `+` menu's "Recently closed" section bring a closed tab back where it was.

**Blocked by:** 01 (closed tabs live on disk)

**Status:** resolved

Spec: `../spec.md` (Reopening closed tabs). Page: ocp_viewer `static/js/tab-strip.js` (the `+` menu already lists
recent files).

- [ ] "Recently closed" lists the last 10 closed tabs, most recent first; choosing one reopens it.
- [ ] `u` reopens the most recently closed tab (not while typing in a field, and also after a toolbar click left the
      focus on a button).
- [ ] The tab comes back in its project's row at its old place (or the end), with all its versions and the version
      that was on screen, on screen, unpinned.
- [ ] A show into a closed tab's name makes a fresh tab and drops the closed one.

## Comments

2026-12-17: resolved on integration branch `tab-links`, ocp_viewer `d3874f2`. Page asks `{"action": "reopen", "id"}` (no id: the most recent); `tabs` carries `closed`. For 03: `sockets.reopen(viewer, name=None) -> bool` (takes the scene lock; False if open, never closed, expired or unreadable); a file tab neither open nor closed needs `viewer.files.open(path, by=BY_PAGE)`. Also fixed: `[`/`]` no longer blocked by focus on a toolbar button.
