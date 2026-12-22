"""3D-printing features for build123d: holes, screw seats, nut pockets and slots, print-pause inserts, crush ribs,
edge treatments. Each is named by how it lies in PRINT orientation, because a feature's printable shape depends on it.

Naming: `<feature>_<orientation>[_pause]`
- `_z`: axis vertical in print (round holes stay round; flat floors and ceilings are layers and bridges).
- `_h`: axis horizontal in print (round holes get a roof that prints without support).
- `_up` / `_down`: opens toward the top / toward the bed (a pocket on a top face, or on a bed-facing face whose
  ceiling has to be bridged); for edges: an edge of an upward / a downward-facing face.
- `_pause`: a closed pocket the item is dropped into at a print pause; the roof is bridged when printing resumes.

Frames (all in print orientation, +Z up, mm):
- Holes and crush-rib bores are centred on the origin, axis along Z (`_z`) or X (`_h`).
- Seats that open on a face (`counterbore_*`, `countersink_z`, `nut_pocket_*`): the face is the plane through the
  origin; the part's material lies on the negative side (`_up`: z < 0; `_h`: x < 0), except `_down`, whose material
  lies above the face. Cuts run 1 mm (`OVERSHOOT`) out past the face so they cut cleanly.
- Nut slots and `pause_pocket_h`: the origin is the inserted item's centre (on the screw's axis).
- Features that snap to the layer grid (`_down`, `_pause`) take an absolute height above the bed and return
  geometry at that height: place them with an XY move or a turn about Z only (`Feature.placed` checks it).
To aim a `_h` feature, turn it about Z; to put an `_up` feature on a side face, use the `_h` one instead.

Sizes are the sizes that should PRINT. The current tolerance profile (`b3dprint.tolerance`) turns them into
modelled sizes, by orientation; with the default profile, NOMINAL, nothing changes. Clearances are given as
printed and diametral (total across), unless a parameter says otherwise.

Each feature returns a `Feature`: `cut` (subtract it from the part), `hardware` (the item in place, for assemblies;
None when there is nothing to show), and for pause pockets `pause_z`.
"""
from __future__ import annotations

import warnings
from dataclasses import dataclass, replace
from math import cos, radians, sin, sqrt, tan
from collections.abc import Iterable
from typing import Literal

from build123d import (Align, Box, Circle, Cone, Cylinder, Edge, Face, Location, Part, Plane, Polygon, Pos,
                       Rectangle, RegularPolygon, Rot, extrude, loft)

from . import tolerance
from .hardware import Bearing, HexNut, Screw, SquareNut, Washer

# ==============================================================================
# Shared values and the result type
# ==============================================================================

OVERSHOOT = 1.0             # cuts that open on a face run this far out past it
EPS = 0.01                  # overlap between the solids of one cut, so they fuse without coplanar faces

# Fits (as printed, total across). Design values from tested parts, not universal truths: pass your own.
DROP_IN_CLEARANCE = 0.3     # a nut or washer dropped into its pocket by hand (between the 0.25 of a dropped-in M3
                            # hex nut and the 0.4 of a square-nut slot that worked)
HEIGHT_CLEARANCE = 0.2      # over an item in a closed pocket (one layer)
HOT_PRESS_CLEARANCE = -0.45  # a hex nut pressed in with a soldering iron: an M3 nut (5.5) in a pocket modelled 5.35
                            # pressed in flush and held (2026-12-08); that pocket printed about 5.05 (flat offset
                            # 0.3), so -0.45 as printed. Under the profile it was printed on it models 5.35 again.
HOT_PRESS_LEAD_IN = 0.4     # 45 deg lead-in at the mouth of a hot-pressed pocket (the same test)
HEAD_CLEARANCE = 0.4        # a screw head in its counterbore
HEAD_SINK = 0.2             # a head's top under the face, so nothing stands proud

Item = HexNut | SquareNut | Washer | Bearing


