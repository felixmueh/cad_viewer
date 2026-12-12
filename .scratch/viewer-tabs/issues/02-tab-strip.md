# 02: Tab strip in the page

**What to build:** the standalone page draws the `tabs` message as a strip above the viewer: one tab per entry, the
active one marked, `×` to close, `+` with the recent files and a path field to open a file. The page title follows the
active tab, so Copy for agent names it.

**Blocked by:** 01

**Status:** resolved

- [x] Clicking a tab switches; `×` closes; the viewer resizes to the strip.
- [x] The title is the active tab's title.

## Comments

2026-12-12, ocp_viewer c369c32. `static/js/tab-strip.js` and `static/css/tab-strip.css`; the page passes `getSize` to the core so the viewer gets the window less the strip. Checked in headless Chrome: switch, close, `+` menu, title.
