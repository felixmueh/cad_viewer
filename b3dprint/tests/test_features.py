"""Geometry of each feature, with compensation off (NOMINAL) and with the A8 profile."""
from math import cos, pi, radians, sqrt, tan

import pytest
from build123d import Axis, Box, Cylinder, Part, Pos, Rot

from b3dprint import tolerance
from b3dprint.features import (HOT_PRESS_CLEARANCE, HOT_PRESS_LEAD_IN, OVERSHOOT, counterbore_down, counterbore_h,
                               counterbore_up, countersink_z, crush_rib_bore_z, edge_chamfer_down, edge_chamfer_up,
                               edge_fillet_up, edge_round_down, hole_h, hole_z, nut_pocket_h, nut_pocket_z_down,
                               nut_pocket_z_up, nut_slot_h, nut_slot_z, pause_pocket_h, pause_pocket_z)
from b3dprint.hardware import (M2_HEX_NUT, M3_CAP_SCREW, M3_CSK_SCREW, M3_HEX_NUT, M4_FENDER_WASHER, M4_SQUARE_NUT)
from b3dprint.tolerance import ANET_A8_PLA, NOMINAL

PROFILES = [NOMINAL, ANET_A8_PLA]


@pytest.fixture(autouse=True)
def nominal_profile():
    tolerance.set_profile(NOMINAL)
    yield
    tolerance.set_profile(NOMINAL)


@pytest.fixture(params=PROFILES, ids=["nominal", "a8"])
def profile(request):
    with tolerance.using(request.param):
        yield request.param


# ==============================================================================
# Measuring helpers
# ==============================================================================

def slice_area(shape: Part, z: float) -> float:
    """The area of the shape's section at height z (a 1 um slab's volume / its thickness)."""
    return (shape & Pos(0, 0, z) * Box(1000, 1000, 0.001)).volume / 0.001


def x_slice_area(shape: Part, x: float) -> float:
    return (shape & Pos(x, 0, 0) * Box(0.001, 1000, 1000)).volume / 0.001


def hex_area(af: float) -> float:
    return sqrt(3) / 2 * af ** 2


def normals(shape: Part, n: int = 7):
    """Unit normals sampled over every face of the shape (outward)."""
    for face in shape.faces():
        for i in range(n):
            for j in range(n):
                yield face, face.normal_at((i + 0.5) / n, (j + 0.5) / n)


def valid_single(shape: Part) -> bool:
    return shape.is_valid and len(shape.solids()) == 1


# ==============================================================================
# Holes
# ==============================================================================

def test_hole_z_is_a_compensated_cylinder(profile):
    f = hole_z(3.4, 10)
    r = profile.hole_z(3.4) / 2
    assert f.cut.volume == pytest.approx(pi * r * r * 10, rel=1e-6)
    assert f.cut.bounding_box().size.Z == pytest.approx(10)


@pytest.mark.parametrize("slope", [30.0, 45.0])
def test_hole_h_pointed_roof(profile, slope):
    f = hole_h(4.0, 10, slope=slope)
    r = profile.hole_h(4.0) / 2
    s = radians(slope)
    assert valid_single(f.cut)
    assert f.cut.bounding_box().max.Z == pytest.approx(r / cos(s), abs=1e-6)
    assert f.cut.bounding_box().min.Z == pytest.approx(-r, abs=1e-6)
    # area: the circle plus the kite between the tangents, minus the sector it covers
    assert f.cut.volume == pytest.approx((pi * r * r + r * r * (tan(s) - s)) * 10, rel=1e-5)
    # no part of the hole's ceiling is flatter than the slope (cut normals pointing up are the part's ceilings)
    assert max(nz.Z for _, nz in normals(f.cut)) <= cos(s) + 1e-6


def test_hole_h_flat_roof_is_no_taller_than_the_hole(profile):
    f = hole_h(4.0, 10, roof="flat")
    r = profile.hole_h(4.0) / 2
    assert f.cut.bounding_box().max.Z == pytest.approx(r, abs=1e-6)
    assert f.cut.bounding_box().size.Y == pytest.approx(2 * r, abs=1e-6)


def test_hole_h_round_and_cap():
    assert hole_h(4.0, 10, roof="round").cut.volume == pytest.approx(pi * 4 * 10, rel=1e-6)
    assert hole_h(4.0, 10, cap=2.1).cut.bounding_box().max.Z == pytest.approx(2.1)
    with pytest.raises(ValueError):
        hole_h(4.0, 10, roof="teardrop")


# ==============================================================================
# Screw seats
# ==============================================================================

