"""Connectors whose parts don't flex: spline, lip and screws, face teeth, tapered dovetail, jigsaw tabs, ball coupling."""
# UNTESTED marks: checked in CAD only (overlap, way in, hold). When one has been printed, replace its mark with the
# printer, plastic, sizes, date and result.
from __future__ import annotations

from math import cos, pi, radians, sin, tan

from build123d import (Align, Axis, Box, Cone, Cylinder, Face, Kind, Part, Plane, Polygon, Pos, Rectangle, Rot, Shell,
                       Solid, Sphere, Vector, Wire, extrude, fillet, loft, offset, revolve)

from .. import tolerance
from ..features import EPS, HEAD_SINK, counterbore_h, countersink_z, nut_pocket_h, nut_pocket_z_down
from ..hardware import M3_CSK_SCREW, M3_HEX_NUT, M4_CAP_SCREW, M4_SQUARE_NUT, HexNut, Screw, SquareNut
from .pattern import ALONG_Y, DOWN, ROOT2, UP, Connector, Half, prism_x, slide

BASE = (Align.CENTER, Align.CENTER, Align.MIN)
WALL = 2.4                  # mm of material a test piece leaves round a connector (six lines of a 0.4 nozzle)
SCREW_LENGTHS = (6, 8, 10, 12, 16, 20, 25, 30, 35, 40, 45, 50, 60)
SCREW_SLACK = 1.5           # mm a screw may be longer or shorter than planned and still fill its nut


def _screw_length(grip: float, nut_h: float, room: float) -> tuple[int, float]:
    """A stock screw and the depth of the nut's pocket for it. grip: from the head's seat to the face the nut's pocket
    opens on. room: the deepest pocket the part allows. The tip ends SCREW_SLACK past the nut and stays inside."""
    for length in reversed(SCREW_LENGTHS):
        depth = grip - length + nut_h + SCREW_SLACK
        if nut_h + 2 * SCREW_SLACK - EPS <= depth <= room:
            return length, depth
    raise ValueError(f"no stock screw fits a grip of {grip:.1f} mm with a nut pocket up to {room:.1f} mm deep; "
                     "change the thickness of a part by 1 to 3 mm")


def _axial_screw(top: float, bottom: float, screw: Screw, nut: HexNut | SquareNut):
    """A countersunk screw on the joint's axis: its head flush in B's outer face (z = top), its nut in a pocket that
    opens on A's bed face. bottom: A's least thickness; it grows in steps of 0.5 mm until a stock screw fits.
    Returns A's cut, B's cut, the hardware, the screw's length and A's thickness."""
    for step in range(12):
        try:
            length, depth = _screw_length(top - HEAD_SINK + bottom, nut.thickness, bottom - 2.0)
            break
        except ValueError:
            if step == 11:
                raise
            bottom += 0.5
    seat = countersink_z(screw, top + 1, screw_length=length).placed(Pos(0, 0, top))
    pocket = nut_pocket_z_down(nut, depth, hole_d=screw.clearance)
    hole = Cylinder(tolerance.current().hole_z(screw.clearance) / 2, bottom + top + 1, align=BASE)
    # Above the pocket's two bridge layers; from the bed it would cut them away.
    hole = Pos(0, 0, -bottom + pocket.cut.bounding_box().max.Z - EPS) * hole
    return (Pos(0, 0, -bottom) * pocket.cut + hole, seat.cut,
            {"screw": seat.hardware, "nut": Pos(0, 0, -bottom) * pocket.hardware}, length, bottom)


# ==============================================================================
# Spline: a lever or knob at any of many angles
# ==============================================================================

