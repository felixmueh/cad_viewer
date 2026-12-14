# 02: Split, and swap

**What to build:** `w` (or the toolbar's split button) draws A and B at the same place, A on one side of a vertical
divider Felix drags across the view and B on the other, through one camera. `q` (or `⇄`) swaps which side shows A.

**Blocked by:** 01

**Status:** resolved

Spec: `../spec.md` (Modes). Prototype: `../../compare-prototype/interaction.html`, variant `split` (draws the scene
twice through one camera, each clipped to its side of the divider). Needs drawing two models through one camera in
three-cad-viewer (its render loop only redraws on input, the "idle tools" patch).

- [ ] Split shows A left of the divider and B right of it, the camera kept from before.
- [ ] The divider drags; its place is kept while split stays on.
- [ ] `q` and `⇄` swap the sides; the toolbar's text follows.
- [ ] Rotating, zooming and the measure tools still work in split.

## Comments

2026-12-14: done on `compare-02`: three-cad-viewer `e4cacd5` (`Viewer.setSplit`, `setSplitPosition`, `getSplit`;
the pick buffer is drawn split too), ocp_viewer `a27d4ca`. Protocol refinements: `compare.a` and each of
`compare.sides[]` carry `path`, the id of its group in the composed scene (`/compare/<label with ∕>`); `compare`
carries `swapped`; page to server `{"action": "swap"}` toggles it while compare is on, compare off resets it. Each
mode is a `compare.Mode(keeps_camera, swap)` in `compare.MODES` (a dict now): split keeps the camera, side by side
fits and restores on leaving (also when leaving for split); `swap` is `SWAP_IN_PAGE` (split: the page swaps, no new
scene) or `SWAP_IN_SCENE` (the key includes `swapped` and swap redraws, keeping the camera). The measure backend is
the composed versions' backend models under the same paths (`Comparison.backend`), for split and side by side.
Composition is `compare._merge(messages, labels, offsets)`; split and side by side build on it.

2026-12-14: resolved on integration branch `compare`: three-cad-viewer `e4cacd5`, ocp_viewer `a27d4ca`.
