"""A generic bracket and a three-part assembly in two versions: the prototype's test data when no build/sources.json
points at a real project's Git history (render_variants.py).

Frame: x along the bracket, y toward the back, z up; the base plate's underside is z = 0.
Version 2 against version 1, chosen so each kind of change the compare views must show is there once:
  - a hole moved 2 mm along x (material removed on one side, added on the other);
  - the wall 0.5 mm thicker toward the front (a small shift of one face);
  - a rib added between base and wall (material added);
  - the inner corner fillet r 3 -> r 6 (a changed round);
  - in the assembly, the block moved 12 mm along x and nothing else (a part that only moved).
"""
from build123d import Align, Axis, Box, Color, Cylinder, Pos, Rot, extrude, Polygon, Plane

STEEL, BLUE, ORANGE = Color(0.6, 0.62, 0.66), Color(0.3, 0.5, 0.8), Color(0.85, 0.6, 0.2)


def bracket(version):
    wall_t = 6.0 if version == 1 else 6.5
    hole_x = 20.0 if version == 1 else 22.0
    fillet_r = 3.0 if version == 1 else 6.0
    base = Box(80, 40, 6, align=(Align.CENTER, Align.MIN, Align.MIN))
    wall = Pos(0, 40 - wall_t, 0) * Box(80, wall_t, 45, align=(Align.CENTER, Align.MIN, Align.MIN))
    part = base + wall
    # The inner corner edge: along x, where the base's top meets the wall's front.
    corner = part.edges().filter_by(Axis.X).filter_by(lambda e: abs(e.center().Z - 6) < 0.01
                                                      and abs(e.center().Y - (40 - wall_t)) < 0.01)
    part = part.fillet(fillet_r, corner)
    for x in (-hole_x, hole_x):
        part -= Pos(x, 15, 0) * Cylinder(3.2, 6, align=(Align.CENTER, Align.CENTER, Align.MIN))
    part -= Pos(0, 40, 30) * Rot(90, 0, 0) * Cylinder(4, 20)        # the wall's mounting hole
    if version == 2:
        rib = Plane.YZ * Polygon((5, 6), (40 - wall_t, 6), (40 - wall_t, 38), align=None)
        part += extrude(rib, 2.5, both=True)
    return part


def parts(version):
    """[(label, shape, Color)] of the assembly in version 1 or 2."""
    plate = Pos(0, 10, -5) * Box(160, 70, 5, align=(Align.CENTER, Align.CENTER, Align.MIN))
    block_x = 55 if version == 1 else 67
    block = Pos(block_x, 0, 0) * Box(16, 16, 20, align=(Align.CENTER, Align.CENTER, Align.MIN))
    return [("plate", plate, STEEL), ("bracket", Pos(-20, -10, 0) * bracket(version), BLUE),
            ("block", block, ORANGE)]
