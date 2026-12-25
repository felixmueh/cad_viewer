"""Smooth edge rounding: that it is curvature-continuous, takes off what it should, and refuses what it can't do."""
from math import sqrt

import pytest
from build123d import Axis, Box, Cone, Cylinder, GeomType, Part, Plane, Polygon, Pos, Rot, extrude

from b3dprint.smooth import edge_smooth


def corner_area(joint: float, k: float = 0.5, steps: int = 4000) -> float:
    """Cross-section a rounding takes off a square corner, integrated from the Bezier's formula."""
    def point(u):
        a = (1 - u) ** 4 + 4 * k * u * (1 - u) ** 3
        b = u ** 4 + 4 * k * u ** 3 * (1 - u)
        return a * joint, b * joint
    points = [point(i / steps) for i in range(steps + 1)]
    return sum((x0 - x1) * (y0 + y1) / 2 for (x0, y0), (x1, y1) in zip(points, points[1:]))


def upright(part: Part):
    return part.edges().filter_by(Axis.Z)


def rim(part: Part, end: int = -1):
    return part.faces().sort_by(Axis.Z)[end].outer_wire().edges()


def valid_single(part: Part) -> bool:
    return part.is_valid and len(part.solids()) == 1


# ==============================================================================
# Straight edges
# ==============================================================================

@pytest.mark.parametrize("k", [0.3, 0.5, 0.8])
def test_upright_edges_take_off_the_profile_and_nothing_else(k):
    box = Box(40, 30, 20)
    part = edge_smooth(box, upright(box), 8, k=k)
    assert valid_single(part) and len(part.faces()) == 10
    assert box.volume - part.volume == pytest.approx(4 * 20 * corner_area(8, k), rel=1e-5)
    assert tuple(part.bounding_box().size) == pytest.approx((40, 30, 20))


def test_curvature_starts_at_zero_and_peaks_in_the_middle():
    box = Box(40, 30, 20)
    part = edge_smooth(box, upright(box), 8)
    curve = next(e for e in rim(part) if e.geom_type != GeomType.LINE)

    def curvature(u):
        first, second = curve.derivative_at(u, 1), curve.derivative_at(u, 2)
        return first.cross(second).length / first.length ** 3
    assert curvature(0) == pytest.approx(0, abs=1e-6) and curvature(1) == pytest.approx(0, abs=1e-6)
    assert curvature(0.02) < 0.1 * curvature(0.5)
    assert curvature(0.5) == max(curvature(i / 50) for i in range(51))
    assert 1 / curvature(0.5) == pytest.approx(0.471 * 8, rel=0.01)       # the rim limit the docstring gives


def test_default_cuts_a_corner_like_the_fillet_the_docstring_names():
    box = Box(40, 40, 20)
    part = edge_smooth(box, upright(box), 10)
    reach = max(sqrt(2) / 2 * (v.X + v.Y) for v in [e @ 0.5 for e in rim(part)])
    assert (20 * sqrt(2) - reach) / (sqrt(2) - 1) == pytest.approx(6.4, abs=0.05)


def test_edges_at_other_angles_and_in_any_direction():
    wedge = extrude(Polygon((0, 0), (30, 0), (0, 20), align=None), 15)
    part = edge_smooth(wedge, upright(wedge), 3)
    assert valid_single(part) and len(part.faces()) == 8
    turned = Rot(20, 35, 50) * wedge
    same = edge_smooth(turned, [e for e in turned.edges() if e.length == pytest.approx(15)], 3)
    assert same.volume == pytest.approx(part.volume, rel=1e-6)


# ==============================================================================
# Rims
# ==============================================================================

def test_a_box_all_round():
    box = Box(60, 40, 20)
    body = edge_smooth(box, upright(box), 12)
    part = edge_smooth(body, [*rim(body), *rim(body, 0)], 4)
    assert valid_single(part)
    assert tuple(part.bounding_box().size) == pytest.approx((60, 40, 20), abs=1e-4)
    # each rim takes off a little less than its length times the profile, as the profile lies inside the rim
    length = sum(e.length for e in rim(body))
    assert 0.9 < (body.volume - part.volume) / (2 * length * corner_area(4)) < 1


