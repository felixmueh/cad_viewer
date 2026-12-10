# 06: ocpview reads STL, GLB and 3MF

**What to build:** `ocpview part.stl` (and `.glb`, `.3mf`) renders the mesh like a STEP file, also for a loose file
outside any project (through the shared venv). OCP reads STL and glTF itself; 3MF has no OCP reader and needs a
small parser or a library in the shared venv: pick the lighter one. Start with a check that a large print STL loads
fast enough to keep the tool painless; report the timings.

**Blocked by:** 02

**Status:** ready-for-agent

- [ ] One short line renders an STL, a GLB and a 3MF (e.g. a slicer project from caro_tisch's prints).
- [ ] A loose file in a folder without `.venv` renders through the shared venv.
- [ ] Timings for a large STL (cold and repeat) are in the final report.
- [ ] The cad skill's ocpview lines mention mesh input.
