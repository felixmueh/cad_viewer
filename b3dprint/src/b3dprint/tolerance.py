"""Printer tolerance profiles: how much bigger to model an opening so it prints at its intended size.

Every feature in `b3dprint.features` takes the sizes that should PRINT (a 3.4 hole is a 3.4 hole) and asks the
current profile what to model. The default profile, `NOMINAL`, models every size as given: compensation is off
until a project turns it on.

    from b3dprint import tolerance
    tolerance.set_profile(tolerance.ANET_A8_PLA)      # for the whole script
    with tolerance.using(tolerance.ANET_A8_PLA):      # or for a block: the same part for another printer
        part = build()

A profile is a frozen dataclass, so a variant is `dataclasses.replace(ANET_A8_PLA, layer_height=0.16)`.

Why a module-level profile and not a parameter on every feature: a part is built for one printer at a time, and a
parameter would have to be threaded through every function of every project. Per-printer profile objects already
exist (`Profile`); building the same part for two printers is two `using(...)` blocks. If a project ever needs
two printers inside one build, a feature could later take an optional `profile=` without changing any call.

The profile also carries the layer grid (`layer_height`, `first_layer_height`): features that place a print pause
or sacrificial bridge layers snap those heights to it.

Orientations a profile compensates (each measured separately, because FDM holes shrink differently by direction):
- `hole_z`: a round hole whose axis is vertical in print (a calibration table, printed -> modelled diameter).
- `hole_h`: a round hole whose axis lies horizontal in print (a diameter offset).
- `flat`: the width between two flat vertical walls (a hex pocket across flats, a slot's width).
- `bridged`: a height whose top is a bridged ceiling (a nut slot's height): the ceiling sags, so it moves up.
- `countersink`: a 90 deg countersink's diameter at the face (the cone prints shallow: layer steps).
"""
from __future__ import annotations

import warnings
from contextlib import contextmanager
from dataclasses import dataclass
from math import ceil, floor
from collections.abc import Iterator

# ==============================================================================
# The profile
# ==============================================================================

# Grid arithmetic tolerance: a height within this of a layer boundary counts as on it.
_GRID_EPS = 1e-6


@dataclass(frozen=True)
class Profile:
    """One printer + slicer + material setup. All sizes in mm; offsets are added to a diameter or width.

    hole_z_points: calibration of vertical round holes as (printed, modelled) pairs, ascending. Between points:
        linear; below the first: the first segment's slope; above the last: `hole_z_slope_above` (modelled per
        printed mm), or the last segment's slope. Empty: `hole_z_offset` is added instead.
    hole_z_offset: added to vertical round holes when there is no table.
    hole_h_offset: added to horizontal round holes (axis lying flat).
    flat_offset: added across two flat vertical walls.
    bridge_offset: added to a height under a bridged ceiling.
    countersink_offset: added to a 90 deg countersink's diameter at the face.
    hole_z_min: below this printed diameter the table is extrapolated; features warn.
    layer_height, first_layer_height: the slicer's layer grid, for pause heights and bridge layers.
    note: where the numbers come from.
    """

    name: str
    hole_z_points: tuple[tuple[float, float], ...] = ()
    hole_z_slope_above: float | None = None
    hole_z_offset: float = 0.0
    hole_h_offset: float = 0.0
    flat_offset: float = 0.0
    bridge_offset: float = 0.0
    countersink_offset: float = 0.0
    hole_z_min: float = 0.0
    layer_height: float = 0.2
    first_layer_height: float = 0.2
    note: str = ""

    # ---- printed -> modelled ----
    def hole_z(self, d: float) -> float:
        """The diameter to model so a round hole with a vertical axis prints at d."""
        if not self.hole_z_points:
            return d + self.hole_z_offset
        if d < self.hole_z_min - _GRID_EPS:
            warnings.warn(f"{self.name}: hole_z({d}) is under the calibrated {self.hole_z_min} mm (extrapolated)",
                          stacklevel=2)
        return _interpolate(d, self.hole_z_points, self.hole_z_slope_above)

    def hole_h(self, d: float) -> float:
        """The diameter to model so a round hole with a horizontal axis prints at d."""
        return d + self.hole_h_offset

    def flat(self, w: float) -> float:
        """The width to model between two flat vertical walls so it prints at w."""
        return w + self.flat_offset

    def bridged(self, h: float) -> float:
        """The height to model under a bridged ceiling so it prints at h."""
        return h + self.bridge_offset

    def countersink(self, d: float) -> float:
        """The diameter at the face to model for a 90 deg countersink that should print at d."""
        return d + self.countersink_offset

    # ---- modelled -> printed (for walls checked as printed) ----
    def printed_hole_z(self, d_model: float) -> float:
        """What a vertical round hole modelled at d_model prints at."""
        if not self.hole_z_points:
            return d_model - self.hole_z_offset
        swapped = tuple((m, p) for p, m in self.hole_z_points)
        above = None if self.hole_z_slope_above is None else 1 / self.hole_z_slope_above
        return _interpolate(d_model, swapped, above)

    def printed_hole_h(self, d_model: float) -> float:
        return d_model - self.hole_h_offset

    def printed_flat(self, w_model: float) -> float:
        return w_model - self.flat_offset

    # ---- the layer grid ----
    def layer_tops(self, z: float) -> tuple[float, float]:
        """The layer boundaries at or below and at or above height z (z = 0 is the bed)."""
        if z <= self.first_layer_height + _GRID_EPS:
            return (0.0 if z < self.first_layer_height - _GRID_EPS else self.first_layer_height,
                    0.0 if z <= _GRID_EPS else self.first_layer_height)
        k = (z - self.first_layer_height) / self.layer_height
        lo = self.first_layer_height + floor(k + _GRID_EPS) * self.layer_height
        hi = self.first_layer_height + ceil(k - _GRID_EPS) * self.layer_height
        return round(lo, 9), round(hi, 9)     # 7.6, not 7.6000000000000005

    def snap_up(self, z: float) -> float:
        """The lowest layer boundary at or above z."""
        return self.layer_tops(z)[1]

    def snap_down(self, z: float) -> float:
        """The highest layer boundary at or below z."""
        return self.layer_tops(z)[0]


