"""Every connector: both halves build, meet without overlap, go together along their path and then hold."""
import pytest
from build123d import Box, Location, Part, Pos, Rot, Vector

from b3dprint import connectors, tolerance
from b3dprint.connectors import (PA12, PETG, PLA, ball_coupling, bayonet, clip, dovetail, face_teeth, fit_test, hinge,
                                 jigsaw, lip, snap_pin, spline)
from b3dprint.tolerance import ANET_A8_PLA, NOMINAL

ALL = [spline, lip, face_teeth, dovetail, jigsaw, ball_coupling, snap_pin, clip, bayonet, hinge]
FLEX = {clip: 20.0, bayonet: 3.0}       # mm3 that may overlap on the way in, where a part gives way


@pytest.fixture(autouse=True)
def nominal_profile():
    tolerance.set_profile(NOMINAL)
    yield
    tolerance.set_profile(NOMINAL)


@pytest.fixture(scope="module", params=[(m, p) for m in ALL for p in (NOMINAL, ANET_A8_PLA)],
                ids=lambda v: f"{v[0].__name__}-{'a8' if v[1] is ANET_A8_PLA else 'nominal'}")
def built(request):
    """(make, connector, half A, half B), built once per connector and printer profile."""
    make, profile = request.param
    with tolerance.using(profile):
        c = make()
    return make, c, c.a.on(c.a.stub), c.b.on(c.b.stub)


def overlap(a: Part, b: Part) -> float:
    common = a & b
    if common is None:
        return 0.0
    return sum(s.volume for s in common) if isinstance(common, (list, tuple)) else common.volume


def loose_with_a(c, a: Part) -> list[Part]:
    """What stays with A when B is pulled: A itself, glued-in balls, the pin."""
    return [a, *(s for s, _ in c.loose.values()), *(s for n, s in c.hardware.items() if n.startswith("ball"))]


def test_halves_are_sound(built):
    _, c, a, b = built
    for half in (a, b):
        assert half.is_valid and len(half.solids()) == 1
    assert all(shape.is_valid for shape, _ in c.loose.values())


def test_nothing_overlaps_at_home(built):
    _, c, a, b = built
    items = [a, b, *(s for s, _ in c.loose.values()), *c.hardware.values()]
    for i, one in enumerate(items):
        for other in items[i + 1:]:
            if c.name == "ball coupling" and other in c.hardware.values() and one in c.hardware.values():
                continue
            assert overlap(one, other) < 0.01


def test_b_goes_in_along_its_path(built):
    make, c, a, b = built
    for i in range(13):
        assert overlap(a, c.path(i / 12) * b) <= FLEX.get(make, 0.01), f"at t = {i / 12:.2f}"
    assert overlap(a, c.path(1) * b) < 0.01
    if make is not hinge:
        assert a.distance_to(c.path(0) * b) > 0.5


def test_it_holds(built):
    _, c, a, b = built
    fixed = loose_with_a(c, a)
    for direction in c.holds:
        if c.name == "dovetail" and direction == (0, 1, 0) and c.b.cut.volume > dovetail().b.cut.volume + 1:
            continue        # a compensated groove is drawn wider than it prints, so the drawing wedges later
        moved = Pos(*(Vector(*direction) * 1.6)) * b
        assert sum(overlap(f, moved) for f in fixed) > 0.5, f"B leaves along {direction}"
    if c.holds_turn:
        for angle in (-7, 7):
            assert sum(overlap(f, Rot(0, 0, angle) * b) for f in fixed) > 0.2, f"B turns by {angle} deg"


def test_test_pieces_stand_on_the_bed_apart(built):
    make, c, a, b = built
    pieces = fit_test(lambda _: c, (0.1, 0.2))
    names = [n for n, _ in pieces]
    if make is hinge:
        assert names == [f"{n}{i} clearance {v}" for i, v in ((1, 0.1), (2, 0.2)) for n in ("A", "B", "bushings")]
    else:
        assert names[:3] == (["B", "A1 clearance 0.1", "A2 clearance 0.2"] if make is clip
                             else ["A", "B1 clearance 0.1", "B2 clearance 0.2"])
    assert all(piece.is_valid for _, piece in pieces)
    assert min(p.bounding_box().min.Z for _, p in pieces) == pytest.approx(0, abs=1e-6)
    for i, (_, one) in enumerate(pieces):
        for _, other in pieces[i + 1:]:
            assert overlap(one, other) < 0.01


WITH_CLEARANCE = [spline, lip, dovetail, jigsaw, snap_pin, clip, bayonet]


