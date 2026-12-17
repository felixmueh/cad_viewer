# Tab links and persistent tabs

Agents tell Felix what they showed in the live viewer, but their link (`http://127.0.0.1:3940/viewer`) only opens the
viewer: he has to find the tab, and a tab he closed, or that a viewer restart dropped, is gone. Decided with Felix on
2026-12-16 and 2026-12-17: a link names its tab and always gets him there, open or closed, and the viewer keeps its
tabs on disk. This revises the tabs spec (`../viewer-tabs/spec.md`): shown tabs were "a snapshot, not kept across a
viewer restart"; now they are kept. Tickets in `issues/`.

## Persistent tabs

- **Every tab is kept on disk**, open and closed, per port under `$XDG_STATE_HOME/ocp_viewer/tabs-<port>/` (outside
  Syncthing), and a viewer that starts comes back with its tabs: the projects and their order, each tab's versions
  (all of them, with their names and times), the version and the tab on screen, each project's remembered tab and
  camera. The current `tabs-<port>.json` (open file tabs, recent files) moves in there.
- It is plain data: each version is the model message and the backend message as Python sent them (JSON strings),
  plus the scene's `ui` configs and animation, a time and a name; the rest is names, order and indices. Write each
  message once, to a file of its own, in the background (a show is often a few MB, sometimes tens), and a small index
  atomically (write and rename).
- **A closed tab lives only on disk**, so closing frees its memory. It is dropped from disk 14 days after it closed.
- Not kept: pins and the comparison (in memory, as the compare spec says), the diff cache (computed again).
- **Format guard:** the index records a format version; a stored tab whose format does not match is dropped, not
  shown broken.
- A file tab keeps reading its file as today: restored, it reloads if the file changed meanwhile.

## Reopening closed tabs

- The page's `+` menu gets a "Recently closed" section (most recent first, the last 10), and `u` reopens the most
  recently closed tab (free in three-cad-viewer's keymap and the compare keys).
- A reopened tab comes back in its project's row where it was (or at the end if that place is gone), with all its
  versions and the version that was on screen, and goes on screen. It comes back unpinned (closing drops a pin, as
  the compare spec says).
- A show into a closed tab's name makes a fresh tab and drops the closed one, so the two never meet.

## Tab links

- **Link:** `http://127.0.0.1:<port>/go?project=<project>&tab=<name>` for a shown tab (`project` left out for the
  project None), `…/go?file=<absolute path>` for a file tab; query values URL-encoded.
- **`/go`:** if the tab is open, the server puts it on screen; if it is closed, it reopens it first; a file tab that is
  neither is opened from its path. Then:
  - with a viewer page connected, every page shows the tab, and `/go` answers with a small page that closes itself
    (`window.close()`; Firefox allows it for a tab opened from a link with one history entry); if the browser refuses,
    the page says "shown in your viewer; you can close this tab".
  - with no page connected, `/go` redirects to `/viewer`, which shows the tab.
- **A tab that is gone** (dropped after 14 days, or never existed): `/go` says so in its page, names the tab, and does
  not change what is on screen.
- `/viewer?project=…&tab=…` (and `?file=`) does the same for a page opened directly, minus the closing.
- No browser lets a page bring another tab to the front: if the viewer page is behind others, Felix switches to it.

## Agents give the link

- `ocpview --live`, `--tab` and `--open` print the tab's link on every call, not only when they start the viewer.
- The `cad` skill (home repo, `.agentic/skills/cad/`) tells agents to give Felix that link whenever they tell him
  what they showed.

## Later

- A link to a version (`&version=<name>`).
- Pins and the comparison kept on disk.
