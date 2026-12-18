// PROTOTYPE, throwaway. Question: does the OCP viewer feel better as a desktop app that viewer links open in,
// than as a Firefox tab with the self-closing /go page?
//
//   ./run [URL]          start the app, or hand URL to the running one (single instance)
//
// URL: a viewer link, http://127.0.0.1:<port>/go?... or /viewer?... (what ocpview prints). The app keeps one
// window per viewer port. A link for a port that already has a window is followed by asking that viewer's server
// (GET /go: the server puts the tab on screen in the connected page), then the window is raised through niri
// (on Wayland an app cannot raise itself). A link for a new port opens a window on /viewer?... directly.
// Without a URL: a window on the default port 3940.

const { app, BrowserWindow, Menu, session, shell } = require("electron");
const { execFile } = require("node:child_process");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");

const DEFAULT_PORT = 3940;
const LINK = /^http:\/\/(127\.0\.0\.1|localhost):(\d+)\/(go|viewer)(\?.*)?$/;
const windows = new Map(); // port -> BrowserWindow

const log = (...args) => console.log(new Date().toISOString().slice(11, 23), ...args);

// ------------------------------------------------------------------ single instance
if (!app.requestSingleInstanceLock()) {
    app.quit();
} else {
    app.on("second-instance", (_event, argv) => {
        const url = argv.find((a) => LINK.test(a));
        log("second instance", url ?? "(no link)");
        url ? follow(url) : raise(windows.values().next().value ?? open(DEFAULT_PORT, ""));
    });
    app.whenReady().then(() => {
        Menu.setApplicationMenu(null);
        trustSpaceMouse();
        const url = process.argv.find((a) => LINK.test(a));
        url ? follow(url) : open(DEFAULT_PORT, "");
    });
    // Closing the last window quits, as an app does; the viewer server keeps running.
    app.on("window-all-closed", () => app.quit());
}

// ------------------------------------------------------------------ links
async function follow(url) {
    const [, host, port, , query = ""] = url.match(LINK);
    const win = windows.get(port);
    if (!win) {
        open(port, query);
        return;
    }
    const started = Date.now();
    try {
        // /go answers 200 once a page took the switch, 302 when none is connected, 404 for a gone tab.
        const res = await fetch(`http://${host}:${port}/go${query}`, { redirect: "manual" });
        log(`/go ${res.status} in ${Date.now() - started} ms`);
        if (res.status === 302 || res.status === 0) win.loadURL(`http://${host}:${port}/viewer${query}`);
        if (res.status === 404) flash(win, "That tab is gone (closed more than 14 days ago?)");
    } catch (err) {
        log("/go failed", err.message);
        win.loadURL(`http://${host}:${port}/viewer${query}`);
    }
    raise(win);
}

function open(port, query) {
    const win = new BrowserWindow({
        width: 1400,
        height: 900,
        title: `OCP viewer :${port}`,
        backgroundColor: "#ffffff",
        webPreferences: { contextIsolation: true, sandbox: true },
    });
    windows.set(String(port), win);
    win.on("closed", () => windows.delete(String(port)));
    win.loadURL(`http://127.0.0.1:${port}/viewer${query}`);
    // The server is not running: say so, and retry every 2 s.
    win.webContents.on("did-fail-load", (_e, code, desc, failedUrl, isMain) => {
        if (!isMain || code === -3) return; // -3: aborted by the next navigation
        log("load failed", desc);
        win.loadURL(
            "data:text/html," +
                encodeURIComponent(
                    `<body style="font:14px system-ui;padding:40px;color:#555">No viewer on port ${port} ` +
                        `(${desc}). Retrying…<script>setTimeout(()=>location.replace(${JSON.stringify(failedUrl)}),2000)</script>`,
                ),
        );
    });
    // Links out of the viewer (none today) go to the browser, never a second app window.
    win.webContents.setWindowOpenHandler(({ url }) => {
        shell.openExternal(url);
        return { action: "deny" };
    });
    keys(win);
    return win;
}

// ------------------------------------------------------------------ keys
// A browser's tab keys, on the viewer's tabs. The prototype drives the page's tab strip as a user would (clicks on
// its elements, its own `u` key), so the viewer needs no change; the build would call the strip directly.
//   Ctrl+W            close the tab on screen          Ctrl+Shift+T   reopen the last closed tab (the strip's `u`)
//   Ctrl+Tab, Ctrl+PgDn  next tab                     Ctrl+Shift+Tab, Ctrl+PgUp  previous tab (wrapping)
//   Ctrl+1 … Ctrl+8   that tab                         Ctrl+9         the last tab
//   Ctrl+T            the + menu (open a file, recently closed)
//   Alt+Tab / Alt+Shift+Tab, Alt+PgDn / Alt+PgUp  next / previous project (no browser has projects; Alt+Tab
//                     reaches the app only once niri's window switcher no longer binds it)
//   Ctrl+R, F5 reload   Ctrl+Shift+R reload without cache   Ctrl+Shift+I devtools   Ctrl+Q quit   F11 fullscreen
//   Ctrl+N, Ctrl+L    nothing (no new window, no address bar)
const STRIP = `(() => {
    const tabs = () => [...document.querySelectorAll(".ocp-tab-row .ocp-tab")];
    const projects = () => [...document.querySelectorAll(".ocp-project-row .ocp-project")];
    const step = (items, activeClass, by) => {
        if (items.length === 0) return;
        const at = items.findIndex((i) => i.classList.contains(activeClass));
        items[(at + by + items.length) % items.length].click();
    };
    return {
        close: () => document.querySelector(".ocp-tab-active .ocp-tab-close")?.click(),
        reopen: () => document.dispatchEvent(new KeyboardEvent("keydown", { key: "u", bubbles: true })),
        step: (by) => step(tabs(), "ocp-tab-active", by),
        nth: (n) => { const t = tabs(); (n < 0 ? t[t.length - 1] : t[n])?.click(); },
        menu: () => document.querySelector(".ocp-tab-add")?.click(),
        project: (by) => step(projects(), "ocp-project-active", by),
    };
})()`;

