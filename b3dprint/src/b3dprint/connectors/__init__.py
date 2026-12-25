"""Connectors between two printed parts. Each call returns a `Connector`: both halves as they sit when joined, the
clearance (compensated by the tolerance profile), the hardware, the way in, and small test pieces.

    from b3dprint.connectors import dovetail, fit_test
    joint = dovetail(length=40).placed(Pos(0, 0, 25))
    base, slider = joint.a.on(base), joint.b.on(slider)          # cut and add, both halves at the same place
    pieces = fit_test(lambda c: dovetail(clearance=c), (0.1, 0.2, 0.3))   # what to print first

UNTESTED in print, all but the spline's tooth fit (Anet A8, PLA): print a `fit_test` before relying on one.

- `spline`: a lever or knob at any of many angles, one screw.
- `face_teeth`: a tilt joint that locks in steps, one screw.
- `lip`: a module that hangs on a 45 deg seat, two screws.
- `dovetail`: slides on loosely and wedges tight at the end.
- `jigsaw`: a flat part too big for the bed, through `Connector.split`.
- `ball_coupling`: magnetic, comes back to the same place every time.
- `snap_pin`: a loose pin that joins two parts for good; it prints flat.
- `clip`: a cover that comes off again and again.
- `bayonet`: a round cap with a short turn.
- `hinge`: printed in place, its bushings in a second plastic.
"""
from .flexing import PA12, PETG, PLA, Plastic, bayonet, clip, hinge, snap_pin
from .pattern import Connector, Half, fit_test
from .rigid import ball_coupling, dovetail, face_teeth, jigsaw, lip, spline

__all__ = ["Connector", "Half", "PA12", "PETG", "PLA", "Plastic", "ball_coupling", "bayonet", "clip", "dovetail",
           "face_teeth", "fit_test", "hinge", "jigsaw", "lip", "snap_pin", "spline"]
