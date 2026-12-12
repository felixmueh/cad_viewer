# 01: Tabs in the server

**What to build:** the server keeps tabs instead of one `Scene`. A model message goes to the tab it names
(`data.shapes.tab`, default `show`), creates it if needed and makes it active; the following backend model goes to
the same tab. The page is sent the active tab's scene on registering, and a `tabs` message on registering and on
every change. A `U` message with `command: "tab"` selects or closes a tab. `show(..., tab=)` in the client.

**Status:** resolved

- [x] Two shows into two tabs; selecting the first sends its model again, with the camera kept.
- [x] The backend measures on the active tab's model after a switch.
- [x] Closing the active tab activates a neighbour; closing the last one shows the logo.
- [x] A page that registers gets the tabs message and the active tab's scene.
- [x] Plain `show()` without `tab=` behaves as before (tests unchanged).

## Comments

2026-12-12, ocp_viewer 83276cd. `show(scene=)` (not `tab=`, taken by the side panel's tab); the test page connection in conftest.py sets the `tabs` messages aside, so the old tests are unchanged apart from test_relay reading the strip first.
