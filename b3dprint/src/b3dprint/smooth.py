"""Smooth edge rounding: the bend builds up gradually instead of starting at once, so light flows over the edge
without the line a fillet shows where its arc meets the flat.

    from b3dprint.smooth import edge_smooth
    box = Box(60, 40, 20)
    body = edge_smooth(box, box.edges().filter_by(Axis.Z), joint=12)   # the upright edges first
    body = edge_smooth(body, body.faces().sort_by(Axis.Z)[-1].outer_wire().edges(), joint=4)   # then the rim

A fillet is a circular arc: its curvature jumps from 0 to 1/r at the seam. This profile is a quartic Bezier whose
curvature is 0 at both seams and peaks in the middle (the "smooth" rounding of BOSL2, BSD-2-Clause, rebuilt here as
exact B-rep; https://github.com/BelfrySCAD/BOSL2/wiki/rounding.scad).

For looks, not for print orientation: like any round, it overhangs along a bed-facing edge, where `edge_round_down`
in `b3dprint.features` is the printable one.
"""
from __future__ import annotations

from collections.abc import Iterable
from math import inf
from typing import NamedTuple

from build123d import Bezier, Edge, Face, GeomType, Line, Part, Vector, Wire, extrude, sweep

from .features import _faces_of

SAMPLES = 24                # points per edge at which a rim's walls and radius are checked
PARALLEL = 1e-3             # sine of the angle below which two directions count as the same (0.06 deg)
TOUCH = 1e-5                # mm, points closer than this are the same
JUST_INSIDE = 0.999         # share of the joint at which its end is probed, so that roundings may meet exactly
PROBE = 1e-2                # mm, step taken off an edge to see on which side of it a face lies


def edge_smooth(part: Part, edges: Iterable[Edge], joint: float, k: float = 0.5) -> Part:
    """Round convex edges with a curvature-continuous profile.

    joint: how far the rounding reaches along each face from the edge, mm. With the default k it takes off as much of
    a square corner as a fillet of radius 0.64 * joint. k: 0 to 1, how evenly the bend is spread; large is rounder,
    near a fillet, small stays flat for longer and turns more sharply in the middle.

    edges, in one call, either or both of:
    - straight edges between two flat faces, at any angle, whose ends meet square faces;
    - whole rims: closed loops without sharp corners round a flat face with upright walls (a disc, a bore, a box
      whose upright edges are rounded already).
    The faces must be clear of holes where the rounding ends.
    Edges that share a corner can't be done together: round the upright ones first, then the rim that results.
    A rim's joint must stay below the radius of its tightest corner, which for a square corner rounded here is 0.47
    times that corner's joint (k = 0.5): upright edges with joint 12 allow a rim of up to 5.6.
    Near that limit the corners of the flat inside come almost to a point; half of it keeps them soft.

    Raises ValueError for edges it can't round, rather than returning the part with less rounding than asked."""
    if joint <= 0 or not 0 < k < 1:
        raise ValueError(f"edge_smooth: joint must be positive and k between 0 and 1, got joint={joint}, k={k}")
    edges = list(edges)
    if not edges:
        raise ValueError("edge_smooth: no edges given")

    # Every mask is made from the untouched part, so that the order of the edges doesn't matter.
    cuts = []
    for chain in Wire.combine(edges):
        if chain.is_closed:
            cuts.append(_rim_cut(part, chain, joint, k))
        elif len(chain.edges()) == 1:
            cuts.append(_straight_cut(part, chain.edges()[0], joint, k))
        else:
            # TODO: open chains of tangent edges (a rim that runs into a wall).
            raise ValueError("edge_smooth: the edges share a corner; round the upright ones first, then the rim")

    # A rounding must end on the face it started from, clear of the other roundings. OCCT cuts either way, and the
    # ridge that two overlapping ones leave is too slight to see in the volume.
    for cut in cuts:
        for face, end in cut.ends:
            if face.distance_to(end) > TOUCH:
                raise ValueError(f"edge_smooth: joint={joint} doesn't fit: the rounding runs off a face")
            if any(other.mask.distance_to(end) < TOUCH for other in cuts if other is not cut):
                raise ValueError(f"edge_smooth: joint={joint} doesn't fit: two roundings overlap")

    out = part
    for cut in cuts:
        before = out.volume
        out = out - cut.mask
        # OCCT can skip a cut without an error. (Not compared exactly: the mask of a rim is good to 0.5 % at worst.)
        if not out.is_valid or not 0.5 < (before - out.volume) / cut.mask.volume < 1.5:
            raise ValueError(f"edge_smooth: the cut failed for joint={joint}, k={k}; try slightly different values")
    return out


# ==============================================================================
# The profile and the solids it cuts away
# ==============================================================================

class _Cut(NamedTuple):
    mask: Part                              # the solid to take off
    ends: list[tuple[Face, Vector]]         # points just inside the rounding's end lines, each with its face


