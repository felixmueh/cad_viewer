# 04: Boolean diff

**What to build:** `d` (or the toolbar's button) shows A−B red (removed), B−A green (added) and A∩B grey and slightly
opaque (~18 %), camera kept. The server computes the booleans on the B-rep in the background and caches them per
pair of versions; meanwhile A stays on screen and the button spins. `q` swaps which way it reads.

**Blocked by:** 01

**Status:** open

Spec: `../spec.md` (Boolean diff). Prototype: `../../compare-prototype/render_variants.py`, variant 5. Each version's
backend message (`B`) holds its B-rep (OCCT binary BRep per part); OCCT is already loaded in the server process.

- [ ] Diff of two shown models and of two STEP file tabs: red, green and grey as above; an assembly is one whole per
      side.
- [ ] Computed in the background: A stays on screen, the button spins, other modes stay usable, switching away does
      not cancel; coming back to the same pair shows the cached result at once.
- [ ] Greyed with "diff needs B-rep (STEP or a shown model)" when either side is an STL, 3MF or GLB tab.
- [ ] `q` swaps A and B.
