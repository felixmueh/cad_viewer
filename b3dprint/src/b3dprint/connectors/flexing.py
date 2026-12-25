"""Connectors that flex or turn: snap pin, clip, bayonet, and a hinge printed in place.

How the snaps are made to last in plastic, which creeps under a constant bend:
- At home nothing is bent. The prongs stand free in their socket; they flex only on the way in or out.
- The load runs straight: from a flat shoulder of the socket into the barb and along the prong, not through its bend.
- The prongs' length follows from the strain the plastic takes, so a stiffer plastic gets longer prongs.
- The prongs lie flat in print: they bend along the layers, not across them.
"""
# UNTESTED marks: checked in CAD only (overlap, way in, hold). When one has been printed, replace its mark with the
# printer, plastic, sizes, date and result.
from __future__ import annotations

from dataclasses import dataclass
from math import cos, degrees, radians, sin, sqrt, tan

from build123d import Align, Axis, Box, Cone, Cylinder, Part, Plane, Polygon, Pos, Rot, revolve

from .. import tolerance
from .pattern import ALONG_Y, DOWN, UP, Connector, Half, prism_y, slide

BASE = (Align.CENTER, Align.CENTER, Align.MIN)
WALL = 2.4                  # mm of material a test piece leaves round a connector
EPS = 0.01
FRICTION = 0.3              # plastic on plastic, for the force notes only


@dataclass(frozen=True)
class Plastic:
    """strain_often: the bending strain a prong may see each time it is opened. strain_once: when it snaps in once and
    stays. youngs: MPa, for the force notes. Design values, not yet tested on a print of ours."""

    name: str
    strain_often: float
    strain_once: float
    youngs: float


# Published snap-fit strains for printed parts differ up to threefold (PLA 0.5 to 3 %, PETG 1.5 to 5 %, PA12 3 to 6 %,
# searched 2026-12-25), and none of the tables names a measurement. These are the cautious end for joints that are
# opened often; once-only is that / 0.6, the ratio Covestro's snap-fit guide gives. Youngs: Bambu's flexural values for
# PLA and PETG; PA12 is a rough value for room humidity.
PLA = Plastic("PLA", 0.008, 0.013, 2750)
PETG = Plastic("PETG", 0.015, 0.025, 2050)
PA12 = Plastic("PA12", 0.030, 0.050, 1300)


# ==============================================================================
# The prongs and their socket, shared by the snap pin and the clip
# ==============================================================================

@dataclass(frozen=True)
class _Prongs:
    """Two prongs that point along +z from z = 0, side by side in x, thick in y."""

    width: float            # over both prongs
    thick: float            # along y, up in print
    prong: float            # one prong's thickness, in the direction it bends
    catch: float            # how far a barb stands out
    clearance: float        # total, prongs in socket
    play: float             # along z at home, between barb and shoulder
    release: float          # barb's holding face against the pull: 90 locks, 45 lets go
    strain: float

    @property
    def bend(self) -> float:
        """How far each prong's end moves in to pass the socket's mouth, at most: the clearance takes a little off it,
        which is left out so that one pin fits sockets of any clearance (`fit_test`)."""
        return self.catch

    @property
    def length(self) -> float:
        """The prong's free length up to the barb: a cantilever strained to the limit at its root."""
        return sqrt(1.5 * self.prong * self.bend / self.strain)

    @property
    def slot(self) -> float:
        return self.width - 2 * self.prong

    @property
    def lean(self) -> float:
        return 0.0 if self.release >= 90 else self.catch / tan(radians(self.release))

    @property
    def tip(self) -> float:
        return self.length + self.lean + 0.4 + (self.catch + 0.4) / tan(radians(30))

    def check(self, name: str) -> None:
        if self.catch - self.clearance / 2 <= 0.1:
            raise ValueError(f"{name}: a catch of {self.catch} mm hardly passes a clearance of {self.clearance} mm")
        if self.slot < 2 * self.bend + 0.4:
            raise ValueError(f"{name}: the prongs meet before the barbs pass; make it at least "
                             f"{2 * self.prong + 2 * self.bend + 0.4:.1f} mm wide")

    def solid(self) -> Part:
        w, zb, c = self.width / 2, self.length, self.catch
        side = [(w - self.prong, -EPS), (w, -EPS), (w, zb), (w + c, zb + self.lean), (w + c, zb + self.lean + 0.4),
                (w - 0.4, self.tip), (w - self.prong, self.tip)]
        half = prism_y(side, -self.thick / 2, self.thick / 2)
        # A round slot foot: a sharp one would start the crack.
        r = self.slot / 2
        foot = Box(self.slot + 2 * EPS, self.thick, r, align=BASE) - Pos(0, 0, r) * Rot(90, 0, 0) * Cylinder(r, self.thick + 1)
        return half + Rot(0, 0, 180) * half + foot

    def socket(self) -> Part:
        """The room to cut for the prongs: a channel, and behind its shoulders the pocket the barbs spring into."""
        p = tolerance.current()
        w = p.flat(self.width + self.clearance) / 2
        out = w + self.catch
        zb, deep = self.length - self.play, self.tip + 0.5
        t = p.flat(self.thick + self.clearance) / 2
        outline = [(-w, -1), (w, -1), (w, zb), (out, zb + self.lean), (out, deep), (-out, deep), (-out, zb + self.lean), (-w, zb)]
        return prism_y(outline, -t, t)

    def notes(self, plastic: Plastic) -> dict[str, float | str]:
        # Force to bend one prong's end, then along the ramp with friction, for both prongs.
        side = plastic.youngs * self.thick * self.prong ** 3 * self.bend / (4 * self.length ** 3)

        def along(angle: float) -> float | None:
            steep = tan(radians(angle))
            return None if FRICTION * steep >= 1 else 2 * side * (FRICTION + steep) / (1 - FRICTION * steep)
        out = along(self.release) if self.release < 90 else None
        return {"plastic": plastic.name, "strain % going in": round(100 * self.strain, 2), "strain % at home": 0.0,
                "prong length": round(self.length, 1), "depth needed": round(self.tip + 0.5, 1),
                "push in N (rough)": round(along(30)), "pull out N (rough)": "locked" if out is None else round(out)}

    def block(self) -> tuple[float, float, float]:
        """The least body round a socket: x, y, z."""
        return (self.width + self.clearance + 2 * self.catch + 2 * WALL, self.thick + self.clearance + 2 * WALL,
                self.tip + 0.5 + WALL)