# PARTLY TESTED: the tooth fit (clearance 0.2) was printed on an Anet A8 in PLA (2026-12-18). UNTESTED: this version
# of it, any other printer or plastic, and the screw and nut seats here.
def spline(teeth: int = 30, od: float = 16.0, tooth: float = 1.2, length: float = 6.0, clearance: float = 0.2,
           cap: float = 3.0, base: float = 8.0, screw: Screw = M3_CSK_SCREW, nut: HexNut = M3_HEX_NUT) -> Connector:
    """A splined stub on A in a socket in B, held by one countersunk screw: B goes on at any of `teeth` angles and the
    teeth carry the torque.

    clearance: total across the diameter, as printed. 0.2 is the tightest of 0.2 / 0.3 / 0.5 that slid on by hand
    without noticeable play (30 teeth, od 16, PLA on an Anet A8, 2026-12-18). cap: B over the stub's end. base: A's
    least thickness under the mating plane; notes give the one that fits a stock screw, whose nut sits in A's bed face."""
    r, root = od / 2, od / 2 - tooth
    if 2 * pi * root / teeth < 1.2:
        raise ValueError(f"spline: {teeth} teeth on od {od} are finer than a 0.4 nozzle draws; use fewer")

    def star(grow: float):
        points = [((r if i % 2 == 0 else root) * cos(i * pi / teeth), (r if i % 2 == 0 else root) * sin(i * pi / teeth))
                  for i in range(2 * teeth)]
        outline = Polygon(*points, align=None)
        return outline if grow == 0 else offset(outline, grow, kind=Kind.INTERSECTION)

    lead = min(0.8, tooth - 0.2)        # 45 deg on the teeth's tips, so the socket finds them
    stub = Pos(0, 0, -EPS) * extrude(star(0), length + EPS)
    stub = stub & Pos(0, 0, -1) * (Cylinder(r + 1, 1 + length - lead, align=BASE)
                                   + Pos(0, 0, 1 + length - lead - EPS) * Cone(r, r - lead, lead + EPS, align=BASE))
    grow = (clearance + tolerance.current().hole_z(od) - od) / 2
    # Deeper than the stub is long, so that B's rim and not its cap lands on A.
    deep = length + 0.3
    socket = Pos(0, 0, -1) * extrude(star(grow), deep + 1) + Pos(0, 0, -EPS) * Cone(r + grow + 0.6, r + grow, 0.6, align=BASE)
    cut_a, cut_b, hardware, screw_length, base = _axial_screw(deep + cap, base, screw, nut)
    hub = r + grow + 0.6 + WALL
    return Connector(
        "spline",
        Half(Pos(0, 0, -base) * Cylinder(hub, base, align=BASE), UP, add=stub - cut_a, cut=cut_a),
        Half(Cylinder(hub, deep + cap, align=BASE), DOWN, cut=socket + cut_b),
        slide(z=length + 2), holds=((1, 0, 0), (0, 1, 0), (0, 0, -1)), hardware=hardware,
        notes={"step deg": 360 / teeth, "screw": f"{screw.name} x {screw_length}", "A thick": base})


# ==============================================================================
# Lip and screws: a module that hangs on a 45 deg seat
# ==============================================================================

# UNTESTED (2026-12-25): not printed in this form. It follows the lamp arm's lip, but its nuts go in from A's back.
# Check on the first print: B sits flat on A's face, and the nuts go in.
def lip(width: float = 20.0, plate: float = 9.0, wall: float = 9.0, screws_y: tuple[float, ...] = (22.0, 42.0),
        seat: float = 4.0, clearance: float = 0.05, screw: Screw = M4_CAP_SCREW,
        nut: SquareNut | HexNut = M4_SQUARE_NUT) -> Connector:
    """B hangs on a lip along A's lower edge (up in use is +y) and two screws clamp it. The lip's seat falls at 45
    deg toward A, so B's weight pulls it against A's face and finds its place; the screws carry no weight.

    plate: B's thickness at the lip. wall: A's thickness, whose back takes the nuts. seat: the lip's height at A's
    face; the lip starts at y = 0. clearance: gap drawn on the seat, square to it. The lamp arm of a goldsmith's bench
    hangs this way (2026-12). A prints as it stands, B upside down."""
    relief = 1.0        # B's inner corner is cut back, so a printed corner can't hold it off A's face
    gap = clearance * ROOT2
    solid = prism_x([(0, -EPS), (0, plate), (seat + plate, plate), (seat, 0), (seat, -EPS)], -width / 2, width / 2)
    room = prism_x([(-1, -EPS), (-1, plate + 1), (seat + plate + 1 + gap, plate + 1), (seat + relief + gap, relief),
                    (seat + relief + gap, -EPS)], -width / 2 - 1, width / 2 + 1)

    length, depth = _screw_length(plate - screw.head_h - HEAD_SINK + wall, nut.thickness, wall - 2.0)
    hole = plate + wall
    cuts_a, cuts_b, hardware = [], [], {}
    for i, y in enumerate(screws_y, 1):
        # These features lie along X with +Z up in print: turned so that X runs out of the face and Z to the print's top.
        head = counterbore_h(screw, hole, screw_length=length).placed(
            Plane(origin=(0, y, plate), x_dir=(0, 0, 1), z_dir=(0, -1, 0)).location)
        pocket = nut_pocket_h(nut, depth).placed(
            Plane(origin=(0, y, -wall), x_dir=(0, 0, -1), z_dir=(0, 1, 0)).location)
        through = counterbore_h(screw, hole).placed(
            Plane(origin=(0, y, plate), x_dir=(0, 0, 1), z_dir=(0, 1, 0)).location)
        cuts_a += [through.cut, pocket.cut]
        cuts_b.append(head.cut)
        hardware |= {f"screw {i}": head.hardware, f"nut {i}": pocket.hardware}
    top = max(screws_y) + 8
    return Connector(
        "lip",
        Half(Pos(-width / 2, 0, -wall) * Box(width, top, wall, align=(Align.MIN,) * 3), ALONG_Y, add=solid, cut=_sum(cuts_a)),
        Half(Pos(-width / 2, 0, 0) * Box(width, top, plate, align=(Align.MIN,) * 3), (0, -1, 0), cut=room + _sum(cuts_b)),
        slide(y=plate + 5, z=plate + 5),        # down the seat's slope
        holds=((0, -1, 0), (0, 0, -1)), hardware=hardware, notes={"screw": f"{screw.name} x {length}"})


