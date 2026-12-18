# Desktop viewer prototype (2026-12-18)

**Question:** does the OCP viewer feel better as a desktop app that viewer links open in, than as a Firefox tab
with the self-closing `/go` page?

- `main.js`: an Electron shell, one window per viewer port, single instance. A viewer link
  (`http://127.0.0.1:<port>/go?...` or `/viewer?...`) handed to a second start goes to the running app: for a
  port with a window it asks that server's `/go` (the server switches the connected page) and raises the window
  through niri's IPC (Wayland ignores an app's own focus request); for a new port it opens a window. A browser's
  tab keys work on the viewer's tabs (Ctrl+W, Ctrl+Shift+T, Ctrl+Tab, Ctrl+PgUp/PgDn, Ctrl+1…9, Ctrl+T for the +
  menu; Alt+Tab/Alt+Shift+Tab and Alt+PgUp/PgDn for projects, Alt+Tab only once niri's window switcher leaves it);
  the table is at `keys` in `main.js`. No server: a retry page.
- SpaceMouse: the page dials spacenav-ws at `wss://127.51.68.120:8181` (subprotocol `wamp`), whose certificate is
  self-signed. The app trusts exactly the driver's own certificate (`~/.local/state/spacenav-ws/certs/`), for that
  host only (`trustSpaceMouse`); checked: the socket opens. No permissions are involved.
- `run`: starts it detached (`--ozone-platform=wayland`, so niri sees app_id `ocp-viewer-prototype`); log in
  `build/app.log`.
- `herdr-plugin/`: a herdr link handler sending Ctrl-clicked viewer links to `run`
  (`herdr plugin link …/herdr-plugin`; undo with `herdr plugin unlink felix.ocp-viewer-links`).
- `ocp-viewer-prototype.desktop`: installed with `RUN` replaced by the path of `run` into
  `~/.local/share/applications/`.

```sh
npm install          # Electron into node_modules (gitignored)
./run                # the app on port 3940
./run 'http://127.0.0.1:3940/go?project=P&tab=T'
```

Measured: a link to the running app put the tab on screen in ~100 ms (`/go` 200) and niri focused the window.
