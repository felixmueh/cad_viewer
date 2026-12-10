# CAD tooling for several projects at once

Felix works on several build123d projects in parallel (caro_tisch now; tablet_bracket in 3d_print; `bed` is moving
from Onshape). Decided on 2026-12-10 (home repo wiki, "CAD workflow for agents", entry "Several CAD projects at once"):

- One shared CAD venv owned by this project, with unpinned build123d and the patched `combined` viewer; every
  build123d project's `.venv` is a symlink to it. ocpview falls back to it when it finds no `.venv`.
- Felix's live view: one viewer server per project, each on its own fixed port and browser tab (titled with the
  project), started on demand by the first ocpview call in that project and left running. A project is the Git
  top-level folder of the working directory; a worktree is its own project.
- Agent screenshots keep their own headless viewer (ocpview's service), shared by all projects.
- ocpview reads STL, GLB and 3MF; cadview (Blender) is retired, Blender itself stays installed.
- Tooling rule (wiki): painless and brief for agents; the common picture is one short line.

Felix's live viewer must never be stopped or shown into without his OK; ask him before the switch in ticket 02.
Nothing is pushed anywhere (`_Projects` is backed up automatically).

Tickets are in `issues/`, worked in number order unless their `Blocked by` lines allow otherwise.