def test_the_surface_leaves_both_faces_without_a_kink():
    box = Box(60, 40, 20)
    body = edge_smooth(box, upright(box), 12)
    part = edge_smooth(body, rim(body), 4)
    for edge in part.edges():
        faces = [f for f in part.faces() if any(e.is_same(edge) for e in f.edges())]
        if len(faces) == 2 and (edge @ 0.5).Z > -9.9:             # all but the untouched bottom rim
            assert faces[0].normal_at(edge @ 0.5).dot(faces[1].normal_at(edge @ 0.5)) == pytest.approx(1, abs=1e-4)


def test_a_disc_and_a_bore():
    ring = Cylinder(20, 10) - Cylinder(5, 10)
    top = ring.faces().sort_by(Axis.Z)[-1]
    part = edge_smooth(ring, top.edges(), 3)                      # both rims in one call
    assert valid_single(part)
    bore = edge_smooth(ring, top.inner_wires()[0].edges(), 6)     # a bore opens outwards, so no radius limits it
    assert valid_single(bore) and bore.volume < ring.volume


# ==============================================================================
# Refusals: never less rounding than asked without a word
# ==============================================================================

def test_a_rim_too_tight_names_its_radius():
    box = Box(40, 30, 20)
    body = edge_smooth(box, upright(box), 8)
    with pytest.raises(ValueError, match=r"radius of 3\.7\d mm"):
        edge_smooth(body, rim(body), 4)
    assert edge_smooth(body, rim(body), 3.6).is_valid


@pytest.mark.parametrize("joint, k", [(0, 0.5), (-1, 0.5), (2, 0), (2, 1)])
def test_bad_numbers(joint, k):
    box = Box(10, 10, 10)
    with pytest.raises(ValueError, match="positive"):
        edge_smooth(box, upright(box), joint, k)


def test_roundings_may_meet_but_not_overlap():
    box = Box(40, 30, 20)
    assert valid_single(edge_smooth(box, upright(box), 15))       # they meet in the middle of the 30 mm side
    for joint in (15.05, 16, 25):
        with pytest.raises(ValueError, match="overlap"):
            edge_smooth(box, upright(box), joint)
    ring = Cylinder(20, 10) - Cylinder(14, 10)
    with pytest.raises(ValueError, match="overlap"):
        edge_smooth(ring, ring.faces().sort_by(Axis.Z)[-1].edges(), 3.1)


@pytest.mark.parametrize("joint", [0.1, 0.5])
def test_a_small_rounding_on_a_large_part(joint):
    box = Box(300, 200, 100)
    body = edge_smooth(box, upright(box), 40)
    assert valid_single(edge_smooth(body, rim(body), joint))


def test_edges_it_cannot_round():
    box = Box(40, 30, 20)
    with pytest.raises(ValueError, match="sharp corners"):
        edge_smooth(box, rim(box), 2)
    with pytest.raises(ValueError, match="share a corner"):
        edge_smooth(box, rim(box)[:2], 2)
    with pytest.raises(ValueError, match="no edges"):
        edge_smooth(box, [], 2)
    disc = Cylinder(20, 2)
    with pytest.raises(ValueError, match="runs off a face"):
        edge_smooth(disc, rim(disc), 3)                           # deeper than the disc
    with pytest.raises(ValueError, match="of this part"):
        edge_smooth(disc, rim(Cylinder(20, 2)), 1)
    with pytest.raises(ValueError, match="square to its face"):
        cone = Cone(20, 10, 10)
        edge_smooth(cone, rim(cone), 2)

    step = Box(40, 40, 10) + Pos(0, 0, 10) * Box(20, 20, 10)
    inside = [e for e in step.edges() if abs((e @ 0.5).Z - 5) < 1e-6 and abs((e @ 0.5).X) < 11 and abs((e @ 0.5).Y) < 11]
    with pytest.raises(ValueError, match="inside corner"):
        edge_smooth(step, inside[:1], 2)
    slanted = extrude(Plane.XZ * Polygon((0, 0), (30, 0), (20, 10), (0, 10), align=None), 20)
    top_edge = slanted.edges().filter_by(Axis.X).sort_by(Axis.Z)[-1]
    with pytest.raises(ValueError, match="isn't square"):
        edge_smooth(slanted, [top_edge], 2)