# ==============================================================================
# Face teeth (Hirth): an angle that locks in steps
# ==============================================================================

# UNTESTED (2026-12-25): never printed. Check on the first print: the flanks touch before the tips do, and the teeth
# are sharp enough at the inner edge.
def face_teeth(teeth: int = 24, od: float = 28.0, id: float = 10.0, angle: float = 60.0, cap: float = 5.0,
               base: float = 8.0, screw: Screw = M3_CSK_SCREW, nut: HexNut = M3_HEX_NUT) -> Connector:
    """Radial teeth on two faces, clamped by one screw: a tilt joint that locks in steps of 360 / teeth and doesn't
    rely on friction. The teeth centre themselves and take up their own play, so there is no clearance to tune.

    angle: between a tooth's flanks. The tips are cut short, so only flanks touch. cap, base: the least material behind
    the teeth of B and A; A grows until a stock screw fits (see notes)."""
    narrow = 2 * pi * id / 2 / teeth
    if narrow < 1.2:
        raise ValueError(f"face_teeth: a tooth is only {narrow:.2f} mm wide at the inner edge; use fewer teeth or a larger id")
    # Every ridge and valley runs through the centre, so each flank is one plane and both halves are the same shape.
    rise = sin(pi / teeth) / tan(radians(angle / 2)) / 2        # ridge height over the mating plane per mm of radius
    big, low = od, -max(cap, base) - od
    ring = [Vector(big * cos(i * pi / teeth), big * sin(i * pi / teeth), (rise if i % 2 == 0 else -rise) * big)
            for i in range(2 * teeth)]
    foot = [Vector(p.X, p.Y, low) for p in ring]
    pairs = [(i, (i + 1) % (2 * teeth)) for i in range(2 * teeth)]
    crown = Solid(Shell([Face(Wire.make_polygon([Vector(0, 0, 0), ring[i], ring[j]])) for i, j in pairs]
                        + [Face(Wire.make_polygon([ring[i], foot[i], foot[j], ring[j]])) for i, j in pairs]
                        + [Face(Wire.make_polygon(foot))]))
    height = rise * od / 2
    # The tips end on a cone at 80 % of the ridges' height, which leaves room under them in the valleys.
    ringed = Cylinder(od / 2, 4 * od) - Cylinder(id / 2, 4 * od)
    toothed = (crown & ringed) & _under_cone(0.8 * rise, od)
    room = ringed & Pos(0, 0, -height) * Cylinder(od, od, align=BASE)

    cut_a, cut_b, hardware, length, bottom = _axial_screw(height + cap, base + height, screw, nut)
    disc_a = Pos(0, 0, -bottom) * Cylinder(od / 2, bottom, align=BASE)
    flip = Rot(0, 0, 180 / teeth) * Rot(180, 0, 0)
    # The faces inside the teeth stay clear of each other.
    core = Pos(0, 0, -height) * Cylinder(id / 2 + EPS, 2 * height, align=BASE)
    return Connector(
        "face teeth",
        Half(disc_a, UP, add=(toothed & Pos(0, 0, -height - EPS) * Cylinder(od, od, align=BASE)) - cut_a, cut=room + core + cut_a),
        Half(Cylinder(od / 2, height + cap, align=BASE), DOWN,
             add=flip * (toothed & Pos(0, 0, -height - EPS) * Cylinder(od, od, align=BASE)) - cut_b,
             cut=flip * room + core + cut_b),
        slide(z=2 * height + 2), holds=((1, 0, 0), (0, 1, 0), (0, 0, -1)), hardware=hardware,
        notes={"step deg": 360 / teeth, "tooth height": round(1.8 * height, 2), "screw": f"{screw.name} x {length}",
               "A thick": round(bottom, 2)})


