# 03: File tabs

**What to build:** the server opens STEP, STL, GLB and 3MF files as tabs, tessellated the way `show()` does it, and
reloads a tab when its file changes. Recent files and the open file tabs are kept in
`$XDG_STATE_HOME/ocp_viewer/tabs.json` and restored on start. `ocp_viewer.open_file(path)` and
`python -m ocp_viewer --open PATH` open a file in a running viewer.

**Blocked by:** 01

**Status:** resolved

- [x] Opening a STEP shows its parts with names and colours; the title is its path.
- [x] Writing the file again reloads the tab without switching to it.
- [x] After a restart the file tabs and the recent list are back.
- [x] A file that cannot be read says why in the page and in the server's output, and opens no tab.

## Comments

2026-12-12, ocp_viewer b0d2bc7. The readers moved from ocpview into `ocp_viewer/files.py`; the server shows a file through `show()` sent to itself. `create_server` now records the bound port (port 0 in tests). Checked in headless Chrome: open by path, reload on rewrite (camera kept), notice for a bad path, recent list.
