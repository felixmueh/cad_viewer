# 03: Tab links and /go

**What to build:** a link that names a tab gets Felix to it, open or closed, without collecting viewer pages.

**Blocked by:** 02 (shares reopening)

**Status:** resolved

Spec: `../spec.md` (Tab links). Server routes: ocp_viewer `server/pages.py` (`respond`).

- [ ] `/go?project=…&tab=…` puts an open tab on screen, reopens a closed one; `/go?file=PATH` does the same for a
      file tab and opens the file if it is neither.
- [ ] With a page connected, every page shows the tab and `/go` answers with a page that closes itself, or says
      "shown in your viewer; you can close this tab" if the browser refuses (check in Firefox, not only Chromium).
- [ ] With no page connected, `/go` redirects to `/viewer`, which shows the tab.
- [ ] A tab that is gone: `/go` says so, names it, and changes nothing on screen.
- [ ] `/viewer?project=…&tab=…` and `/viewer?file=…` show the tab when the page opens.

## Comments

2026-12-17: resolved on integration branch `tab-links`, ocp_viewer `0417497`. Link: `http://127.0.0.1:<port>/go?project=<project>&tab=<scene name>` (no `project` for the project None), `…/go?file=<absolute path>`, values URL-encoded (`urllib.parse.urlencode`); `tab` is the name the show gave. Not met: with two viewer pages open only the last registered one switches (the server keeps one browser socket, as for shows; in SESSION.md). Checked in Playwright Firefox 162 and Chromium, not yet in Felix's Firefox from a Herdr link.

2026-12-17: Felix confirmed a /go link from Herdr works in his Firefox.
