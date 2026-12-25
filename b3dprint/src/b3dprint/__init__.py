"""b3dprint: 3D-printing features and measured hardware for build123d.

- `b3dprint.features`: holes, screw seats, nut pockets and slots, print-pause inserts, crush ribs and edge
  treatments, named by their orientation in print (`hole_z`, `hole_h`, `nut_pocket_z_up`, `pause_pocket_h`, ...).
- `b3dprint.connectors`: joints between two parts (spline, face teeth, lip, dovetail, jigsaw, ball coupling, snap pin,
  clip, bayonet, hinge), both halves from one call, with test pieces.
- `b3dprint.smooth`: curvature-continuous rounding of visible edges.
- `b3dprint.tolerance`: the printer profile that turns printed sizes into modelled ones (off by default).
- `b3dprint.hardware`: the parts library, nuts, screws, washers and bearings with measured sizes.

    from b3dprint import tolerance
    from b3dprint.features import pause_pocket_h, hole_h
    from b3dprint.hardware import M2_HEX_NUT
"""
from . import connectors, features, hardware, smooth, tolerance

__all__ = ["connectors", "features", "hardware", "smooth", "tolerance"]