@dataclass(frozen=True)
class Feature:
    """A feature's geometry. cut: subtract from the part. hardware: the item in place, or None.
    pause_z: for a pause pocket, the top of the last layer printed before the pause (absolute, mm over the bed): the
    item goes in after that layer; set the pause in the slicer on the next layer, `pause_layer_z`.
    absolute_z: the geometry sits at its print height (snapped to the layer grid), so it may only move in XY."""

    cut: Part
    hardware: Part | None = None
    pause_z: float | None = None
    pause_layer_z: float | None = None
    absolute_z: bool = False

    def placed(self, location: Location) -> Feature:
        """The feature moved by location (cut and hardware together)."""
        if self.absolute_z:
            ox, oy, _ = location.orientation
            if abs(location.position.Z) > 1e-9 or abs(ox) % 360 > 1e-6 or abs(oy) % 360 > 1e-6:
                raise ValueError("this feature is snapped to the layer grid at its print height: move it in XY and "
                                 "turn it about Z only (build it at the height you need instead)")
        return replace(self, cut=location * self.cut,
                       hardware=None if self.hardware is None else location * self.hardware)


def _profile() -> tolerance.Profile:
    return tolerance.current()


# ==============================================================================
# Small geometry helpers
# ==============================================================================

def _prism_z(face: Face, z0: float, z1: float) -> Part:
    """A face drawn in the XY plane, extruded from z0 to z1."""
    return Pos(0, 0, z0) * extrude(face, z1 - z0)


def _ccw(points: list[tuple[float, float]]) -> Polygon:
    """A polygon wound anticlockwise, so its face's normal is +Z and it extrudes the right way."""
    area = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(points, points[1:] + points[:1], strict=True))
    return Polygon(*(points if area > 0 else points[::-1]), align=None)


def _along_x(solid: Part) -> Part:
    """A solid built along +Z turned so it runs along +X (local +X goes to -Z, Y stays)."""
    return Rot(0, 90, 0) * solid


def _box(x0, x1, y0, y1, z0, z1) -> Part:
    return Pos(x0, y0, z0) * Box(x1 - x0, y1 - y0, z1 - z0, align=(Align.MIN, Align.MIN, Align.MIN))


def _hole_h_solid(d_model: float, x0: float, x1: float, roof: str, slope: float, cap: float | None) -> Part:
    """A horizontal hole of modelled diameter d_model from x0 to x1 (axis = X axis), with its roof.

    The pointed roof: two straight slopes, `slope` degrees above horizontal, tangent to the circle and meeting over
    the axis at r / cos(slope). Every part of the hole's ceiling is then at least that steep. 45 is the classic
    teardrop; 30 (the default) is lower and meant for small holes, where the short roof prints anyway. `cap` cuts the roof flat
    at that height over the axis (a short bridge); roof="flat" caps it at r, so the hole is exactly d_model tall."""
    if roof not in ("round", "pointed", "flat"):
        raise ValueError(f"roof must be 'round', 'pointed' or 'flat', not {roof!r}")
    if not 0 < slope < 90:
        raise ValueError(f"slope {slope} must be between 0 and 90 degrees")
    r, length = d_model / 2, x1 - x0
    hole = Cylinder(r, length, align=(Align.CENTER, Align.CENTER, Align.MIN))
    if roof != "round":
        a = radians(slope)
        # in the section, x is the hole's y and y is up (the solid is turned onto X below)
        tip = _ccw([(r * sin(a), r * cos(a)), (0, r / cos(a)), (-r * sin(a), r * cos(a)), (0, 0)])
        hole = hole + extrude(Rot(0, 0, 90) * tip, length)
        top = r if roof == "flat" else cap
        if top is not None and top < r / cos(a):
            hole = hole & _box(-top, r + 1, -r - 1, r + 1, -1, length + 1)
    # built along Z with the roof toward -X; turning onto X takes -X to +Z (up)
    return Pos(x0, 0, 0) * _along_x(hole)