# UNTESTED (2026-12-25): never printed. Check on the first print: the prongs survive going in, both barbs spring out
# behind their shoulders, and how much play is left.
def snap_pin(width: float = 8.0, thick: float = 5.0, prong: float = 1.6, catch: float = 0.7, clearance: float = 0.3,
             play: float = 0.1, release: float = 90.0, plastic: Plastic = PETG) -> Connector:
    """A loose pin with prongs at both ends that snaps into the same socket in A and B. It prints lying flat, so it is
    strong whichever way the parts print; the sockets are the same cut in both.

    release: 90 locks for good (one-time strain); less than 70 can be pulled apart again. The pin's solid middle takes
    the sideways load. play: along the pin, per end."""
    often = release < 70
    ends = _Prongs(width, thick, prong, catch, clearance, play, release,
                   plastic.strain_often if often else plastic.strain_once)
    ends.check("snap_pin")
    middle = 2.0            # solid on each side of the mating plane, so that no slot crosses the sheared section
    up = Pos(0, 0, middle) * ends.solid()
    pin = up + Rot(0, 180, 0) * up + Box(width, thick, 2 * middle + 2 * EPS)
    socket = Pos(0, 0, middle) * ends.socket() + _entry(ends, middle)
    x, y, z = ends.block()
    body = Box(x, y, z + middle, align=BASE)
    return Connector("snap pin", Half(Rot(0, 180, 0) * body, UP, cut=Rot(0, 180, 0) * socket), Half(body, DOWN, cut=socket),
                     slide(z=ends.tip + middle + 2), holds=((1, 0, 0), (0, 1, 0), (0, 0, 1), (0, 0, -1)),
                     loose={"pin": (pin, ALONG_Y)}, notes=ends.notes(plastic))


def _entry(ends: _Prongs, depth: float) -> Part:
    p = tolerance.current()
    return Pos(0, 0, -1) * Box(p.flat(ends.width + ends.clearance), p.flat(ends.thick + ends.clearance), depth + 1 + EPS, align=BASE)


