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
- **Switching** sends the tab's scene to the page and loads its model into the backend; the camera is kept, so
  flipping between two versions shows the difference. A `show()` makes its tab the active one; a file tab reloading
  does not.
- **The page's title is the active tab's**: a file tab's path (`~` for the home folder), a shown tab's name. Copy for
  agent puts the title in front of its line, so the line says which tab and which file it came from.
- **Page:** a tab strip above the viewer: click switches, `×` closes, `+` opens a file (recent files, or a path typed
  in). Agents open a file with `ocp_viewer.open_file(path)` or `python -m ocp_viewer --open PATH` against a running
  viewer.

## Protocol

`show()` opens a connection per message, so a tab cannot be a property of the connection; it travels in the model:

- the model message (`D`, type `data`) names its tab at `data.shapes.tab`, next to `annotations`. A message without
  it is for the tab `show`.
- the backend model (`B`) that `show()` sends right after its model message belongs to the tab of that model message.
- `ui` configs (`S`) and commands apply to the active tab.
- server to page: `{"type": "tabs", "tabs": [{"id", "label", "title", "kind", "path"}], "active": id, "recent": [path]}`,
  on registering and whenever the tabs change; the page's tab strip draws it. The page's core ignores the type.
- page to server: `U` messages with `command: "tab"` and `text: {"action": "select" | "close", "id"}` or
  `{"action": "open", "path"}`.
- Python to server: the command `{"type": "open", "path"}`, answered with `{"ok", "error"}` once the file is on
  screen (`open_file`).
- the `tabs` message also carries `notice`: why the last file did not open, shown in the strip until the next one.

## Later

- Several tabs at once: draw the chosen tabs as groups of one scene, overlaid or side by side.
- ocpview's mesh reader (3MF object names, GLB nodes) moved into the viewer, so file tabs and pictures read alike.

Tickets are in `issues/`, worked in number order unless their `Blocked by` lines allow otherwise.