def _section(corner: Vector, a: Vector, b: Vector, joint: float, k: float) -> Face:
    """What the rounding takes off, in cross-section: from the corner along both faces (unit directions a and b) to
    the curve. Its straight sides lie exactly in the faces; a mask overlapping them would leave the boolean to find
    where a curve that barely leaves the plane crosses it, which has no sharp answer."""
    points = [corner + a * joint, corner + a * (k * joint), corner, corner + b * (k * joint), corner + b * joint]
    return Face(Wire([Bezier(*points), Line(points[-1], corner), Line(corner, points[0])]))


def _straight_cut(part: Part, edge: Edge, joint: float, k: float) -> _Cut:
    faces = _faces_of(part, edge)
    if edge.geom_type != GeomType.LINE or len(faces) != 2 or any(f.geom_type != GeomType.PLANE for f in faces):
        raise ValueError("edge_smooth: a single edge must be straight, between two flat faces of this part")
    along, middle = edge % 0.5, edge @ 0.5
    a, b = (_into(face, along, middle) for face in faces)
    if faces[0].normal_at(middle).dot(b) >= 0:
        raise ValueError("edge_smooth: the edge is an inside corner; only outside edges can be rounded")

    # A slanted end face would need the mask cut to it; a square one needs nothing.
    for end in (edge @ 0, edge @ 1):
        for face in part.faces():
            if face not in faces and face.distance_to(end) < TOUCH and _apart(face.normal_at(end), along):
                raise ValueError("edge_smooth: the edge ends at a face that isn't square to it")
    mask = extrude(_section(edge @ 0, a, b, joint, k), edge.length, dir=along)
    return _Cut(mask, [(face, edge @ u + into * (joint * JUST_INSIDE))
                       for face, into in zip(faces, (a, b)) for u in (0.01, 0.25, 0.5, 0.75, 0.99)])


def _rim_cut(part: Part, rim: Wire, joint: float, k: float) -> _Cut:
    edges = rim.edges()
    shared = [f for f in _faces_of(part, edges[0]) if f.geom_type == GeomType.PLANE
              and all(any(f == g for g in _faces_of(part, e)) for e in edges)]
    if len(shared) != 1:
        raise ValueError("edge_smooth: a closed loop of edges must go round one flat face of this part "
                         "(edges of an equal part built separately don't count)")
    top, = shared
    normal = top.normal_at(edges[0] @ 0.5)

    tightest, ends = inf, []
    for edge in edges:
        wall = next(f for f in _faces_of(part, edge) if f != top)
        side = 1 if normal.cross(edge % 0.5).dot(_into(top, edge % 0.5, edge @ 0.5)) > 0 else -1
        for u in (i / SAMPLES for i in range(SAMPLES + 1)):
            at, along = edge @ u, edge % u
            inward, out = normal.cross(along) * side, wall.normal_at(edge @ u)
            # TODO: walls that lean (a cone's rim), with the profile along the wall instead of straight down.
            if abs(out.dot(normal)) > PARALLEL:
                raise ValueError("edge_smooth: the walls at a rim must be square to its face")
            if out.dot(inward) >= 0:
                raise ValueError("edge_smooth: the rim is an inside corner; only outside edges can be rounded")
            speed, turn = edge.derivative_at(u, 1), edge.derivative_at(u, 2)
            bend = (turn - along * turn.dot(along)).dot(inward) / speed.length ** 2
            if bend > 0:
                tightest = min(tightest, 1 / bend)
            ends += [(top, at + inward * (joint * JUST_INSIDE)), (wall, at - normal * (joint * JUST_INSIDE))]
        for end in (0, 1):
            for other in edges:
                for start in (0, 1):
                    if other != edge and ((other @ start) - (edge @ end)).length < TOUCH \
                            and _apart(other % start, edge % end):
                        raise ValueError("edge_smooth: the rim has sharp corners; round the upright edges first")

    # Where a rim curves round its face, the inner side of the mask runs on a radius smaller by the joint. Past zero it
    # folds over itself, and OCCT then cuts nothing at all, without an error.
    if joint >= tightest:
        raise ValueError(f"edge_smooth: joint={joint} is too large for this rim, whose tightest corner has a radius of "
                         f"{tightest:.2f} mm; use less, or round the upright edges with a larger joint or k first")
    start = rim @ 0
    # Without sweep's `normal=`: on a flat rim it gives an empty solid (build123d 0.14).
    return _Cut(sweep(_section(start, _into(top, rim % 0, start), -normal, joint, k), path=rim), ends)


def _into(face: Face, along: Vector, at: Vector) -> Vector:
    """The unit direction in a flat face, square to its edge at that point, that leads into the face."""
    side = face.normal_at(at).cross(along).normalized()
    return side if face.distance_to(at + side * PROBE) < face.distance_to(at - side * PROBE) else -side


def _apart(a: Vector, b: Vector) -> bool:
    """Whether two unit directions are neither the same nor opposite."""
    return a.cross(b).length > PARALLEL