def _under_cone(slope: float, r: float) -> Part:
    """Everything below the cone z = slope * radius, out to radius r and well down."""
    profile = Plane.XZ * Polygon((0, -4 * r), (r, -4 * r), (r, slope * r), (0, 0), align=None)
    return revolve(profile, Axis.Z)


# ==============================================================================
# Tapered dovetail: loose going in, tight at the end
# ==============================================================================

# UNTESTED (2026-12-25): never printed. Check on the first print: how far on B stops, and that it comes off again.
def dovetail(width: float = 16.0, height: float = 5.0, length: float = 30.0, flank: float = 60.0, taper: float = 0.05,
             clearance: float = 0.1, travel: float = 3.0) -> Connector:
    """A dovetail that narrows along its length: B slides on along +y with play all the way and wedges tight at the
    end, so an error in the print moves where it stops instead of making it loose or stuck.

    width: across the rail's foot at its wide end. flank: the sides' angle over the face; both halves print face up.
    taper: how much each side moves in per mm of length. clearance: drawn at home, total across. B stops
    clearance / (2 * taper) further on (1 mm by default); `travel` is the room for that, so an oversize print has the
    same amount to give the other way. Leave the end free: a stop there would undo the wedge."""
    half = length / 2
    narrow = width / 2 - length * taper
    if narrow < 2:
        raise ValueError("dovetail: the taper leaves less than 4 mm at the narrow end")
    out = height / tan(radians(flank))

    def section(y: float, grow: float, top: float, foot: float):
        n = width / 2 - (half - y) * taper + grow
        lean = lambda z: z / tan(radians(flank))
        plane = Plane(origin=(0, y, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0))
        return plane * Polygon((-n - lean(foot), foot), (n + lean(foot), foot), (n + lean(top), top), (-n - lean(top), top),
                               align=None)

    rail = loft([section(-half, 0, height, -0.2), section(half, 0, height, -0.2)], ruled=True)
    grow = (tolerance.current().flat(clearance)) / 2
    y0, y1 = -half - travel, half + 1
    groove = loft([section(y0, grow, height + 0.2, -0.5), section(y1, grow, height + 0.2, -0.5)], ruled=True)
    side = width / 2 + out + grow + WALL
    return Connector(
        "dovetail",
        Half(Pos(0, 0, -4) * Box(2 * side, length, 4, align=BASE), UP, add=rail),
        Half(Pos(0, (y0 - WALL + half) / 2, 0) * Box(2 * side, half - y0 + WALL, height + 0.2 + WALL, align=BASE), DOWN,
             cut=groove),
        slide(y=-length - travel - WALL - 1), holds=((1, 0, 0), (0, 0, 1), (0, 1, 0)),
        notes={"stops further on by mm": clearance / 2 / taper, "mm of stop per 0.1 mm of fit": 0.05 / taper})


# ==============================================================================
# Jigsaw tabs: a part too big for the bed
# ==============================================================================

# UNTESTED (2026-12-25): never printed. Check on the first print: the tabs go in by hand, without a visible gap.
def jigsaw(tabs: int = 2, pitch: float = 24.0, tab: float = 8.0, neck: float = 9.0, depth: float = 6.0,
           clearance: float = 0.2) -> Connector:
    """Tabs that are wider at the head than at the neck, through the whole thickness of a flat part: they find the
    position and take the pull; glue or screws hold them in the third direction. Use it through `Connector.split`.

    tab: how far the tabs reach into B. depth: the part's thickness (along y, up in print). clearance: total."""
    head = neck + 2 * tab * 0.35
    if pitch < head + 2 * WALL:
        raise ValueError(f"jigsaw: tabs {head:.1f} mm wide need a pitch over {head + 2 * WALL:.1f} mm")
    outline = Polygon((-neck / 2, 0), (neck / 2, 0), (head / 2, tab), (-head / 2, tab), align=None)
    outline = fillet([v for v in outline.vertices() if v.Y > tab / 2], 1.2)
    plane = Plane(origin=(0, -depth / 2, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0))
    grow = tolerance.current().flat(clearance) / 2
    root = Pos(0, -0.5) * Rectangle(neck, 1.0)
    male, female = outline + root, offset(outline + root, grow)
    xs = [(i - (tabs - 1) / 2) * pitch for i in range(tabs)]
    add = _sum([Pos(x, 0, 0) * extrude(plane * male, depth, dir=(0, 1, 0)) for x in xs])
    cut = _sum([Pos(x, -1, 0) * extrude(plane * female, depth + 2, dir=(0, 1, 0)) for x in xs])
    wide = (tabs - 1) * pitch + head + 2 * WALL + 2
    return Connector(
        "jigsaw",
        Half(Pos(0, 0, -4) * Box(wide, depth, 4, align=BASE), ALONG_Y, add=add),
        Half(Box(wide, depth, tab + grow + WALL, align=BASE), ALONG_Y, cut=cut),
        slide(y=depth + 1), holds=((1, 0, 0), (0, 0, 1), (0, 0, -1)))