def _bridge_layers(plan: Face, z: float, hole_d_model: float, layer: float) -> Part:
    """Sacrificial bridge layers over a pocket's ceiling at height z, for a hole that continues upward.

    A slicer cannot bridge a ring around a hole: the hole's perimeter would be printed in the air. So the first
    layer over the pocket leaves only a strip as wide as the hole across the pocket (its material bridges from wall
    to wall beside the strip), the second only a square of the hole's size (its material bridges across the strip),
    and the round hole starts on top of that. The strip runs along Y, so a hex pocket's flats (facing +-Y) carry it."""
    footprint = _prism_z(plan, z - EPS, z + layer)
    strip = Box(hole_d_model, 1000, layer + EPS, align=(Align.CENTER, Align.CENTER, Align.MIN))
    square = Box(hole_d_model, hole_d_model, layer + EPS, align=(Align.CENTER, Align.CENTER, Align.MIN))
    return (footprint & Pos(0, 0, z - EPS) * strip) + Pos(0, 0, z + layer - EPS) * square


def _plan(item: Item, clearance: float, grow: float = 0.0) -> tuple[Face, float]:
    """The item's outline for a pocket with vertical walls (axis Z), compensated, and its width along Y.
    Hex: corners on +-X, flats facing +-Y. grow: added to the size after compensation (lead-ins)."""
    p = _profile()
    if isinstance(item, HexNut):
        af = p.flat(item.af + clearance) + grow
        return RegularPolygon(af / 2, 6, major_radius=False), af
    if isinstance(item, SquareNut):
        s = p.flat(item.side + clearance) + grow
        return Rectangle(s, s), s
    d = p.hole_z(item.od + clearance) + grow
    return Circle(d / 2), d


def _lead_in(item: Item, clearance: float, lead: float, z_face: float, inward: float) -> Part:
    """A 45 deg lead-in at a pocket's mouth on the face z_face: the outline opened by lead per side at the face,
    narrowing to the pocket over lead; inward is -1 (material below the face) or +1 (above)."""
    outer, _ = _plan(item, clearance, 2 * (lead + OVERSHOOT))
    inner, _ = _plan(item, clearance)
    return loft([Pos(0, 0, z_face - inward * OVERSHOOT) * outer, Pos(0, 0, z_face + inward * lead) * inner])


def _check_screw(screw: Screw, head: str) -> None:
    if (screw.head == "countersunk") != (head == "countersunk"):
        raise ValueError(f"{screw.name}: a {screw.head} head does not go in a {head} seat")


# ==============================================================================
# Holes
# ==============================================================================

def hole_z(d: float, length: float) -> Feature:
    """A round hole with a vertical axis, d as printed, centred on the origin."""
    return Feature(Cylinder(_profile().hole_z(d) / 2, length))


def hole_h(d: float, length: float, roof: Literal["round", "pointed", "flat"] = "pointed", slope: float = 30.0,
           cap: float | None = None) -> Feature:
    """A round hole with a horizontal axis along X, d as printed, centred on the origin.

    roof: "pointed" (two slopes tangent to the circle, `slope` degrees above horizontal), "flat" (the pointed roof
    cut flat at the circle's top: a short bridge, the hole no taller than d), or "round" (a plain circle: fine for
    small holes whose top need not be exact). cap: cut the pointed roof flat at this height over the axis (e.g. at a
    slot's ceiling it opens into)."""
    return Feature(_hole_h_solid(_profile().hole_h(d), -length / 2, length / 2, roof, slope, cap))


# ==============================================================================
# Screw seats
# ==============================================================================

def counterbore_up(screw: Screw, length: float, head_clearance: float = HEAD_CLEARANCE, sink: float = HEAD_SINK,
                   screw_length: float | None = None) -> Feature:
    """A cap or button screw from a top face downward: the head's counterbore (its top `sink` under the face) and
    the clearance hole, `length` deep from the face (z = 0). screw_length: show the screw as hardware."""
    _check_screw(screw, "cap")
    p = _profile()
    floor = -(screw.head_h + sink)
    head = _prism_z(Circle(p.hole_z(screw.head_d + head_clearance) / 2), floor, OVERSHOOT)
    hole = _prism_z(Circle(p.hole_z(screw.clearance) / 2), -length, floor + EPS)
    hw = None if screw_length is None else Pos(0, 0, floor) * screw.solid(screw_length)
    return Feature(head + hole, hw)