def _interpolate(x: float, points: tuple[tuple[float, float], ...], slope_above: float | None) -> float:
    """Piecewise linear through points (x ascending); outside them, the end segments' slopes (or slope_above)."""
    if len(points) == 1:
        return x + points[0][1] - points[0][0]
    if x >= points[-1][0]:
        (x0, y0), (x1, y1) = points[-2], points[-1]
        slope = slope_above if slope_above is not None else (y1 - y0) / (x1 - x0)
        return y1 + (x - x1) * slope
    i = max(1, next(k for k, (px, _) in enumerate(points) if px > x))
    (x0, y0), (x1, y1) = points[i - 1], points[i]
    return y0 + (x - x0) * (y1 - y0) / (x1 - x0)


# ==============================================================================
# Known profiles
# ==============================================================================

NOMINAL = Profile("nominal", note="no compensation: every size is modelled as given (the default)")

# Anet A8 (Klipper), PrusaSlicer, PLA, 0.4 nozzle, 0.2 layers (2026-12).
# - Vertical holes: a pin gauge (drill-bit shanks pushed through a 2 mm plate, holes in 0.1 steps) gave the
#   modelled hole each shank passes with zero clearance ("super tight"), 2026-12-11. Above 6 mm the slope of an
#   earlier caliper fit (printed = 1.016 * modelled - 0.67, 2026-12-09) continues from the 6 mm point; under 2 mm the
#   2-3 mm slope, unverified. A table entry is a ZERO-clearance fit: the design adds its clearance to the printed size.
# - Horizontal holes (3-12 mm, across and up-down) printed 0.45 under, +-0.1 (calipers, 2026-12-09).
# - Flat-sided openings: hex pockets 5.5 / 7.0 across flats printed 5.2 / 6.7 (calipers, 2026-12-09).
# - Bridged heights: a nut slot's height under a bridged roof, modelled 2.7, took only a 2.3 nut (2026-12-09); the
#   offset is set equal to the horizontal holes' 0.45, as the designs that passed used it.
# - Countersinks: a 5.5 countersunk head stood 0.5 proud in a 5.7 countersink and sat about 0.2 under in a 7.0 one
#   (2026-12-08): the cone prints about 1.1-1.2 small at the face; 1.1 from the fit that is used.
# The horizontal and flat values were read with calipers that read the vertical holes 0.1 small; they were not
# re-tested with pins. Reprint the gauges after a printer or major slicer change.
ANET_A8_PLA = Profile(
    "Anet A8, PrusaSlicer, PLA",
    hole_z_points=((2.0, 2.55), (3.0, 3.51), (4.0, 4.50), (5.0, 5.48), (6.0, 6.46)),
    hole_z_slope_above=1 / 1.016,
    hole_z_min=2.0,
    hole_h_offset=0.45,
    flat_offset=0.30,
    bridge_offset=0.45,
    countersink_offset=1.1,
    layer_height=0.2,
    first_layer_height=0.2,
    note="pin gauge (vertical holes, 2026-12-11), calipers (the rest, 2026-12-08..09); PLA, 0.2 layers",
)

# TODO: the Bambu X2D has no hole calibration yet. Print the pin hole gauge (vertical holes), a horizontal hole
# gauge and a hex pocket row, then fill this in. Until then it compensates nothing, like NOMINAL; its name says so.
BAMBU_X2D_UNCALIBRATED = Profile(
    "Bambu X2D (UNCALIBRATED: no compensation yet)",
    note="placeholder: no hole gauge printed yet; offsets are zero",
)

# ==============================================================================
# The current profile
# ==============================================================================

_current: Profile = NOMINAL


def current() -> Profile:
    """The profile features use now (NOMINAL unless a project set another)."""
    return _current


def set_profile(profile: Profile) -> Profile:
    """Make profile the current one for every feature built after this; returns the previous one."""
    global _current
    if not isinstance(profile, Profile):
        raise TypeError(f"set_profile: expected a Profile, got {type(profile).__name__}")
    previous, _current = _current, profile
    return previous


@contextmanager
def using(profile: Profile) -> Iterator[Profile]:
    """Use profile inside a with-block, then restore the previous one (also on an exception)."""
    previous = set_profile(profile)
    try:
        yield profile
    finally:
        set_profile(previous)