# UNTESTED (2026-12-25): never printed. Check on the first print: the force to open it, and the prongs after some
# fifty openings.
def clip(width: float = 10.0, thick: float = 5.0, prong: float = 1.6, catch: float = 0.8, clearance: float = 0.3,
         play: float = 0.1, release: float = 45.0, plastic: Plastic = PETG) -> Connector:
    """Two prongs on B that snap into a socket in A: for a cover that comes off again and again. B prints with the
    prongs lying flat (y up). release: the barbs' angle against the pull; 45 lets go by hand, 90 stays locked."""
    ends = _Prongs(width, thick, prong, catch, clearance, play, release,
                   plastic.strain_often if release < 70 else plastic.strain_once)
    ends.check("clip")
    x, y, z = ends.block()
    down = Rot(0, 180, 0)
    return Connector("clip", Half(down * Box(x, y, z, align=BASE), UP, cut=down * ends.socket()),
                     Half(Pos(0, (y - thick) / 2, 0) * Box(x, y, 3.0, align=BASE), ALONG_Y, add=down * ends.solid()),
                     slide(z=ends.tip + 2), holds=((1, 0, 0), (0, 1, 0), (0, 0, 1), (0, 0, -1)), notes=ends.notes(plastic),
                     clearance_in="A")


# ==============================================================================
# Bayonet: a cap that goes on with a short turn
# ==============================================================================

# UNTESTED (2026-12-25): never printed. Check on the first print: the click can be felt, the bumps don't shear off, and
# the 45 deg faces print clean without support.
def bayonet(od: float = 30.0, wall: float = 2.4, lug: float = 1.6, lugs: int = 3, turn: float = 40.0,
            clearance: float = 0.4, play: float = 0.15, click: float = 0.2) -> Connector:
    """A neck with lugs on A, a cap with slots on B: push on, turn, and it clicks. The lugs' holding faces and the
    slots' lie at 45 deg, so neither half needs support, and pulling centres the cap.

    od, wall: the neck. lug: how far the lugs stand out. turn: degrees from the slots to home. clearance: total across
    the diameter. play: along the axis at home. click: how far a small bump reaches into each lug's way."""
    r, wide, start = od / 2, 24.0, 3.0
    p = tolerance.current()
    grow = (clearance + p.hole_z(od) - od) / 2
    end = start + lug + 1.2             # the lugs' top
    height = end + 1.0                  # the neck's
    margin = 2.0                        # deg between a lug and the end of its channel
    if turn < wide + 2 * margin or turn + wide + 2 * margin > 360 / lugs - 5:
        raise ValueError(f"bayonet: turn must lie between {wide + 2 * margin:.0f} and "
                         f"{360 / lugs - 5 - wide - 2 * margin:.0f} deg for {lugs} lugs")

    def sector(points, first: float, last: float) -> Part:
        """An outline given as (radius, z), turned about the axis from one angle to another."""
        return Rot(0, 0, first) * revolve(Plane.XZ * Polygon(*points, align=None), Axis.Z, last - first)

    one = sector([(r - 0.5, start - 0.5), (r + lug, start + lug), (r + lug, end), (r - 0.5, end)], -wide / 2, wide / 2)
    around = [Rot(0, 0, i * 360 / lugs) for i in range(lugs)]
    neck = Pos(0, 0, -EPS) * (Cylinder(r, height + EPS, align=BASE) - Cylinder(r - wall, height + 1, align=BASE))
    for a in around:
        neck = neck + a * one

    outer, floor = r + lug + grow, height + 0.3
    first, last = -wide / 2 - margin, wide / 2 + margin
    # The holding face, moved toward the mating plane by the play and by what the wider bore costs a 45 deg face.
    low = start - play - grow
    channel = [(r - 1, low - 1), (outer, start + lug - play), (outer, floor), (r - 1, floor)]
    room = Pos(0, 0, -1) * Cylinder(r + grow, floor + 1, align=BASE)
    for a in around:
        room = room + a * sector([(r - 1, -1), (outer, -1), (outer, floor), (r - 1, floor)], first - turn, last - turn)
        room = room + a * sector(channel, first - turn, last)
        # The bump stays standing in the channel just behind the lug at home.
        at = radians(-wide / 2 - _arc_degrees(1.6, outer))
        reach = r + lug - click         # the bump's inner side: this far into the lug's circle
        bump = Pos((reach + 0.8) * cos(at), (reach + 0.8) * sin(at), 0) * Cylinder(0.8, floor, align=BASE)
        room = room - a * bump
    cap_r = outer + WALL
    return Connector(
        "bayonet",
        Half(Pos(0, 0, -3) * (Cylinder(cap_r, 3, align=BASE) - Cylinder(r - wall, 3, align=BASE)), UP, add=neck),
        Half(Cylinder(cap_r, floor + WALL, align=BASE), DOWN, cut=room),
        lambda t: Pos(0, 0, max(0.0, 1 - 2 * t) * (height + 2)) * Rot(0, 0, turn * min(1.0, 2 - 2 * t)),
        holds=((1, 0, 0), (0, 1, 0), (0, 0, 1), (0, 0, -1)),
        notes={"turn deg": turn, "strain % at the click": round(100 * click / outer, 2)})