def counterbore_down(screw: Screw, length: float, head_clearance: float = HEAD_CLEARANCE, sink: float = HEAD_SINK,
                     face_z: float = 0.0, screw_length: float | None = None) -> Feature:
    """A cap or button screw from a bed-facing face upward (face_z: the face's height, 0 = the bed). The
    counterbore's ceiling is snapped up to the layer grid and carries two sacrificial bridge layers, so the hole
    above it prints without support. Absolute heights: move it in XY only."""
    _check_screw(screw, "cap")
    p = _profile()
    ceiling = p.snap_up(face_z + screw.head_h + sink)
    head_plan = Circle(p.hole_z(screw.head_d + head_clearance) / 2)
    hole_d = p.hole_z(screw.clearance)
    cut = (_prism_z(head_plan, face_z - OVERSHOOT, ceiling)
           + _bridge_layers(head_plan, ceiling, hole_d, p.layer_height)
           + _prism_z(Circle(hole_d / 2), ceiling + 2 * p.layer_height - EPS, face_z + length))
    hw = None if screw_length is None else Pos(0, 0, ceiling) * Rot(180, 0, 0) * screw.solid(screw_length)
    return Feature(cut, hw, absolute_z=True)


def counterbore_h(screw: Screw, length: float, head_clearance: float = HEAD_CLEARANCE, sink: float = HEAD_SINK,
                  roof: Literal["round", "pointed", "flat"] = "pointed", slope: float = 30.0,
                  screw_length: float | None = None) -> Feature:
    """A cap or button screw lying horizontal, from a side face (x = 0) along -X: counterbore and clearance hole,
    both with `roof` (see hole_h)."""
    _check_screw(screw, "cap")
    p = _profile()
    floor = -(screw.head_h + sink)
    cut = (_hole_h_solid(p.hole_h(screw.head_d + head_clearance), floor, OVERSHOOT, roof, slope, None)
           + _hole_h_solid(p.hole_h(screw.clearance), -length, floor + EPS, roof, slope, None))
    hw = None if screw_length is None else Pos(floor, 0, 0) * _along_x(screw.solid(screw_length))
    return Feature(cut, hw)


def countersink_z(screw: Screw, length: float, sink: float = HEAD_SINK, screw_length: float | None = None) -> Feature:
    """A 90 deg countersunk screw from a top face (z = 0) downward: the cone (the head's top `sink` under the face,
    as printed) and the clearance hole, `length` deep. The cone's 45 deg walls also print facing down: for a
    countersink on the bed face, turn it over (Rot(180, 0, 0))."""
    _check_screw(screw, "countersunk")
    p = _profile()
    d_face = p.countersink(screw.head_d + 2 * sink)
    d_hole = p.hole_z(screw.clearance)
    cone_h = (d_face - d_hole) / 2
    cut = (_prism_z(Circle(d_face / 2), -EPS, OVERSHOOT)
           + Pos(0, 0, -cone_h) * Cone(d_hole / 2, d_face / 2, cone_h, align=(Align.CENTER, Align.CENTER, Align.MIN))
           + _prism_z(Circle(d_hole / 2), -length, -cone_h + EPS))
    hw = None if screw_length is None else Pos(0, 0, -sink) * screw.solid(screw_length)
    return Feature(cut, hw)


# ==============================================================================
# Nut pockets: the nut goes in along its own axis
# ==============================================================================

def nut_pocket_z_up(nut: HexNut | SquareNut, depth: float | None = None, clearance: float = DROP_IN_CLEARANCE,
                    lead_in: float = 0.0) -> Feature:
    """A nut pocket in a top face (z = 0), the nut's axis vertical, `depth` deep (default: the nut + 0.1).
    Dropped in after printing, or hot-pressed: clearance=HOT_PRESS_CLEARANCE, lead_in=HOT_PRESS_LEAD_IN.
    The screw's hole is not included (add hole_z)."""
    depth = nut.thickness + 0.1 if depth is None else depth
    plan, _ = _plan(nut, clearance)
    cut = _prism_z(plan, -depth, OVERSHOOT)
    if lead_in > 0:
        cut = cut + _lead_in(nut, clearance, lead_in, 0.0, -1)
    return Feature(cut, Pos(0, 0, -depth + nut.thickness / 2) * nut.solid())


