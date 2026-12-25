---
name: 3d-printing
description: 3D printing (FDM) of designed parts. Use when choosing filament for a part, designing for printability, choosing print orientation, exporting print files, planning test prints, setting fits, holes, captive nuts and supports, mounting a printed gear, pulley or drum on a motor shaft, or adding text or a second colour.
---

# 3D printing

The project's `AGENTS.md` overrides this skill. If the user's own instructions name personal print notes (their
printer's measured hole shrinkage, fits that passed, bridges, supports; their slicer and tools), read them before
sizing a hole, a fit or a nut pocket, and add new test results there; they override this skill where they conflict.

## Material selection

- Use the project's specified material. When choosing one, read the user's filament notes if they have any.
  Identify what could rule out the simplest candidate, such as flex, heat, creep, wear or moisture-sensitive fits.
  For nylon, compare properties and fits at service humidity.
- Check the exact grade against the intended printer, nozzle, feed path and drying setup. When material choice
  affects a fit or load-bearing feature, use the intended grade and orientation for the relevant test print.

## Files and orientation
- Deliver **3MF + STEP** per part; STL only if asked.
- Each part in print orientation, lying on z = 0. **Rotate, never mirror** (a past export mirrored a part); check
  handedness after every reorientation.
- Export print files only once a part's design is settled; during design, update only the review assembly.

## Printability: don't overdo it
- For a complex part, inspect critical walls, holes and roofs in the slicer, in print orientation with its
  bottom at Z = 0. Interpret any printability check against the intended print setup and measured tests.
- Round horizontal holes, short overhangs and short bridges print fine. Teardrops and 45° tricks only where really
  needed: long or large overhangs, or holes that must be precise.
- **Supports: the user paints them in the slicer.** Don't model breakaway supports; tell them where supports go (size,
  height over the bed, span). Avoid them where cheap: choose the orientation, a chamfer, a flat on top of a pocket.
- Holes print undersize on most FDM printers. Size every hole, countersink and pocket from measured values for
  the printer in use, and compensate in the CAD, through the project's hole helper by orientation. The slicer's XY size compensation
  stays at 0: it also shrinks outsides and shifts fits that already passed.
- In build123d these features and the compensation come from `b3dprint` (the `cad` skill): set the printer's
  tolerance profile once (`tolerance.set_profile`), and the features use it.

## Test prints
- **As small and quick as possible.** Keep only the dimensions being tested; cut every floor, extra length, height or
  wall the test doesn't need (2026-12-08). Example: a bridge test is the bridge on two short walls, 10 mm deep.
- Cut test pieces straight from the real model (an intersection with a box) rather than redrawing them, so the test
  matches the part.
- Variants side by side, marked with notches (1, 2, 3 …), when a fit value is unknown.
- A joint from `b3dprint.connectors`: `fit_test(make, clearances)` lays out its smallest test pieces, marked with
  grooves. Snaps and clips can carry a lasting load when they rest without bend; its snaps are built that way.
- Test before big prints whenever a fit, hole size or overhang is uncertain.

## Fits and hardware in prints
- **Crush ribs** for press fits on tubes, rods and sockets.
- Captive nuts: hot-pressed into an undersized hex pocket (soldering iron), or dropped in at a **print pause** (give
  the pause height, what to drop in, which way up).
- **Flush hardware** where possible: heads and nuts in pockets, nothing poking out. Choose screw lengths so the tip
  ends just past the nut and inside the part.
- Adjustment: **eccentric bushings** with index marks and plier holes.
- **Motor shafts**: carry the torque into the print through a metal hub, a bought pulley or pinion, or a D-flat with
  a D-bore; a grub screw on a round shaft is for test prints only. Read [motor-drives.md](motor-drives.md) before
  designing such a joint and in the final check before printing.
