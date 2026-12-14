# 03: Edges overlay

**What to build:** `o` (or the toolbar's button) draws A solid and B's edges in colour over it, camera kept. `q`
swaps which one is solid.

**Blocked by:** 02 (both change three-cad-viewer's drawing and the toolbar; one after the other avoids conflicts)

**Status:** open

Spec: `../spec.md` (Modes, What the prototypes showed). Prototype: `../../compare-prototype/render_variants.py`,
variant 2b. Needs per-side style overrides (edges only, edge colour) and a polygon offset or edges drawn on top, so
coincident edges do not z-fight; today `modes=Render.EDGES` draws a solid's edges in the default colour, not the
object's (see `../../../SESSION.md`).

- [ ] B's edges show in one clear colour over solid A, with no z-fighting where they coincide with A's.
- [ ] `q` swaps which side is solid.
- [ ] Works on file tabs with meshes as well as on B-rep.