def nut_pocket_z_down(nut: HexNut | SquareNut, depth: float | None = None, clearance: float = DROP_IN_CLEARANCE,
                      lead_in: float = 0.0, face_z: float = 0.0, hole_d: float | None = None) -> Feature:
    """A nut pocket in a bed-facing face (face_z, 0 = the bed), the nut pushed in from below. Its ceiling is a
    bridge: it is raised by the profile's bridge offset and snapped up to the layer grid. hole_d: the screw's hole
    (as printed) that continues above, for two sacrificial bridge layers (add the hole itself with hole_z).
    Absolute heights: move it in XY only."""
    p = _profile()
    depth = nut.thickness + 0.1 if depth is None else depth
    ceiling = p.snap_up(face_z + p.bridged(depth))
    plan, _ = _plan(nut, clearance)
    cut = _prism_z(plan, face_z - OVERSHOOT, ceiling)
    if lead_in > 0:
        cut = cut + _lead_in(nut, clearance, lead_in, face_z, +1)
    if hole_d is not None:
        cut = cut + _bridge_layers(plan, ceiling, p.hole_z(hole_d), p.layer_height)
    return Feature(cut, Pos(0, 0, face_z + depth - nut.thickness / 2) * nut.solid(), absolute_z=True)


def nut_pocket_h(nut: HexNut | SquareNut, depth: float | None = None, clearance: float = DROP_IN_CLEARANCE,
                 lead_in: float = 0.0) -> Feature:
    """A nut pocket in a side face (x = 0), the nut's axis horizontal along X, pushed in along -X, `depth` deep.
    A hex nut stands with flats top and bottom (the top flat is a short bridge) and is compensated as a horizontal
    hole; a square nut's width as flat walls, its height as a bridged one."""
    p = _profile()
    depth = nut.thickness + 0.1 if depth is None else depth
    if isinstance(nut, HexNut):
        size = p.hole_h(nut.af + clearance)
        section = lambda grow: RegularPolygon((size + grow) / 2, 6, major_radius=False)
    else:
        w, h = p.flat(nut.side + clearance), p.bridged(nut.side + clearance)
        section = lambda grow: Rectangle(w + grow, h + grow)
    cut = _prism_z(section(0), -depth, OVERSHOOT)
    if lead_in > 0:
        cut = cut + loft([Pos(0, 0, OVERSHOOT) * section(2 * (lead_in + OVERSHOOT)), Pos(0, 0, -lead_in) * section(0)])
    hw = Pos(0, 0, -depth + nut.thickness / 2) * nut.solid()
    # built along Z with corners on +-X; turn the corners onto Y, then the axis onto X (z < 0 -> x < 0)
    turn = Rot(0, 90, 0) * Rot(0, 0, 90)
    return Feature(turn * cut, turn * hw)


# ==============================================================================
# Nut slots: the nut slides in across its axis
# ==============================================================================

def nut_slot_z(nut: HexNut | SquareNut, length: float, clearance: float = DROP_IN_CLEARANCE,
               height_clearance: float = HEIGHT_CLEARANCE) -> Feature:
    """A nut lying flat (axis vertical, centred on the origin) that slides in along +X through a slot to x = length
    (reach the side face and add OVERSHOOT). A hex nut's flats face +-Y, so it slides. The slot's ceiling is a
    bridge: its height is compensated as bridged. The screw's hole is not included."""
    p = _profile()
    plan, width = _plan(nut, clearance)
    z0 = -nut.thickness / 2
    z1 = z0 + p.bridged(nut.thickness + height_clearance)
    cut = _prism_z(plan, z0, z1) + _box(0, length, -width / 2, width / 2, z0, z1)
    return Feature(cut, nut.solid())


