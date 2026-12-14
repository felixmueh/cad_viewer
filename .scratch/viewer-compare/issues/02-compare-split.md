# 02: Split, and swap

**What to build:** `w` (or the toolbar's split button) draws A and B at the same place, A on one side of a vertical
divider Felix drags across the view and B on the other, through one camera. `q` (or `⇄`) swaps which side shows A.

**Blocked by:** 01

**Status:** open

Spec: `../spec.md` (Modes). Prototype: `../../compare-prototype/interaction.html`, variant `split` (draws the scene
twice through one camera, each clipped to its side of the divider). Needs drawing two models through one camera in
three-cad-viewer (its render loop only redraws on input, the "idle tools" patch).

- [ ] Split shows A left of the divider and B right of it, the camera kept from before.
- [ ] The divider drags; its place is kept while split stays on.
- [ ] `q` and `⇄` swap the sides; the toolbar's text follows.
- [ ] Rotating, zooming and the measure tools still work in split.
