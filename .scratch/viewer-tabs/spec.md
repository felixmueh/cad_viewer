# Tabs in the live viewer

Agents show a model or a variant in the live viewer, and the user then wants the current working copy, the whole
assembly, another project, or two versions to flip between. Today a viewer has one scene, so every `show()` replaces
whatever was on screen, and a second picture needs a second viewer. Decided on 2026-12-12:

- **One live viewer with tabs**, in place of one viewer per project. A tab is a scene: the model message, its `ui`
  configs and animation (what `Scene` keeps today), and the measurement backend's model.
- **Two kinds of tab:**
  - a **shown tab** holds what a `show()` sent: a snapshot, not kept across a viewer restart. `show(..., scene="name")`
    puts the model in that tab (created on first use); without `scene=` it goes to the tab `show`, so plain `show()`
    works as before. (`tab=` was taken: it picks the side panel's tab.)
  - a **file tab** holds a 3D file: STEP, STL, GLB or 3MF, read by the server itself. It reloads when the file
    changes. No Python source (`.py`) is opened: a `.py` is shown by running it, which is a shown tab.
- **Recent files:** every opened file goes to a list (most recent first, 20 entries) that the page offers when opening
  a tab. The list and the open file tabs survive a restart (`$XDG_STATE_HOME/ocp_viewer/tabs-<port>.json`, so a second viewer keeps its own).
- **Switching** sends the tab's scene to the page and loads its model into the backend; the camera is the tab's
  own (see Camera in Projects; until 2026-12-19 it was kept, so flipping between two tabs showed the difference). A `show()` makes its tab the active one; a file tab reloading
  does not. (Narrowed to one project on 2026-12-13, see Projects.)
- **The page's title is the active tab's**: a file tab's path (`~` for the home folder), a shown tab's name. Copy for
  agent puts the title in front of its line, so the line says which tab and which file it came from.
- **Page:** a tab strip above the viewer: click switches, `×` closes, `+` opens a file (recent files, or a path typed
  in). Agents open a file with `ocp_viewer.open_file(path)` or `python -m ocp_viewer --open PATH` against a running
  viewer.

## Projects

Agents show into several projects while Felix looks at one, and a strip of every project's tabs mixed both up and
let any agent pull the view away. Decided on 2026-12-13 (design B; rejected: Chrome-style tab groups in one strip, a
herdr-like sidebar, a project dropdown, and a list under the tree view, which would need deep patches to
three-cad-viewer's core):

```
 lamp•   trolley   repair_cafe   other
 ─────────────────────────────────────────
 main  │ option A │ option B │ assembly.step │ +
```

- **Two rows:** the projects that have tabs on top (in the order of their first tab, "other" last), the tabs of the
  project on screen below, with `×` and `+` as before. `?tabs=0` hides both.
- **Rearranging** (ticket `issues/05-reorder-tabs.md`): drag a tab to move it within its project's row, a project to
  move it in the project row; "other" stays last and is not dragged. The server keeps the order, so every page and a
  reload show it, and the state file keeps the open file tabs in it across a restart. A tab a show creates goes to
  the end of its project's row, a new project to the end of the project row, before "other".
- **A tab's project** is explicit, never read from a label. A shown tab's is what the show names:
  `show(..., scene="option A", project="lamp")`. A file tab's is the folder name of the file's Git repository; a file
  in a worktree belongs to the main checkout's project. A plain `show()` (tab `show`), a show without `project=` and a
  file outside Git have none: the page lists them under "other". Tabs are told apart by project and scene name, so
  each project can have a tab "main"; the page title is "project: scene" for a shown tab with a project.
- **ocpview** shows into the project of its working directory (its Git repository, named after the main checkout),
  tab "main", or `--tab NAME`; in a worktree the tab is the worktree's name ("wt", "wt: NAME"), so a worktree is a tab
  of its project and not a project of its own. Outside Git: no project, tab named after the folder.
- **What goes on screen:** a show into the project on screen puts its tab on screen, as before. A show into another
  project does not switch: it marks that tab, and so its project, **changed** (a dot), until Felix views the tab. A
  file tab reloading off screen is marked too. Opening a file from the page's `+` puts it on screen whatever its
  project; `open_file` from Python goes as a show does (on screen only within the project on screen, else marked).
  A file tab restored at start is not marked.
- **Each project remembers** the tab it last had on screen; clicking the project returns to it. A project never on
  screen offers its newest scene.
- **Camera** (per tab since 2026-12-19; Felix: views synced between tabs by default are weird): remembered per tab
  when a switch leaves it (from the page's status reports; a show that puts another tab on screen counts) and
  restored on the way back, across projects or within one; a tab never left gets the view its show asked for (the
  fitted view). A version step keeps the camera. While compare is on, a switch keeps the camera (the comparison's)
  and remembers none. Closing a tab forgets its camera. The strip's `tabs` message carries each tab's remembered
  `camera` (or null), which a **Ctrl+click** on a tab (Cmd+click on macOS) copies onto the tab on screen together
  with its joints pose, without switching: two tabs lined up to flip between (`../viewer-joints/spec.md`). The
  state file keeps the tabs' cameras (`tab_cameras`) across a restart. Until then: kept within a project and
  remembered per project.
- **Closing** the tab on screen puts a neighbour of the same project there; the last tab of a project gives way to
  the neighbouring project's remembered tab.
- **`+`** lists the recent files of the project on screen first, the others below a line.

## Versions

Felix wants to click through iterations of a model and compare with an earlier one without opening it as a tab of
its own. Decided on 2026-12-13 (ticket `issues/06-tab-versions.md`):

- **A tab holds versions** of its model, oldest first, and the index of the one on screen. A version is a scene, its
  backend model, the time its model arrived and an optional name. `Tabs.version(id, index)` addresses one, which the
  compare feature (`../viewer-compare/spec.md`) uses for its default baseline, the tab's previous version. Indexes
  count from the oldest version kept and shift down when the cap drops one, so whoever holds an index across later
  shows (the compare baseline) resolves it again, as "previous = newest − 1".
- **Kept only on request:** `show(..., new_version=True)` keeps what the tab showed so far as an earlier version and
  puts the new model on top; a string names it (`new_version="thicker wall"`). A plain show replaces the newest
  version (and keeps its name), so an agent re-showing while it works does not pile them up. A file tab's reload
  replaces too: file tabs have one version. ocpview: `--live --new-version[="NAME"]`.
- **In memory only:** a restart loses them, as it loses shown tabs. **At most 10** per tab; the oldest goes first,
  but never the version on screen (the one after it goes instead).
- **Stepping** keeps the camera, as switching tabs within a project does: a blink between two versions.
- **A show while Felix looks at an older version** of that tab puts the model on top (or replaces the newest), leaves
  him where he is and marks the tab changed, the rule for shows into another project. The mark goes when he steps to
  the newest. A show into a tab that is not on screen resets it to its newest version.
- **Page:** the tab on screen carries a stepper, `main ‹ 3/7 ›`, only when it has more than one version; `[` and `]`
  step (free in the viewer's keymap). The page title and the tab's tooltip name the version when there are several:
  `lamp: main (3/7 thicker wall)`, an unnamed version by its time (`(2/7 14:03:12)`).

## Protocol

`show()` opens a connection per message, so a tab cannot be a property of the connection; it travels in the model:

- the model message (`D`, type `data`) names its tab at `data.shapes.scene` and its project at
  `data.shapes.project`, next to `annotations`. A message without a scene is for the tab `show`; one without a project
  is in no project ("other"). (`tab` would have clashed with the side panel's tab option.) `data.shapes.new_version`,
  `true` or the version's name, asks the tab to keep its scene so far as an earlier version; without it the model
  replaces the newest version.
- the backend model (`B`) that `show()` sends right after its model message belongs to the tab of that model message,
  and to its newest version.
- `ui` configs (`S`) and commands apply to the active tab, to the version on screen.
- server to page: `{"type": "tabs", "projects": [{"id", "label", "tab", "changed", "active"}], "tabs": [{"id",
  "label", "title", "kind", "path", "project", "changed", "error", "versions": [{"index", "name", "time"}],
  "version"}], "active": id, "title", "recent": [{"path", "project"}], "notice"}`, on registering and whenever the
  tabs change; the page's tab strip draws it. A project's
  `id` is its name or null ("other", its `label`); its `tab` is the tab a click on it selects. Tab ids are opaque to
  the page. A tab's `versions` are oldest first: `index` is its place in the list, `name` null for an unnamed version,
  `time` seconds since the epoch; `version` is the index on screen. The page's core ignores the type.
- page to server: `U` messages with `command: "tab"` and `text: {"action": "select" | "close", "id"}`,
  `{"action": "open", "path"}`, `{"action": "version", "id", "index"}`, `{"action": "move", "id", "index"}` or
  `{"action": "move_project", "project", "index"}`. A click on a project selects the project's `tab`. `move` puts the
  tab at `index` among the other tabs of its project (past the end is the end), `move_project` the project at `index`
  among the other projects, never after "other"; both answer with a `tabs` message and change nothing on screen.
- Python to server: the command `{"type": "open", "path"}`, answered with `{"ok", "error"}` once the file is read
  and in its tab (`open_file`); on screen only within the project on screen.
- the `tabs` message also carries `notice`: why the last file did not open, shown in the strip until the next one.

## Later

- Several tabs at once: draw the chosen tabs as groups of one scene, overlaid or side by side.
- ocpview's mesh reader (3MF object names, GLB nodes) moved into the viewer, so file tabs and pictures read alike.

Tickets are in `issues/`, worked in number order unless their `Blocked by` lines allow otherwise.
