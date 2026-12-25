# b3dprint

3D-printing features for build123d, named by their orientation in print, a printer
tolerance setting (off by default), and a small parts library of measured hardware.

## Install

The shared CAD venv has it (`install-cad-venv` installs it editable). Any other venv
with build123d (tested on 0.14):

```sh
uv pip install --python <project>/.venv/bin/python -e <path to>/cad_viewer/b3dprint
```

Tests: `cd b3dprint && uv run --no-project --python ../.venv/bin/python --with pytest -- python -m pytest`.

## Use

```python
from build123d import Box, Pos
from b3dprint import tolerance
from b3dprint.features import pause_pocket_h, hole_h
from b3dprint.hardware import M2_HEX_NUT

tolerance.set_profile(tolerance.ANET_A8_PLA)   # or leave NOMINAL: sizes modelled as given

nut = pause_pocket_h(M2_HEX_NUT, axis_z=5.0)    # standing nut, dropped in at a pause
part = Box(12, 8, 10).moved(Pos(0, 0, 5)) - nut.cut - hole_h(2.4, 20).cut.moved(Pos(0, 0, 5))
print(f"pause after the layer at z = {nut.pause_z}")
```

Every feature takes the sizes that should print and returns a `Feature`: `cut`,
`hardware` (the item in place, for assemblies) and, for pause pockets, `pause_z`.
Frames and conventions: the docstring of `b3dprint.features`.

## Tolerance

`b3dprint.tolerance` holds the current `Profile`: `NOMINAL` (default, no compensation),
`ANET_A8_PLA` (measured) and `BAMBU_X2D_UNCALIBRATED` (placeholder). `set_profile(p)`
sets it for the script, `with using(p):` for a block. A profile compensates vertical
holes (a calibration table), horizontal holes, flat-walled widths, bridged heights and
countersinks, and carries the layer grid that pause heights snap to.

## Features

| Orientation | Features |
| --- | --- |
| Axis vertical (`_z`) | `hole_z`, `countersink_z`, `nut_slot_z`, `pause_pocket_z`, `crush_rib_bore_z` |
| Opens up / down | `counterbore_up`, `counterbore_down`, `nut_pocket_z_up`, `nut_pocket_z_down` |
| Axis horizontal (`_h`) | `hole_h` (pointed, flat or round roof), `counterbore_h`, `nut_pocket_h`, `nut_slot_h`, `pause_pocket_h` |
| Edges | `edge_fillet_up`, `edge_chamfer_up`, `edge_chamfer_down`, `edge_round_down` |
| Visible edges, for looks | `b3dprint.smooth.edge_smooth`: a curvature-continuous round, no shading line where it starts |

`edge_smooth(part, edges, joint)` rounds straight edges between flat faces and whole rims. Round the upright edges
first, then the rim that results; `joint` is the reach along each face (a fillet of radius 0.64 * joint looks as
large).

## Connectors

One call to `b3dprint.connectors` gives both halves of a joint, drawn as they sit when joined, with the clearance,
the hardware, the way in and small test pieces:

```python
from b3dprint.connectors import dovetail, fit_test

joint = dovetail(length=40).placed(Pos(0, 0, 25))       # mating plane at z = 25, A below, B above
base, slider = joint.a.on(base), joint.b.on(slider)
pieces = fit_test(lambda c: dovetail(clearance=c), (0.1, 0.2, 0.3))     # half A once, half B marked 1, 2, 3
```

| Connector | For | Held by |
| --- | --- | --- |
| `spline` | a lever or knob at any of 30 angles | one screw |
| `face_teeth` | a tilt joint that locks in steps | one screw |
| `lip` | a module that hangs on a 45 deg seat | two screws |
| `dovetail` | sliding on, tight only at the end | its own wedge |
| `jigsaw` | a flat part too big for the bed (`Connector.split`) | glue or screws |
| `ball_coupling` | coming back to the same place every time | magnets |
| `snap_pin` | joining two parts for good with a loose pin | barbs |
| `clip` | a cover that comes off again and again | barbs |
| `bayonet` | a round cap, a short turn | lugs and a click |
| `hinge` | printed in place, bushings in a second plastic | itself |

Only the spline's fit has been printed (on an Anet A8, PLA). Print a `fit_test` before relying on any other.
The snaps rest without any bend, carry their load on a flat shoulder and get prongs long enough for their plastic
(`plastic=PLA`, `PETG`, `PA12`); `notes` gives the strain, the depth needed and rough forces.

`b3dprint.hardware`: hex and square nuts, screws, washers, bearings, each with the
source of its sizes (measured or the norm's).
