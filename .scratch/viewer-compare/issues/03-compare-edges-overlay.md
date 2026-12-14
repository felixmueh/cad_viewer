# 03: Edges overlay

**What to build:** `o` (or the toolbar's button) draws A solid and B's edges in colour over it, camera kept. `q`
swaps which one is solid.

**Blocked by:** 02 (both change three-cad-viewer's drawing and the toolbar; one after the other avoids conflicts)

**Status:** resolved

Spec: `../spec.md` (Modes, What the prototypes showed). Prototype: `../../compare-prototype/render_variants.py`,
variant 2b. Needs per-side style overrides (edges only, edge colour) and a polygon offset or edges drawn on top, so
coincident edges do not z-fight; today `modes=Render.EDGES` draws a solid's edges in the default colour, not the
object's (see `../../../SESSION.md`).

- [ ] B's edges show in one clear colour over solid A, with no z-fighting where they coincide with A's.
- [ ] `q` swaps which side is solid.
- [ ] Works on file tabs with meshes as well as on B-rep.

## Comments

2026-12-14: done on `compare-03`: three-cad-viewer `6dba9e7`, ocp_viewer `c113ae6` (merged with `compare` incl.
diff in `e4ef9d3`). Protocol refinements: a leaf may carry `edge_color` (CSS colour): three-cad-viewer draws that
shape's edges (or a leaf of edges alone) in it, keeps it through black edges and the edge colour setting, draws them
after other edges with a stronger polygon offset (no z-fighting where they lie on the solid side's edges), and gives a
shape without edges (a mesh tab) its feature edges (30°, not pickable). The server's overlay (`compare.overlay`, on
`_merge`, `Mode(keeps_camera=True, swap=SWAP_IN_SCENE)`) keeps the solid side as shown and sets the other's shapes to
state `[0, 1]` with `edge_color` `#0073ff`; its config carries every leaf's `states`, since after a swap the ids are
the same with faces and edges the other way round and the page would restore the old ones. A's annotations only, as
in split. Toolbar: "edges overlay" (`o`), `⇄` works in it. Not done: B's edges hidden inside solid A are not drawn
(TODO in `compare.overlay`); no colour legend beyond the button's tooltip.

2026-12-14: merged into integration branch `compare`: three-cad-viewer `6dba9e7`, ocp_viewer `c113ae6` (tip `e4ef9d3`).
