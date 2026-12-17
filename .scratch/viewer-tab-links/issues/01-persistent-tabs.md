# 01: Tabs kept on disk, open and closed

**What to build:** the viewer keeps every tab on disk and comes back with them after a restart; a closed tab lives
only on disk, so closing frees its memory.

**Blocked by:** none

**Status:** resolved

Spec: `../spec.md` (Persistent tabs). Code: ocp_viewer `server/tabs.py` (`Tabs`, `Tab`, `Version`), `server/scene.py`
(`Scene`), `server/file_tabs.py` (today's `tabs-<port>.json`, which moves into the new folder).

- [ ] A restarted viewer shows the same projects in the same order, each tab with all its versions (names, times),
      the version on screen, the tab on screen, each project's remembered tab and camera; measuring works (backend
      messages restored).
- [ ] Messages are written once each, off the request thread; the index is written atomically; a show's latency does
      not grow noticeably.
- [ ] Closing a tab drops it from memory and keeps it on disk; closed tabs older than 14 days are deleted.
- [ ] A stored tab with another format version is dropped, not shown broken.
- [ ] File tabs and recent files restore as before, from the new folder; an old `tabs-<port>.json` is taken over once.
- [ ] Tests redirect the state folder (none writes under the real `~/.local/state`).

## Comments

2026-12-17: resolved on integration branch `tab-links`, ocp_viewer `d315688`. Store: `server/tab_store.py` (`viewer.store`): `save()`, `flush()`, `closed(tab, row)`, `closed_tabs()`, `take_closed(name)` -> (Tab, row), call under the scene lock and put the Tab back before releasing it. Layout: `tabs-<port>/messages/<hash>.json` (write once) and `index.json` (atomic). Left for 02: `Tabs.insert(tab, row)`; a show into a closed tab's name does not yet drop the closed record.