def _standing(item: Item, clearance: float, top: float) -> tuple[Part, Part]:
    """The pocket of an item standing on edge (axis along X, centred on the origin), with vertical walls up to z =
    top, and the item in place. Hex: a corner down, so its two lower flats make a V floor that centres it and its
    sides are vertical; square: on a flat face; round: in a half-round floor. Widths are compensated as flat walls
    (the round floor as a horizontal hole); the item rests on the floor, so the floor stays at the item's bottom."""
    p = _profile()
    length = p.flat(item.thickness + clearance)
    # the section is drawn with x = up and y = across; _standing_turn puts x onto +Z and the extrusion onto X
    if isinstance(item, HexNut):
        width = p.flat(item.af + clearance)
        centre = -item.af / sqrt(3) + width / sqrt(3)    # the pocket's hex rests on the nut's lowest corner
        floor = [Pos(centre, 0) * RegularPolygon(width / 2, 6, major_radius=False)]
    elif isinstance(item, SquareNut):
        width = p.flat(item.side + clearance)
        centre, floor = -item.side / 2, []
    else:
        width = p.hole_h(item.od + clearance)
        centre = -item.od / 2 + width / 2
        floor = [Pos(centre, 0) * Circle(width / 2)]
    walls = Pos(centre, 0) * Rectangle(top - centre, width, align=(Align.MIN, Align.CENTER))
    pocket = Pos(0, 0, -length / 2) * extrude(walls, length)
    for f in floor:
        pocket = pocket + Pos(0, 0, -length / 2) * extrude(f, length)
    # a floor shape grown by compensation may reach over the top: the top is flat (the roof, or the open face)
    big = length + width + abs(top) + abs(centre) + 10
    pocket = (_standing_turn * pocket) & _box(-big, big, -big, big, -big, top)
    return pocket, _standing_turn * item.solid()


# Section x -> +Z, extrusion z -> -X, y stays; a hex nut's corners (on its X axis) go up and down.
_standing_turn = Rot(0, -90, 0)


def nut_slot_h(nut: HexNut | SquareNut, length: float, clearance: float = DROP_IN_CLEARANCE) -> Feature:
    """A nut standing on edge (axis horizontal along X, centred on the origin), dropped into a slot open upward to
    z = length (reach the top face and add OVERSHOOT). A hex nut stands on a corner in a V floor with vertical sides.
    For a slot open downward, turn it over (Rot(180, 0, 0)): the end becomes a short flat bridge (square nut) or the
    hex's 30 deg flats. The screw's hole is not included (add hole_h)."""
    pocket, item = _standing(nut, clearance, length)
    return Feature(pocket, item)


# ==============================================================================
# Print-pause inserts: closed pockets, the item dropped in at a pause
# ==============================================================================

def _top_over_axis(item: Item) -> float:
    if isinstance(item, HexNut):
        return item.af / sqrt(3)
    if isinstance(item, SquareNut):
        return item.side / 2
    return item.od / 2


def pause_pocket_h(item: Item, axis_z: float, clearance: float = DROP_IN_CLEARANCE,
                   height_clearance: float = HEIGHT_CLEARANCE) -> Feature:
    """A closed pocket for an item standing on edge, its axis horizontal along X at height axis_z over the bed,
    dropped in from above at a print pause; the flat roof is bridged when printing resumes.

    A hex nut stands on a corner (its two lower flats are the pocket's V floor, its sides vertical); a square nut
    on a face; a washer, magnet or bearing in a half-round floor. The roof is the item's top + height_clearance,
    snapped up to the layer grid; pause_z is that height. Geometry at its print height: move it in XY only.
    The screw's hole is not included (add hole_h on the same axis)."""
    p = _profile()
    roof = p.snap_up(axis_z + _top_over_axis(item) + height_clearance)
    pocket, solid = _standing(item, clearance, roof - axis_z)
    up = Pos(0, 0, axis_z)
    return Feature(up * pocket, up * solid, pause_z=roof, pause_layer_z=roof + p.layer_height, absolute_z=True)


