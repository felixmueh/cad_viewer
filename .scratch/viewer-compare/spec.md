# Comparing two versions in the live viewer (draft)

Felix often wants to see two versions of a model against each other. Agents already put versions in tabs
(`show(scene=)`, `ocpview --tab`); the viewer composes the comparison, so no agent has to lay it out by hand.
Prototypes (2026-12-13) in `../compare-prototype/`: `render_variants.py` (the looks, on real geometry, in a viewer)
and `interaction.html` (five ways to drive it).

## Decided so far (Felix, 2026-12-13)

- **A pair, A and B**, compared in one view with one camera. Each side is a tab's version: B can be an earlier
  version of the same tab, another tab, or a tab of another project (Felix: compare between different things as
  well as between versions).
- **Keys plus a toolbar along the bottom of the view** (prototype variants `keys` and `toolbar`): the keys are the
  fast way, the toolbar is there because keys are forgotten; each button's tooltip names its key. A mode is computed
  only when chosen (lazy), then cached for that pair of tab versions, so nothing is spent on views nobody looks at.
- **Pins** (variant `pins`, A and B marked on the tabs) are good, but are not the whole answer to choosing B: see
  "Baseline" below.
- **Modes**, from the prototypes:
  - **Side by side**: the versions next to each other in one scene, spaced by bounding box, a label over each.
    Liked. The only mode that takes more than two tabs (options A, B, C, ...); every other mode compares exactly
    two. How the extra tabs are picked is open (see below).
  - **Edges overlay**: B's edges in colour over solid A (prototype variant 2b). Situationally the right tool.
  - **Boolean diff**: A−B red (removed), B−A green (added), A∩B grey and slightly opaque (variant 5, ~18 %), not
    the common part as edges (5b). Surprisingly useful: shows at a glance where tolerances changed.
  - **Deviation heatmap**: B coloured by signed distance to A, in bands, with a colour bar (variant 7).
    Situationally useful.
  - **Split**: a draggable divider, A on one side of the line and B on the other, same camera (variant `split`).
    Liked; one of the modes in the toolbar.
- Rejected looks: B as a transparent ghost over A (z-fighting, removals invisible), both tinted half-transparent
  (mixes to brown), both versions' edges (a thicket on real parts).

## Not decided yet

- Blink (`q`, swap A and B keeping the camera): not reviewed yet.
- **Baseline: what A is compared against when no pair was chosen.** Felix wants a natural way to say "this model is
  the next iteration of that", ideally without the older version open as a tab, so there is always something to
  compare against. Not Git commits. Candidates, combinable:
  - a tab keeps its earlier versions, so the default B is the same tab's previous version. Decided for the first
    step: versions are kept only when an agent asks (`show(new_version=True)`), in memory, lost on restart; ticket
    `../viewer-tabs/issues/06-tab-versions.md`;
  - "set as baseline" on a tab freezes its current version; later versions compare against it until it is set
    again (like zeroing a scale);
  - an agent links a new tab to the one it iterates on (`show(scene="option B", based_on="main")`), so B defaults to
    that tab;
  - a pin (shift-click, or the B marker on a tab) overrides all of these.
- How side by side gets more than two tabs: e.g. shift-click adds tabs to a selection, or "all tabs of the project".
  Layout for many: one row along X, or a grid.
- The keys: proposed `q` swap, `o` edges overlay, `O` side by side, `d` diff, a key for the heatmap. Taken in the viewer's
  keymap (`three-cad-viewer/src/core/viewer-state.ts`): digits 0–6 and 8, `A g G p t b R r x L D P I h T C M Z S`,
  Space, Escape, and `a v e f s` in select mode.
- Hold-to-peek and a fade slider: tried in `interaction.html`, not judged.
- Assemblies: pair parts by name, class them identical / moved / changed, show a moved part as ghost plus arrow
  (variant 6). Not judged.

## What the prototypes showed the build needs

- Two tabs drawn in one scene with per-tab style overrides (tint, alpha, edges only, edge colour), and edges drawn on
  top or a polygon offset against z-fighting.
- Per-vertex colours in the protocol and renderer for the heatmap (the prototype fakes it with one mesh per band), and
  a fast distance query: numpy took ~54 s for the carriage.
- Booleans on the B-rep in the server, in the background: ~1 s each on a real part, ~12 s for a 35-part assembly.
  OCCT's solid offset failed on that part, so a tolerance band that hides thin skins is not available.
- A legend (colour bar, caption) that does not collide with the tree panel.
