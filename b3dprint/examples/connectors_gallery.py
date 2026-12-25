"""Every connector of b3dprint.connectors, for the viewer: `assembly_parts` with B lifted off A, `joined` as assembled,
`fit_tests` the test pieces in print orientation. A blue, B orange, printed loose items green, bought hardware grey.

    ../skills/cad/scripts/ocpview.py examples/connectors_gallery.py --live --tab connectors"""
from build123d import Color, Pos

from b3dprint.connectors import (ball_coupling, bayonet, clip, dovetail, face_teeth, fit_test, hinge, jigsaw, lip,
                                 snap_pin, spline)

ORDER = [spline, face_teeth, lip, dovetail, jigsaw, ball_coupling, snap_pin, clip, bayonet, hinge]
A, B = Color(0.30, 0.45, 0.62), Color(0.88, 0.62, 0.30)
LOOSE, BOUGHT = Color(0.35, 0.65, 0.42), Color(0.70, 0.70, 0.72)


def _laid_out(apart: bool):
    out = []
    for i, make in enumerate(ORDER):
        c = make()
        at = Pos((i % 5) * 75, -(i // 5) * 95, 0)
        # The hinge only folds partly, so that its leaves show; a loose pin stops halfway between A and B.
        t = (0.6 if make is hinge else 0.0) if apart else 1.0
        away, half = c.path(t), c.path((1 + t) / 2)
        out += [(f"{c.name} A", at * c.a.on(c.a.stub), A), (f"{c.name} B", at * away * c.b.on(c.b.stub), B)]
        out += [(f"{c.name} {n}", at * (half if make is snap_pin else Pos(0, 0, 0)) * s, LOOSE)
                for n, (s, _) in c.loose.items()]
        out += [(f"{c.name} {n}", at * (away if n.startswith(("screw", "magnet B")) else Pos(0, 0, 0)) * s, BOUGHT)
                for n, s in c.hardware.items()]
    return out


def assembly_parts():
    return _laid_out(apart=True)


def joined():
    return _laid_out(apart=False)


def fit_tests():
    rows = [(snap_pin, "clearance", (0.2, 0.3, 0.4)), (spline, "clearance", (0.2, 0.3, 0.4)),
            (clip, "clearance", (0.2, 0.3, 0.4)), (hinge, "bushing", (0.8, 0.9, 1.0))]
    return [(f"{make.__name__} {name}", Pos(0, -45 * row, 0) * piece,
             A if name.startswith("A") else B if name.startswith("B") else LOOSE)
            for row, (make, size, values) in enumerate(rows)
            for name, piece in fit_test(lambda v, make=make, size=size: make(**{size: v}), values)]