def pause_pocket_z(item: Item, center_z: float, clearance: float = DROP_IN_CLEARANCE,
                   height_clearance: float = HEIGHT_CLEARANCE, hole_d: float | None = None) -> Feature:
    """A closed pocket for an item lying flat (axis vertical), its centre at height center_z over the bed, dropped
    in at a print pause; the flat roof is bridged when printing resumes. Hex and square nuts, washers, magnets.

    The roof is the item's top + height_clearance, snapped up to the layer grid; pause_z is that height.
    height_clearance must be at least half a layer: the slicer may round the floor up by that much. hole_d: the
    screw's hole (as printed) that continues above the roof, for two sacrificial bridge layers (add the hole with
    hole_z; it may run through them). Geometry at its print height: move it in XY only."""
    p = _profile()
    if height_clearance < p.layer_height / 2 - 1e-9:
        raise ValueError(f"height_clearance {height_clearance} is under half a layer ({p.layer_height / 2})")
    floor = center_z - item.thickness / 2
    roof = p.snap_up(floor + item.thickness + height_clearance)
    plan, _ = _plan(item, clearance)
    cut = _prism_z(plan, floor, roof)
    if hole_d is not None:
        cut = cut + _bridge_layers(plan, roof, p.hole_z(hole_d), p.layer_height)
    return Feature(cut, Pos(0, 0, center_z) * item.solid(), pause_z=roof, pause_layer_z=roof + p.layer_height,
                   absolute_z=True)


# ==============================================================================
# Crush ribs
# ==============================================================================

def crush_rib_bore_z(part_d: float, length: float, clearance: float = 0.1, interference: float = 0.25,
                     ribs: int = 3, rib_width: float = 1.2) -> Feature:
    """A vertical bore for a press fit on crush ribs, centred on the origin. The bore clears the part by
    `clearance` per side, so only the ribs touch; the ribs reach `interference` per side into the part, with 45 deg
    lead-ins at both ends. Keep the rib height (clearance + interference) the same across a design and set each fit
    through the bore. The whole section is compensated by the profile's vertical-hole offset at part_d."""
    p = _profile()
    grow = (p.hole_z(part_d) - part_d) / 2
    r_bore = part_d / 2 + clearance + grow
    r_tip = part_d / 2 - interference + grow
    h = r_bore - r_tip
    z0, z1 = -length / 2, length / 2
    if length < 2 * h + 0.5:
        raise ValueError(f"crush ribs: bore {length} too short for {h:.2f} mm lead-ins")
    section = _ccw([(r_bore + 0.5, z0), (r_bore, z0), (r_tip, z0 + h), (r_tip, z1 - h), (r_bore, z1),
                    (r_bore + 0.5, z1)])
    rib = extrude(Plane.XZ * section, rib_width / 2, both=True)
    cut = Cylinder(r_bore, length)
    for k in range(ribs):
        cut = cut - Rot(0, 0, 360 * k / ribs) * rib
    return Feature(cut)


# ==============================================================================
# Edges
# ==============================================================================

def _faces_of(part: Part, edge: Edge) -> list[Face]:
    return [f for f in part.faces() if any(edge.is_same(e) for e in f.edges())]


def _normal_z(face: Face, edge: Edge) -> float:
    return face.normal_at(edge.center()).Z


def _retry(op, size: float, what: str, part: Part) -> Part:
    """op(size), retrying at 70 % of the size down to 30 % if OCCT refuses; warns about what it had to do, and
    returns the part unchanged (with a warning) if nothing works. Never fails silently."""
    s = size
    while s >= 0.3 * size - 1e-9:
        try:
            out = op(s)
        except Exception:
            s *= 0.7
            continue
        if s < size:
            warnings.warn(f"{what} {size} refused; used {s:.2f}", stacklevel=3)
        return out
    warnings.warn(f"{what} {size} failed down to {0.3 * size:.2f}; skipped", stacklevel=3)
    return part


def _check_up(part: Part, edges: list[Edge], name: str) -> None:
    for e in edges:
        if any(_normal_z(f, e) < -0.01 for f in _faces_of(part, e)):
            raise ValueError(f"{name}: an edge at {tuple(round(v, 2) for v in e.center())} borders a downward face; "
                             "use edge_chamfer_down or edge_round_down")


def edge_fillet_up(part: Part, edges: Iterable[Edge], r: float) -> Part:
    """Round edges of upward-facing or vertical faces (top edges): any round prints there."""
    edges = list(edges)
    _check_up(part, edges, "edge_fillet_up")
    return _retry(lambda s: part.fillet(s, edges), r, "edge_fillet_up r", part)