function keys(win) {
    const strip = (call) => win.webContents.executeJavaScript(`(${STRIP}).${call}`).catch((e) => log("strip", e.message));
    win.webContents.on("before-input-event", (event, input) => {
        if (input.type !== "keyDown") return;
        const ctrl = input.control || input.meta;
        const { shift, alt } = input;
        const key = input.key.length === 1 ? input.key.toLowerCase() : input.key;
        if (ctrl && !shift && key === "w") strip("close()");
        else if (ctrl && shift && key === "t") strip("reopen()");
        else if (ctrl && !shift && key === "t") strip("menu()");
        else if (ctrl && key === "Tab") strip(`step(${shift ? -1 : 1})`);
        else if (ctrl && !alt && key === "PageDown") strip("step(1)");
        else if (ctrl && !alt && key === "PageUp") strip("step(-1)");
        else if (ctrl && !shift && /^[1-8]$/.test(key)) strip(`nth(${Number(key) - 1})`);
        else if (ctrl && !shift && key === "9") strip("nth(-1)");
        else if (alt && !ctrl && key === "Tab") strip(`project(${shift ? -1 : 1})`);
        else if (alt && !ctrl && key === "PageDown") strip("project(1)");
        else if (alt && !ctrl && key === "PageUp") strip("project(-1)");
        else if (ctrl && shift && key === "r") win.webContents.reloadIgnoringCache();
        else if ((ctrl && key === "r") || key === "F5") win.webContents.reload();
        else if (ctrl && shift && key === "i") win.webContents.toggleDevTools();
        else if (ctrl && key === "q") app.quit();
        else if (key === "F11") win.setFullScreen(!win.isFullScreen());
        else if (ctrl && (key === "n" || key === "l")) {
            /* swallowed */
        } else return;
        event.preventDefault();
    });
}

// ------------------------------------------------------------------ raising the window
// Wayland gives focus only to what the user just touched, so win.focus() from a link click is ignored; niri's IPC
// can focus any window by id. Matched by the app's pid and the window's title.
function raise(win) {
    if (win.isMinimized()) win.restore();
    win.show();
    win.focus();
    execFile("niri", ["msg", "--json", "windows"], (err, out) => {
        if (err) return log("niri msg failed:", err.message);
        const title = win.getTitle();
        const mine = JSON.parse(out).filter((w) => w.pid === process.pid || w.title === title);
        const target = mine.find((w) => w.title === title) ?? mine[0];
        if (!target) return log("no niri window for", title);
        execFile("niri", ["msg", "action", "focus-window", "--id", String(target.id)], (e) =>
            log(e ? `niri focus failed: ${e.message}` : `focused niri window ${target.id}`),
        );
    });
}

function flash(win, text) {
    win.webContents.executeJavaScript(
        `(() => { const d = document.createElement("div"); d.textContent = ${JSON.stringify(text)};
          Object.assign(d.style, {position: "fixed", top: "12px", left: "50%", transform: "translateX(-50%)",
            background: "#222", color: "#fff", padding: "6px 12px", borderRadius: "4px", zIndex: 99999,
            font: "13px system-ui"});
          document.body.append(d); setTimeout(() => d.remove(), 3000); })()`,
    );
}

// ------------------------------------------------------------------ SpaceMouse
// The page dials the SpaceMouse driver, spacenav-ws, at wss://127.51.68.120:8181 (three-cad-viewer spacemouse.ts).
// Its certificate is self-signed: Firefox trusts it because Felix accepted it once; this app trusts exactly that
// certificate, read from the driver's state folder, for that host only, and leaves every other check to Chromium.
const SPACEMOUSE_HOST = "127.51.68.120";

function trustSpaceMouse() {
    const state = process.env.SPACENAV_WS_STATE_DIR ?? path.join(process.env.XDG_STATE_HOME ?? path.join(os.homedir(), ".local/state"), "spacenav-ws");
    const file = path.join(state, "certs", `${SPACEMOUSE_HOST}.crt`);
    const pem = (text) => text.replace(/\s+/g, "");
    let trusted = null;
    try {
        trusted = pem(fs.readFileSync(file, "utf8"));
    } catch (err) {
        log("no SpaceMouse certificate:", err.message);
        return;
    }
    session.defaultSession.setCertificateVerifyProc((request, callback) => {
        if (request.hostname === SPACEMOUSE_HOST && pem(request.certificate.data) === trusted) callback(0);
        else callback(-3); // -3: Chromium's own verdict
    });
}
