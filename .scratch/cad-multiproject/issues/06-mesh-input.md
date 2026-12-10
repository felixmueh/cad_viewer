# 06: ocpview reads STL, GLB and 3MF

**What to build:** `ocpview part.stl` (and `.glb`, `.3mf`) renders the mesh like a STEP file, also for a loose file
outside any project (through the shared venv). OCP reads STL and glTF itself; 3MF has no OCP reader and needs a
small parser or a library in the shared venv: pick the lighter one. Start with a check that a large print STL loads
fast enough to keep the tool painless; report the timings.

**Blocked by:** 02

**Status:** resolved

- [x] One short line renders an STL, a GLB and a 3MF (e.g. a slicer project from caro_tisch's prints).
- [x] A loose file in a folder without `.venv` renders through the shared venv.
- [x] Timings for a large STL (cold and repeat) are in the final report.
- [x] The cad skill's ocpview lines mention mesh input.

## Comments

2026-12-10 (home repo 838fa2a):

- Paths: STL through build123d's `import_stl` (OCCT's reader); glTF/GLB through OCCT's `RWGltf_CafReader` (Z-up,
  mm: build123d GLBs come back in the CAD frame, with part names and colours); 3MF through lib3mf, already in the
  shared venv as a build123d dependency, so no parser of our own. Each 3MF build item is a part, placed by its
  transform (components resolved), named from the slicer's config (PrusaSlicer `Slic3r_PE_model.config`, Bambu/Orca
  `model_settings.config`), else the model, else the file. build123d's `Mesher.read` was no option: it ignores the
  build transforms and makes a B-rep face per triangle. Every mesh part is a triangulation-only face, as
  `import_stl` makes it, so `--list`, `--focus`, `--only` work unchanged; mesh parts have no black edges.
- Speed: ocp_tessellate computes normals for such faces in a Python loop per triangle. Unpatched, the 901k-triangle
  `3d_print/prints/nude_vase/hollowed.stl` took 21.2 s for its first picture and 2.3 s per repeat (the loop is 15 s,
  outlining every triangle as an edge 2 s more and ~65 MB sent, of which the viewer draws nothing). ocpview now
  swaps in a vectorised normals function and skips the triangle outlines (same picture, at most 1 grey level apart).
  With it: 5.1 s from a stopped service (service start ~1.5 s, build123d import 0.9 s, STL read 0.3 s, mesh and
  picture 2.3 s), 0.9 s per repeat, 0.95 s for a new view, 1.1 s after the file changed.
- 3MF: PrusaSlicer project with four 410k-490k-triangle objects (`muppets.3mf`, 1.8M triangles): 7.0 s first, 1.5 s
  repeat; reading it is 3.2 s (lib3mf 0.9 s, filling OCCT triangulations node by node ~2 s). caro_tisch's
  `lamp_rail_holders_bed_all4.3mf` (4 named objects): 0.4 s first, 0.2 s repeat. A Bambu Studio project (objects
  in `3D/Objects/*.model`, components) lists with its four names in 3.3 s.
- glTF: OCCT's reader keeps UV nodes, and ocp_tessellate treats UV nodes as a surface to evaluate: the service
  crashed (no traceback) on the first GLB picture. The reader's UV nodes are now removed. A Draco-compressed GLB
  (Blender asset in `bed/build`) fails with "holds no triangles".
- Loose files: all checks ran in a scratch folder with no `.venv` up the tree; the service ran from the shared venv.
- A cut through a mesh shows the inside of its walls, not hatched caps. Cuts on slicer 3MFs often fail, but B-rep
  boxes 100 mm off the origin fail the same way: noted with the existing `--cut` bug in the home `SESSION.md`.