def edge_chamfer_up(part: Part, edges: Iterable[Edge], size: float) -> Part:
    """A 45 deg chamfer on edges of upward-facing or vertical faces (top edges)."""
    edges = list(edges)
    _check_up(part, edges, "edge_chamfer_up")
    return _retry(lambda s: part.chamfer(s, None, edges), size, "edge_chamfer_up", part)


def _bottom_face(part: Part, edge: Edge, name: str) -> Face:
    """The horizontal downward face an edge borders; the other face must be vertical at the edge."""
    faces = _faces_of(part, edge)
    bottom = [f for f in faces if _normal_z(f, edge) < -0.999]
    walls = [f for f in faces if abs(_normal_z(f, edge)) < 0.001]
    if len(bottom) != 1 or len(walls) != 1:
        raise ValueError(f"{name}: the edge at {tuple(round(v, 2) for v in edge.center())} is not between a "
                         "horizontal downward face and a vertical wall")
    return bottom[0]


def _chamfer_down(part: Part, edges: list[Edge], width: float, height: float, name: str) -> Part:
    """Asymmetric chamfers: `width` along each edge's bottom face, `height` up its wall. Edges of several bottom
    faces are chamfered one face at a time (the later ones found again by their centres)."""
    pending = [(e.center(), _bottom_face(part, e, name).center()) for e in edges]
    while pending:
        _, face_centre = pending[0]
        bottom = min(part.faces(), key=lambda f: (f.center() - face_centre).length)
        group = []
        for centre, fc in pending:
            if (fc - face_centre).length < 1e-6:
                group.append(min(part.edges(), key=lambda e: (e.center() - centre).length))
        pending = [(c, fc) for c, fc in pending if (fc - face_centre).length >= 1e-6]
        part = part.chamfer(width, height, group, face=bottom)
    return part


def edge_chamfer_down(part: Part, edges: Iterable[Edge], size: float, slope: float = 45.0) -> Part:
    """The supportless edge on a downward-facing face (the bed face, or an overhang's underside): a chamfer rising
    at `slope` degrees above horizontal, `size` wide along the bottom face (size * tan(slope) up the wall). Each edge
    must lie between a horizontal downward face and a vertical wall."""
    edges = list(edges)
    return _chamfer_down(part, edges, size, size * tan(radians(slope)), "edge_chamfer_down")


def edge_round_down(part: Part, edges: Iterable[Edge], r: float, slope: float = 45.0) -> Part:
    """A round on a downward-facing edge that prints without support: the wall turns in a round of radius r, and
    where that round would get flatter than `slope` degrees, a straight chamfer at `slope` carries on tangent to it
    down to the bottom face (a fillet + chamfer, the edge's teardrop). Each edge must lie between a horizontal
    downward face and a vertical wall."""
    edges = list(edges)
    a = radians(slope)
    # In the edge's section (wall at x = 0, material at x < 0, bottom face at z = 0) the round's centre is at
    # (-r, r). The chamfer touches it where its normal tilts by `slope` from horizontal, at
    # (-r (1 - sin a), r (1 - cos a)), and runs on down at `slope` to the bottom face; extended up, it meets the wall
    # at `height`. Chamfering those legs first and then rounding the chamfer's top edge with r gives the same curve.
    width = r * (1 - sin(a)) + r * (1 - cos(a)) * cos(a) / sin(a)
    height = width * tan(a)
    bottoms = [_bottom_face(part, e, "edge_round_down").center().Z for e in edges]
    part = _chamfer_down(part, edges, width, height, "edge_round_down")
    # the chamfers' top edges: horizontal, `height` over their bottom face, on a face sloping at `slope`
    tops = []
    for z in sorted(set(round(b, 6) for b in bottoms)):
        for f in part.faces():
            if abs(f.normal_at(f.center()).Z + cos(a)) > 1e-4:
                continue
            for e in f.edges():
                bb = e.bounding_box()
                if abs(bb.min.Z - (z + height)) < 1e-4 and abs(bb.max.Z - (z + height)) < 1e-4:
                    if not any(e.is_same(t) for t in tops):
                        tops.append(e)
    if not tops:
        warnings.warn("edge_round_down: found no chamfer edge to round; left as a chamfer", stacklevel=2)
        return part
    return _retry(lambda s: part.fillet(s, tops), r, "edge_round_down r", part)