def _arc_degrees(length: float, radius: float) -> float:
    """The angle an arc of this length covers."""
    return degrees(length / radius)


# ==============================================================================
# Hinge printed in place
# ==============================================================================

# UNTESTED (2026-12-25): never printed. Check on the first print: the bushings don't bond to the leaves, the hinge turns
# freely from the first fold, and the cones hold.
def hinge(length: float = 40.0, barrel: float = 8.0, leaf: float = 3.0, knuckles: int = 5, bushing: float | None = 0.9,
          gap: float = 0.35) -> Connector:
    """A hinge that comes off the bed assembled, its leaves flat: A's leaf lies at y < 0, B's at y > 0, the axis along x
    at z = 0, the bed at z = -barrel / 2. path(0) is folded shut, path(1) flat.

    bushing: the cones turn in bushings this thick, printed with the second hotend in a plastic that doesn't bond to
    the leaves' (PETG in PLA). They stay in and fill the gap, so the hinge has hardly any play; at least two lines wide,
    because their walls stand upright. None: one plastic, with `gap` round the cones and the play that comes with it."""
    r = barrel / 2
    room = gap if bushing is None else bushing
    if bushing is not None and bushing < 0.8:
        raise ValueError("hinge: a bushing thinner than 0.8 mm can't be printed as two lines of a 0.4 nozzle")
    if leaf > r:
        raise ValueError("hinge: leaves thicker than half the barrel can't fold shut")
    if knuckles < 3 or knuckles % 2 == 0:
        raise ValueError("hinge: use an odd number of knuckles, three or more, so that A holds both ends")
    each = (length - (knuckles - 1) * room) / knuckles
    foot = r - 1.2                      # the cones' radius at B's faces, leaving A a rim round them
    tall = foot - 0.8
    if each < tall + room + 1.2:
        raise ValueError(f"hinge: knuckles of {each:.1f} mm are too short for the cones; use fewer or a longer hinge")

    along = lambda x, shape: Pos(x, 0, 0) * Rot(0, 90, 0) * shape          # a solid built along z, turned onto x
    solid = {"A": None, "B": None}
    cones, hollows = None, None
    for i in range(knuckles):
        x = -length / 2 + i * (each + room)
        side = "A" if i % 2 == 0 else "B"
        y = -1 if side == "A" else 1
        knuckle = along(x, Cylinder(r, each, align=BASE))
        knuckle = knuckle + Pos(x + each / 2, y * (r + gap + 0.5) / 2, -r + leaf / 2) * Box(each, r + gap + 0.5, leaf)
        solid[side] = knuckle if solid[side] is None else solid[side] + knuckle
        if side == "B":
            cone = Cone(foot, foot - tall, tall, align=BASE)
            # Moved out by the room at the faces, and grown so that the 45 deg flanks are as far apart as well.
            wider = room * sqrt(2) - room
            hollow = Cone(foot + wider, foot + wider - tall, tall, align=BASE)
            pair = along(x + each, cone) + Pos(x, 0, 0) * Rot(0, -90, 0) * cone
            holes = along(x + each + room, hollow) + Pos(x - room, 0, 0) * Rot(0, -90, 0) * hollow
            cones = pair if cones is None else cones + pair
            hollows = holes if hollows is None else hollows + holes
    knuckles_a, knuckles_b = solid["A"] - hollows, solid["B"] + cones
    clear = along(-length / 2 - EPS, Cylinder(r + gap, length + 2 * EPS, align=BASE))
    loose = {}
    if bushing is not None:
        loose["bushings"] = (along(-length / 2, Cylinder(r, length, align=BASE)) - knuckles_a - knuckles_b, UP)
    wide = 14.0
    plate = lambda y: Pos(0, y * (r + wide) / 2, -r + leaf / 2) * Box(length, r + wide, leaf)
    return Connector("hinge", Half(plate(-1), UP, add=knuckles_a, cut=clear), Half(plate(1), UP, add=knuckles_b, cut=clear),
                     lambda t: Rot(180 * (1 - t), 0, 0), holds=((1, 0, 0), (0, 1, 0), (0, 0, 1), (0, 0, -1)), loose=loose,
                     notes={"play mm (rough)": gap if bushing is None else 0.1, "knuckle": round(each, 1)}, one_print=True)