# ==============================================================================
# Ball coupling: back to the same place every time
# ==============================================================================

# UNTESTED (2026-12-25): never printed. Check on the first print: B comes back to the same place, the faces never
# touch, and the balls leave no dents after some weeks. `pull` is an assumed force, not a magnet's data.
def ball_coupling(ball: float = 8.0, circle: float = 40.0, gap: float = 1.0, magnet: tuple[float, float] = (10.0, 3.0),
                  pull: float = 10.0, youngs: float = 2050.0) -> Connector:
    """Three steel balls in A sit in three radial V-grooves in B, and a pair of disc magnets holds them there: six
    points of contact fix six directions, so B comes back to the same place without play, and pulls off by hand.

    circle: the diameter the balls lie on. gap: between the faces, which must never touch. magnet: diameter and
    thickness. pull: the magnets' force in N, for the contact pressure note; plastics start to dent for good at about
    1.6 times their yield stress (some 80 MPa for PLA or PETG). youngs: the plastic's, MPa. Glue in balls and magnets."""
    r, ring = ball / 2, circle / 2
    p = tolerance.current()
    sunk = 0.1 * r                      # the ball's centre under A's face, so that glue holds more than half of it
    apex = r * ROOT2 - sunk             # where the groove's 45 deg walls meet
    if r / ROOT2 - sunk < gap + 0.5:
        raise ValueError(f"ball_coupling: a {ball} mm ball touches its groove too close to B's face for a gap of {gap}")
    if ring - r - 1.6 < magnet[0] / 2 + 1.2:
        raise ValueError("ball_coupling: the balls' circle is too small for the magnet")
    edge = ring + r + WALL + 1

    balls, seats, grooves = [], [], []
    for a in (90, 210, 330):
        turn = Rot(0, 0, a)
        balls.append(turn * Pos(ring, 0, -sunk) * Sphere(r))
        # A drilled seat with a cone at its foot: the ball lands on the cone, whatever the hole's diameter became.
        d = p.hole_z(ball + 0.1)
        floor = -sunk - r * ROOT2
        seats.append(turn * Pos(ring, 0, 0) * (Pos(0, 0, floor + d / 2 - EPS) * Cylinder(d / 2, 1 - floor - d / 2, align=BASE)
                                               + Pos(0, 0, floor) * Cone(0.001, d / 2, d / 2, align=BASE)))
        w = apex + 1
        grooves.append(turn * prism_x([(-w, -1), (w, -1), (0, apex)], ring - r - 1, ring + r + 1))
    disc = Cylinder(p.hole_z(magnet[0] + 0.15) / 2, magnet[1] + 0.2 + 1, align=BASE)
    seat_z = magnet[1] + 0.2
    solid_magnet = Cylinder(magnet[0] / 2, magnet[1], align=BASE)
    base, cap = r * ROOT2 + sunk + 2.0, max(apex, gap + seat_z) + 2.0

    # Hertz contact of a ball on a flat, for the six contacts under the magnets' pull (steel taken as rigid).
    force = pull / 6 * ROOT2
    stiff = youngs / (1 - 0.38 ** 2)
    pressure = (6 * force * stiff ** 2 / (pi ** 3 * r ** 2)) ** (1 / 3)
    return Connector(
        "ball coupling",
        Half(Pos(0, 0, -base) * Cylinder(edge, base, align=BASE), UP, cut=_sum(seats) + Pos(0, 0, -seat_z) * disc),
        Half(Cylinder(edge, cap, align=BASE), DOWN,
             cut=_sum(grooves) + Pos(0, 0, -1) * Cylinder(edge + 1, 1 + gap, align=BASE) + Pos(0, 0, gap - 1) * disc),
        slide(z=apex + 2), holds=((1, 0, 0), (0, 1, 0), (0, 0, -1)),
        hardware={**{f"ball {i}": b for i, b in enumerate(balls, 1)},
                  "magnet A": Pos(0, 0, -seat_z) * solid_magnet, "magnet B": Pos(0, 0, gap + 0.2) * solid_magnet},
        notes={"contact pressure MPa": round(pressure), "magnets apart mm": round(gap + 0.4, 2)})


def _sum(parts: list[Part]) -> Part:
    total = parts[0]
    for part in parts[1:]:
        total = total + part
    return total
