# 04: Boolean diff

**What to build:** `d` (or the toolbar's button) shows A−B red (removed), B−A green (added) and A∩B grey and slightly
opaque (~18 %), camera kept. The server computes the booleans on the B-rep in the background and caches them per
pair of versions; meanwhile A stays on screen and the button spins. `q` swaps which way it reads.

**Blocked by:** 01

**Status:** resolved

Spec: `../spec.md` (Boolean diff). Prototype: `../../compare-prototype/render_variants.py`, variant 5. Each version's
backend message (`B`) holds its B-rep (OCCT binary BRep per part); OCCT is already loaded in the server process.

- [ ] Diff of two shown models and of two STEP file tabs: red, green and grey as above; an assembly is one whole per
      side.
- [ ] Computed in the background: A stays on screen, the button spins, other modes stay usable, switching away does
      not cancel; coming back to the same pair shows the cached result at once.
- [ ] Greyed with "diff needs B-rep (STEP or a shown model)" when either side is an STL, 3MF or GLB tab.
- [ ] `q` swaps A and B.

## Comments

2026-12-14: resolved on integration branch `compare`, ocp_viewer `b3cf205` (merged as `564b539`). Booleans run in a
worker process (`server/diff.py`, OCCT holds the GIL), cached by the pair of B-rep messages; `compare.busy` is
`["diff"]` while computing; `modes.diff` may also read `"diff failed: …"` or `"the diff's worker process died"`. Also
fixed: a B-rep arriving before its model no longer lands on the previous version, and a plain show clears the replaced
version's B-rep. Open question for Felix: A−B reads red ("removed") as specified, but A is usually the newest
version, so what it added shows red by default; `q` flips it.

2026-12-14: Felix decided to flip the default: A−B green (added), B−A red (removed); spec updated. Pin letters when pin B is on A's own version stay as implemented (C keeps its letter).
