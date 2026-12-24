# Comparing versions in the live viewer

Felix often wants to see two versions of a model against each other. Agents already put versions in tabs
(`show(scene=)`, `ocpview --tab`) and in a tab's versions (`show(new_version=)`, `ocpview --new-version`); the viewer
composes the comparison, so no agent has to lay it out by hand. Prototypes (2026-12-13) in `../compare-prototype/`:
`render_variants.py` (the looks, on real geometry, in a viewer) and `interaction.html` (five ways to drive it).
Decided with Felix on 2026-12-13 and 2026-12-14; tickets in `issues/`.

## What is compared

- **A and B, in one view with one camera.** A is always the tab on screen, at the version on screen. Each other side
  is a tab's version: an earlier version of the same tab, another tab, or a tab of another project.
- **Compare is a state of the view**, not a tab of its own: a mode key or a toolbar button turns it on over the tab on
  screen, the same key again turns it off. Switching tabs, stepping versions or a show into A's or B's tab changes
  the comparison, which follows.
- **Baseline:** without a pin, B is the version before the one on screen in the same tab (the tab's previous version
  when Felix looks at the newest). A file tab, or a tab with one version, has no default B: the toolbar is greyed
  and says "no baseline: shift-click a tab".
- **Pins:** shift-click a tab adds it, at the version it has on screen, to the comparison as B, then C, D, ...; shift-
  click again removes it. Each pinned tab carries its letter; the project row shows the letter on a project that
  holds a pinned tab, and pins stay when Felix switches projects, so B can be in another project. The two-sided
  modes compare A with B, the first pin; side by side shows A and every pin. To pin an older version of the tab on
  screen: step to it, shift-click the tab, step back. A pin is on a version: the version cap never drops a pinned
  version, a pin on a tab's newest version follows plain shows (which replace that version), and closing the tab
  drops its pin. Pins are in memory only, like versions.

## Modes

| Key | Mode | What it draws |
|-----|------|---------------|
| `O` | side by side | A where it is, the pinned versions in a row along +X, spaced by bounding box, a label over each (tab name, and the version when the tab has several) |
| `w` | split ("wipe") | A and B at the same place, A on one side of a draggable vertical divider, B on the other, same camera |
| `o` | edges overlay | B's edges in colour over solid A |
| `d` | boolean diff | A−B green (added: A is the tab on screen, usually the newest), B−A red (removed), A∩B grey and slightly opaque (~18 %) |
| `q` | swap | swaps A and B in the mode on screen: which side of the split, which is solid, which way the diff reads |

- Taken in the viewer's keymap (`three-cad-viewer/src/core/viewer-state.ts`): digits 0–6 and 8,
  `A g G p t b R r x L D P I h T C M Z S`, Space, Escape, `a v e f s` in select mode, and `[` `]` (tab versions).
- **Side by side** is the only mode for more than two; the row has no grid, it just gets longer. Entering it fits the
  view to the row; leaving it restores the camera from before. A stays where it is, so a camera kept within compare
  still frames A.
- **Split, edges overlay and diff keep the camera**, as stepping versions does.
- **Compare button** in the viewer's main toolbar (Felix, 2026-12-16): greyed with the reason when there is nothing to
  compare, otherwise a click turns compare on in side by side; pressed while compare is on, a click turns it off.
- **Toolbar** along the bottom of the view while compare is on: what is compared (`A main 3/3 · B main 2/3`), the
  mode buttons, `⇄` swap; each tooltip names its key. With compare off the bottom shows nothing.
- **Lazy and cached:** a mode is computed only when chosen, then cached for that pair of versions, in memory.

## Joints

Added 2026-12-24 (Felix: "Moving the joints in compare ... should be possible"). Side by side, split and edges overlay
carry the versions' joints (`../viewer-joints/spec.md`); the diff does not, its booleans are of the versions as built.

- One slider per joint name moves that joint on every side, each by its own axes, `at` and followers, so all sides
  stand at the same angles even when built at different ones. With different limits the slider covers both ranges
  and each side stops at its own; the joint's tooltip says which. A joint only one side has moves that side; a
  follower only B has gets no row.
- The pose, configurations, choices and "save current" are those of A's tab: compare opens at A's pose and leaving it
  keeps what was moved. Scripts are told A's joints only, within A's limits.
- Unlocked, parts of any side can be dragged; handles are named `yaw (A)`, `yaw (B)`. Collisions are checked within
  each side, never between two. Annotations attached to a part (`on=`) ride along.
- Wire: the composed root has A's `scene` and `project`, and a `mechanism` whose `sides` hold each version's own
  (ocp_viewer `server/compare.py` `_joints_together`, `static/js/joints-panel.js` `sidesOf`).

## Protocol (a first guess; the tickets may refine it)

The server owns the comparison, as it owns the tabs, so every open page and a reload show the same one:

- page to server: `U` messages with `command: "tab"` and `text: {"action": "pin", "id"}` (toggles the tab's pin, at
  its version on screen), `{"action": "compare", "mode"}` (`"side"`, `"split"`, `"overlay"`, `"diff"`, or null for
  off) and `{"action": "swap"}`.
- server to page: the `tabs` message carries `compare: {"mode", "a": {"id", "index"}, "sides": [{"id", "index",
  "letter"}], "modes": {mode: null | "why not"}, "busy": [mode, ...]}`; each tab's `pin` letter; each project's.
- the scene a mode draws goes to the page as a model message, like a tab's; it is not kept as a version.

## Boolean diff

- On the B-rep, in the server, in the background. The server already holds each version's B-rep: the backend message
  (`B`) that `show()` sends is OCCT's binary BRep per part, and OCCT is loaded in the server process. A STEP file tab
  has full B-rep; an STL, 3MF or GLB tab is triangles only, so diff is greyed for it ("diff needs B-rep (STEP or a
  shown model)"); every other mode works on meshes.
- An assembly is compared as one whole per side. Booleans take ~1 s on a real part, ~12 s on a 35-part assembly:
  meanwhile A stays on screen, the diff button shows a spinner, the other modes stay usable, and choosing another
  mode does not cancel the computation.

## What the prototypes showed the build needs

- Two tabs drawn in one scene with per-tab style overrides (tint, alpha, edges only, edge colour), and edges drawn on
  top or a polygon offset against z-fighting.
- Booleans on the B-rep in the server, in the background: ~1 s each on a real part, ~12 s for a 35-part assembly.
  OCCT's solid offset failed on that part, so a tolerance band that hides thin skins is not available.
- A legend (colour bar, caption) that does not collide with the tree panel.
- Rejected looks: B as a transparent ghost over A (z-fighting, removals invisible), both tinted half-transparent
  (mixes to brown), both versions' edges (a thicket on real parts).

## Later

- **Fade:** both versions drawn as pictures with one camera and cross-faded with a slider (prototype `fade`); cheap
  once split draws both sides with one camera. Set aside by Felix on 2026-12-14.
- **Deviation heatmap** (variant 7): needs per-vertex colours in the renderer and protocol, and a fast distance query
  (numpy took ~54 s for the carriage).
- **Assemblies:** pair parts by name, class them identical / moved / changed, show a moved part as ghost plus arrow
  (variant 6).
- **More baselines:** "set as baseline" freezing a version; `show(scene="option B", based_on="main")` linking a new tab
  to the one it iterates on.
- **Mesh booleans** (e.g. manifold3d), so diff works on STL, 3MF and GLB tabs.
- A grid for side by side with many tabs.
- Rejected: hold-to-peek (Felix, 2026-12-14).