@pytest.mark.parametrize("make", WITH_CLEARANCE, ids=lambda m: m.__name__)
def test_the_pieces_printed_once_fit_every_variant(make):
    """fit_test prints the other half and the pin once: they must be the same whatever the clearance."""
    tight, loose = make(clearance=0.1), make(clearance=0.4)
    kept, varied = ("b", "a") if tight.clearance_in == "A" else ("a", "b")

    def body(c, which):
        half = getattr(c, which)
        return half.on(half.stub)
    if make is not snap_pin:                # its two sockets are alike, and both carry the clearance
        for shape in ("add", "cut"):        # not the plain block round them, which may grow with the clearance
            one, other = getattr(getattr(tight, kept), shape), getattr(getattr(loose, kept), shape)
            assert (one is None) == (other is None)
            assert one is None or one.volume == pytest.approx(other.volume, rel=1e-6)
        assert overlap(body(tight, kept), body(loose, varied)) < 0.01
    assert getattr(tight, varied).cut.volume < getattr(loose, varied).cut.volume
    for name, (shape, _) in tight.loose.items():
        assert shape.volume == pytest.approx(loose.loose[name][0].volume, rel=1e-9)
        assert overlap(shape, body(loose, "a")) < 0.01 and overlap(shape, body(loose, "b")) < 0.01


# ==============================================================================
# What makes the snaps last: no bend at home, a checked one on the way
# ==============================================================================

@pytest.mark.parametrize("make", [snap_pin, clip])
@pytest.mark.parametrize("plastic", [PLA, PETG, PA12], ids=lambda p: p.name)
def test_prongs_are_as_long_as_their_plastic_needs(make, plastic):
    c = make(plastic=plastic)
    limit = plastic.strain_once if make is snap_pin else plastic.strain_often
    prong, length = 1.6, c.notes["prong length"]
    bend = {snap_pin: 0.7, clip: 0.8}[make]
    assert 1.5 * prong * bend / length ** 2 == pytest.approx(limit, rel=0.03)      # the note is rounded to 0.1 mm


def test_the_pin_touches_nothing_at_home():
    c = snap_pin()
    pin, _ = c.loose["pin"]
    assert pin.distance_to(c.a.on(c.a.stub)) > 0.09 and pin.distance_to(c.b.on(c.b.stub)) > 0.09


def test_a_locked_pin_says_so_and_a_releasable_one_gives_its_force():
    assert snap_pin().notes["pull out N (rough)"] == "locked"
    assert clip().notes["pull out N (rough)"] > clip().notes["push in N (rough)"]


# ==============================================================================
# Placing and splitting
# ==============================================================================

def test_placed_moves_everything_together():
    where = Location((30, -20, 10), (40, 25, 70))
    c, moved = snap_pin(), snap_pin().placed(where)
    a, b = moved.a.on(moved.a.stub), moved.b.on(moved.b.stub)
    assert overlap(a, b) < 0.01 and overlap(moved.loose["pin"][0], a) < 0.01
    assert a.volume == pytest.approx(c.a.on(c.a.stub).volume, rel=1e-6)
    start = moved.path(0) * b
    assert (start.center() - b.center()).length == pytest.approx(Vector(*c.path(0).position).length, rel=1e-6)
    printed, home = moved.a.in_print(a), c.a.in_print(c.a.on(c.a.stub))
    assert printed.bounding_box().size.Z == pytest.approx(home.bounding_box().size.Z, abs=1e-4)


def test_split_gives_two_pieces_of_the_same_outline():
    bar = Box(80, 6, 60)
    lower, upper = jigsaw(tabs=3, depth=6).split(bar)
    for piece in (lower, upper):
        assert piece.is_valid and len(piece.solids()) == 1
    assert overlap(lower, upper) < 0.01
    assert 0.98 * bar.volume < lower.volume + upper.volume < bar.volume     # only the clearance is lost
    both = lower + upper
    assert tuple(both.bounding_box().size) == pytest.approx((80, 6, 60), abs=1e-4)


# ==============================================================================
# Sizes that can't work are refused
# ==============================================================================

@pytest.mark.parametrize("make, sizes, says", [
    (spline, {"teeth": 90}, "fewer"), (face_teeth, {"teeth": 60}, "fewer teeth"), (dovetail, {"length": 200}, "narrow end"),
    (jigsaw, {"pitch": 12}, "pitch"), (ball_coupling, {"gap": 3}, "too close"), (snap_pin, {"width": 4}, "wide"),
    (clip, {"catch": 0.2}, "hardly passes"), (bayonet, {"turn": 110}, "turn must lie"), (hinge, {"bushing": 0.4}, "two lines"),
    (hinge, {"knuckles": 4}, "odd"), (hinge, {"length": 20}, "too short"),
], ids=lambda v: v.__name__ if callable(v) else None)
def test_refusals(make, sizes, says):
    with pytest.raises(ValueError, match=says):
        make(**sizes)


def test_every_connector_is_listed():
    assert {m.__name__ for m in ALL} <= set(connectors.__all__)