def test_counterbore_up(profile):
    f = counterbore_up(M3_CAP_SCREW, 12, screw_length=10)
    rh, r = profile.hole_z(5.5 + 0.4) / 2, profile.hole_z(3.4) / 2
    floor = 3.0 + 0.2
    assert f.cut.volume == pytest.approx(pi * rh * rh * (floor + OVERSHOOT) + pi * r * r * (12 - floor), rel=1e-5)
    assert f.cut.bounding_box().min.Z == pytest.approx(-12)
    assert (f.hardware.bounding_box().max.Z) == pytest.approx(-0.2)          # head 0.2 under the face
    with pytest.raises(ValueError):
        counterbore_up(M3_CSK_SCREW, 12)


def test_counterbore_down_has_bridge_layers_on_the_grid(profile):
    f = counterbore_down(M3_CAP_SCREW, 12, face_z=0.0)
    ceiling = profile.snap_up(3.2)
    rh, d = profile.hole_z(5.9) / 2, profile.hole_z(3.4)
    layer = profile.layer_height
    assert slice_area(f.cut, ceiling - 0.05) == pytest.approx(pi * rh * rh, rel=1e-3)
    # first layer: a strip as wide as the hole across the counterbore; second: a square of the hole's size
    strip = slice_area(f.cut, ceiling + layer / 2)
    assert d * 2 * sqrt(rh ** 2 - (d / 2) ** 2) < strip < d * 2 * rh
    assert slice_area(f.cut, ceiling + 1.5 * layer) == pytest.approx(d * d, rel=1e-3)
    assert slice_area(f.cut, ceiling + 2.5 * layer) == pytest.approx(pi * d * d / 4, rel=1e-3)
    with pytest.raises(ValueError, match="XY"):
        f.placed(Pos(0, 0, 1))
    assert f.placed(Pos(3, 4, 0) * Rot(0, 0, 30)).cut.bounding_box().min.Z == pytest.approx(-OVERSHOOT)


def test_counterbore_h_lies_along_minus_x(profile):
    f = counterbore_h(M3_CAP_SCREW, 12, screw_length=8)
    bb = f.cut.bounding_box()
    assert (bb.min.X, bb.max.X) == (pytest.approx(-12), pytest.approx(OVERSHOOT))
    assert bb.max.Z == pytest.approx(profile.hole_h(5.9) / 2 / cos(radians(30)), abs=1e-6)
    assert (f.hardware - f.cut).volume == pytest.approx(0, abs=1e-6)


def test_countersink_reproduces_the_tested_a8_seat():
    """A 5.5 head with its top 0.2 under the face: modelled 7.0 at the face on the A8 (the seat that is used)."""
    with tolerance.using(ANET_A8_PLA):
        f = countersink_z(M3_CSK_SCREW, 10)
    assert slice_area(f.cut, -0.001) == pytest.approx(pi * 3.5 ** 2, rel=1e-3)
    nominal = countersink_z(M3_CSK_SCREW, 10)
    assert slice_area(nominal.cut, -0.001) == pytest.approx(pi * 2.95 ** 2, rel=1e-3)


# ==============================================================================
# Nut pockets and slots
# ==============================================================================

def test_hot_pressed_pocket_reproduces_the_tested_a8_pocket():
    """The M3 pocket that pressed in flush on the A8 was modelled 5.35 across flats, 2.5 deep."""
    with tolerance.using(ANET_A8_PLA):
        f = nut_pocket_z_up(M3_HEX_NUT, clearance=HOT_PRESS_CLEARANCE, lead_in=HOT_PRESS_LEAD_IN)
    assert slice_area(f.cut, -1.0) == pytest.approx(hex_area(5.35), rel=1e-4)
    assert f.cut.bounding_box().min.Z == pytest.approx(-2.5)
    # the lead-in: 0.4 wider per side at the face
    assert slice_area(f.cut, -0.001) == pytest.approx(hex_area(5.35 + 0.8), rel=1e-2)
    assert slice_area(nut_pocket_z_up(M3_HEX_NUT, clearance=HOT_PRESS_CLEARANCE).cut, -1.0) == \
        pytest.approx(hex_area(5.05), rel=1e-4)


def test_nut_pocket_z_down_raises_its_ceiling_for_the_bridge(profile):
    f = nut_pocket_z_down(M3_HEX_NUT, hole_d=3.4)
    ceiling = profile.snap_up(2.5 + profile.bridge_offset)
    assert f.cut.bounding_box().max.Z == pytest.approx(ceiling + 2 * profile.layer_height)
    assert slice_area(f.cut, ceiling - 0.05) == pytest.approx(hex_area(profile.flat(5.8)), rel=1e-4)


def test_nut_pocket_h_stands_with_flats_top_and_bottom(profile):
    f = nut_pocket_h(M3_HEX_NUT)
    af = profile.hole_h(5.8)
    bb = f.cut.bounding_box()
    assert bb.size.Z == pytest.approx(af, abs=1e-6)                 # flats top and bottom
    assert bb.size.Y == pytest.approx(2 * af / sqrt(3), abs=1e-6)   # corners to the sides
    assert (bb.min.X, bb.max.X) == (pytest.approx(-2.5), pytest.approx(OVERSHOOT))
    sq = nut_pocket_h(M4_SQUARE_NUT).cut.bounding_box()
    assert (sq.size.Y, sq.size.Z) == (pytest.approx(profile.flat(7.1)), pytest.approx(profile.bridged(7.1)))


def test_nut_slot_z_height_is_compensated_as_bridged(profile):
    f = nut_slot_z(M4_SQUARE_NUT, 10)
    bb = f.cut.bounding_box()
    assert bb.size.Z == pytest.approx(profile.bridged(3.2 + 0.2))
    assert bb.size.Y == pytest.approx(profile.flat(7.1))
    assert bb.max.X == pytest.approx(10)
    hexslot = nut_slot_z(M3_HEX_NUT, 10).cut.bounding_box()
    assert hexslot.size.Y == pytest.approx(profile.flat(5.8))        # flats across the slot: it slides


def test_nut_slot_h_has_a_v_floor(profile):
    f = nut_slot_h(M3_HEX_NUT, 8)
    bb = f.cut.bounding_box()
    assert bb.min.Z == pytest.approx(-5.5 / sqrt(3), abs=1e-6)       # the nut's lowest corner
    assert bb.max.Z == pytest.approx(8)
    assert bb.size.X == pytest.approx(profile.flat(2.7))


# ==============================================================================
# Print-pause pockets
# ==============================================================================

def test_m2_nut_standing_at_a_pause(profile):
    """The M2 nut (3.86 across flats x 1.46) standing on a corner, axis horizontal at z = 5: V floor, vertical
    sides, a flat roof on the layer grid at the pause height."""
    f = pause_pocket_h(M2_HEX_NUT, axis_z=5.0)
    r = 3.86 / sqrt(3)
    width = profile.flat(3.86 + 0.3)
    assert f.pause_z == pytest.approx(7.6)                           # 5 + 2.229 + 0.2 = 7.429 -> next layer
    assert f.pause_layer_z == pytest.approx(7.8)
    bb = f.cut.bounding_box()
    assert bb.max.Z == pytest.approx(f.pause_z)
    assert bb.min.Z == pytest.approx(5.0 - r, abs=1e-6)              # the V's bottom under the nut's corner
    assert bb.size.Y == pytest.approx(width, abs=1e-6)
    assert bb.size.X == pytest.approx(profile.flat(1.46 + 0.3), abs=1e-6)
    # the section: the V floor's flats at 30 deg, the sides vertical, the roof flat
    section = f.cut & Box(0.001, 100, 100)
    pts = {(round(v.Y, 4), round(v.Z, 4)) for v in section.vertices()}
    v_top = 5.0 - r + width / 2 * tan(radians(30))
    assert pts == {(0.0, round(5.0 - r, 4)), (round(width / 2, 4), round(v_top, 4)),
                   (round(-width / 2, 4), round(v_top, 4)), (round(width / 2, 4), 7.6), (round(-width / 2, 4), 7.6)}
    assert (f.hardware - f.cut).volume == pytest.approx(0, abs=1e-6)
    assert f.hardware.bounding_box().max.Z <= f.pause_z


def test_washer_and_square_nut_standing_at_a_pause(profile):
    w = pause_pocket_h(M4_FENDER_WASHER, axis_z=12.0)
    assert w.pause_z == pytest.approx(20.2)
    assert w.cut.bounding_box().min.Z == pytest.approx(4.0)
    s = pause_pocket_h(M4_SQUARE_NUT, axis_z=6.0)
    assert s.pause_z == pytest.approx(9.6)                           # 6 + 3.4 + 0.2
    assert s.cut.bounding_box().min.Z == pytest.approx(2.6)


@pytest.mark.parametrize("nut, af", [(M3_HEX_NUT, None), (M4_SQUARE_NUT, None)])
def test_pause_pocket_z(profile, nut, af):
    f = pause_pocket_z(nut, center_z=5.0, hole_d=3.4)
    floor = 5.0 - nut.thickness / 2
    roof = profile.snap_up(floor + nut.thickness + 0.2)
    assert f.pause_z == pytest.approx(roof)
    bb = f.cut.bounding_box()
    assert bb.min.Z == pytest.approx(floor)
    assert bb.max.Z == pytest.approx(roof + 2 * profile.layer_height)
    d = profile.hole_z(3.4)
    assert slice_area(f.cut, roof + 1.5 * profile.layer_height) == pytest.approx(d * d, rel=1e-3)
    assert (f.hardware - f.cut).volume == pytest.approx(0, abs=1e-6)


def test_pause_pocket_z_needs_half_a_layer_over_the_item():
    with pytest.raises(ValueError):
        pause_pocket_z(M3_HEX_NUT, center_z=5.0, height_clearance=0.05)


# ==============================================================================
# Crush ribs
# ==============================================================================

def test_crush_rib_bore(profile):
    f = crush_rib_bore_z(11.7, 10)
    grow = (profile.hole_z(11.7) - 11.7) / 2
    r_bore, r_tip = 11.7 / 2 + 0.1 + grow, 11.7 / 2 - 0.25 + grow
    assert valid_single(f.cut)
    assert f.cut.bounding_box().size.X == pytest.approx(2 * r_bore, rel=1e-3)
    assert (Cylinder(r_tip - 0.001, 10 - 2 * (r_bore - r_tip)) - f.cut).volume == pytest.approx(0, abs=1e-6)
    assert (Cylinder(r_tip + 0.05, 4) - f.cut).volume > 0.01


# ==============================================================================
# Edges
# ==============================================================================

def block():
    return Box(20, 20, 10)


def bottom_edges(part):
    return part.edges().group_by(Axis.Z)[0]


def flattest_overhang(part):
    """The most downward-facing normal of any face but the bottom (bed) face."""
    z0 = part.bounding_box().min.Z
    return min(n.Z for face, n in normals(part) if face.bounding_box().max.Z > z0 + 1e-6)


def test_edge_chamfer_down_legs_and_slope():
    b = block()
    part = edge_chamfer_down(b, bottom_edges(b), 1.0, slope=60)
    bottom = part.faces().sort_by(Axis.Z)[0]
    assert bottom.area == pytest.approx(18 * 18)
    assert flattest_overhang(part) == pytest.approx(-cos(radians(60)), abs=1e-6)
    chamfer_top = max(v.Z for v in part.faces().filter_by(lambda f: abs(f.normal_at().Z + 0.5) < 1e-6)[0].vertices())
    assert chamfer_top == pytest.approx(-5 + tan(radians(60)))


@pytest.mark.parametrize("slope", [45.0, 55.0])
def test_edge_round_down_never_overhangs_more_than_its_slope(slope):
    b = block()
    part = edge_round_down(b, bottom_edges(b), 2.0, slope=slope)
    assert valid_single(part)
    assert flattest_overhang(part) >= -cos(radians(slope)) - 1e-4
    assert len(part.faces()) == 6 + 4 + 4                            # the chamfers and the rounds are there
    # it removes less than a full round of the same radius would, more than nothing
    assert block().volume - 0.2146 * 4 * 80 < part.volume < block().volume


def test_edge_round_down_on_a_round_part():
    disc = Cylinder(10, 5)
    part = edge_round_down(disc, bottom_edges(disc), 1.5)
    assert valid_single(part) and part.volume < disc.volume
    assert flattest_overhang(part) >= -cos(radians(30)) - 1e-4


def test_edge_treatments_refuse_the_wrong_side():
    b = block()
    with pytest.raises(ValueError, match="downward"):
        edge_fillet_up(b, bottom_edges(b), 1.0)
    with pytest.raises(ValueError):
        edge_chamfer_down(b, b.edges().group_by(Axis.Z)[-1], 1.0)
    top = edge_fillet_up(b, b.edges().group_by(Axis.Z)[-1], 1.0)
    assert valid_single(top) and top.volume < b.volume
    assert edge_chamfer_up(b, b.edges().group_by(Axis.Z)[-1], 1.0).volume == pytest.approx(4000 - 4 * 10 + 4 / 3)


def test_a_fillet_too_big_is_retried_smaller_with_a_warning():
    b = Box(10, 10, 2)
    with pytest.warns(UserWarning, match="refused"):
        out = edge_fillet_up(b, b.edges().group_by(Axis.Z)[-1], 2.5)
    assert out.volume < b.volume
