"""What every connector returns: both halves drawn as they sit when joined, with the clearance, the hardware, the way
they go together and small test pieces, all from one definition."""
from __future__ import annotations

from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field, replace
from math import sqrt
from typing import Literal

from build123d import Align, Box, Location, Part, Plane, Pos, Vector, extrude, Polygon

UP, DOWN, ALONG_Y = (0.0, 0.0, 1.0), (0.0, 0.0, -1.0), (0.0, 1.0, 0.0)
BIG = 1000.0


@dataclass(frozen=True)
class Half:
    """One side of a connector. add: fuse to the part; cut: take off it first. up: the direction, in the joint's frame,
    that must point up in print; its clearances are compensated for that. stub: the smallest body that carries this
    half, for test pieces."""

    stub: Part
    up: tuple[float, float, float]
    add: Part | None = None
    cut: Part | None = None

    def on(self, part: Part) -> Part:
        """The part with this half built into it."""
        if self.cut is not None:
            part = part - self.cut
        return part if self.add is None else part + self.add

    def in_print(self, shape: Part) -> Part:
        """A shape of this half turned the way it prints, standing on z = 0."""
        return _on_bed(shape, self.up)


@dataclass(frozen=True)
class Connector:
    """A joint between part A and part B, in the joint's frame: the mating plane is z = 0, A's material lies below it
    and B's above, unless the connector says otherwise. Both halves are drawn joined, so one Location places both.

    hardware: bought items in place, by name. loose: printed loose items in place, by name, with their print
    direction. path(t): where B is on its way in, from t = 0 (apart) to 1 (home). holds: directions in which B can't
    leave home; holds_turn: nor turn about z. notes: what was worked out for these sizes (strain, force, screw).
    clearance_in: the half whose cut carries the clearance. one_print: both halves print together, as assembled."""

    name: str
    a: Half
    b: Half
    path: Callable[[float], Location]
    holds: tuple[tuple[float, float, float], ...]
    holds_turn: bool = True
    hardware: dict[str, Part] = field(default_factory=dict)
    loose: dict[str, tuple[Part, tuple[float, float, float]]] = field(default_factory=dict)
    notes: dict[str, float | str] = field(default_factory=dict)
    clearance_in: Literal["A", "B"] = "B"
    one_print: bool = False

    def placed(self, location: Location) -> Connector:
        """The connector somewhere else on the model. Print directions turn with it; `path` stays in the joint's
        frame and is wrapped, so that `path(t) * part_b` still moves B."""
        turn = Location(location)
        turn.position = (0, 0, 0)

        def direction(v):
            return tuple((turn * Pos(*v)).position)

        def half(h: Half) -> Half:
            return Half(location * h.stub, direction(h.up), None if h.add is None else location * h.add,
                        None if h.cut is None else location * h.cut)
        return replace(self, a=half(self.a), b=half(self.b), holds=tuple(direction(v) for v in self.holds),
                       path=lambda t: location * self.path(t) * location.inverse(),
                       hardware={n: location * s for n, s in self.hardware.items()},
                       loose={n: (location * s, direction(up)) for n, (s, up) in self.loose.items()})

    def split(self, part: Part) -> tuple[Part, Part]:
        """Cut one part in two at the joint's mating plane (z = 0) and join the pieces with this connector. What the
        connector adds stays inside the part's own outline. For a connector still in the joint's frame: move the part
        to the joint, split, and move the pieces back."""
        below = part & Pos(0, 0, -BIG / 2) * Box(BIG, BIG, BIG)
        above = part & Pos(0, 0, BIG / 2) * Box(BIG, BIG, BIG)
        pieces = []
        for half, piece in ((self.a, below), (self.b, above)):
            if half.cut is not None:
                piece = piece - half.cut
            pieces.append(piece if half.add is None else piece + (part & half.add))
        return pieces[0], pieces[1]

    def joined(self) -> list[tuple[str, Part]]:
        """The test pieces and everything between them, assembled: for a picture or an interference check."""
        return [("A", self.a.on(self.a.stub)), ("B", self.b.on(self.b.stub)),
                *((n, s) for n, (s, _) in self.loose.items()), *self.hardware.items()]


def fit_test(make: Callable[[float], Connector], clearances: Sequence[float], gap: float = 4.0) -> list[tuple[str, Part]]:
    """The smallest prints that settle a connector's clearance: the half that carries it once per clearance, with 1, 2,
    3 ... grooves in its side, the other half and the loose items once. In print orientation, side by side on z = 0.
    A connector that prints assembled comes whole, once per clearance.

        pieces = fit_test(lambda c: dovetail(clearance=c), (0.1, 0.2, 0.3))"""
    connectors = [make(c) for c in clearances]
    first = connectors[0]
    groups: list[list[tuple[str, Part]]] = []           # the pieces of a group keep their places to each other
    if first.one_print:
        for i, (c, value) in enumerate(zip(connectors, clearances), 1):
            parts = c.joined()
            down = -min(shape.bounding_box().min.Z for _, shape in parts)
            groups.append([(f"{name}{i} clearance {value:g}", _marked(Pos(0, 0, down) * shape, i if name == "A" else 0))
                           for name, shape in parts])
    else:
        varied = first.clearance_in
        other = "A" if varied == "B" else "B"
        half = getattr(first, other.lower())
        groups.append([(other, half.in_print(half.on(half.stub)))])
        for i, (c, value) in enumerate(zip(connectors, clearances), 1):
            half = getattr(c, varied.lower())
            groups.append([(f"{varied}{i} clearance {value:g}", _marked(half.in_print(half.on(half.stub)), i))])
        groups += [[(name, _on_bed(shape, up))] for name, (shape, up) in first.loose.items()]

    laid, x = [], 0.0
    for group in groups:
        boxes = [shape.bounding_box() for _, shape in group]
        left, right = min(b.min.X for b in boxes), max(b.max.X for b in boxes)
        middle = (min(b.min.Y for b in boxes) + max(b.max.Y for b in boxes)) / 2
        laid += [(name, Pos(x - left, -middle, 0) * shape) for name, shape in group]
        x += right - left + gap
    return laid


# ==============================================================================
# Helpers the connectors share
# ==============================================================================

def _on_bed(shape: Part, up: Iterable[float]) -> Part:
    z = Vector(*up)
    x = Vector(1, 0, 0) if abs(z.X) < 0.9 else Vector(0, 1, 0)
    turned = Plane(origin=(0, 0, 0), x_dir=x - z * x.dot(z), z_dir=z).location.inverse() * shape
    return Pos(0, 0, -turned.bounding_box().min.Z) * turned


def _marked(piece: Part, count: int) -> Part:
    """Grooves up the whole height of the piece's front (-y) side: they show from above and in any light."""
    box = piece.bounding_box()
    middle = (box.min.X + box.max.X) / 2
    for i in range(count):
        x = middle + (i - (count - 1) / 2) * 2.4
        piece = piece - Pos(x, box.min.Y, box.min.Z - 1) * Box(1.0, 1.6, box.size.Z + 2,
                                                             align=(Align.CENTER, Align.CENTER, Align.MIN))
    return piece


def prism_y(points: Iterable[tuple[float, float]], y0: float, y1: float) -> Part:
    """An outline given as (x, z), from y0 to y1."""
    plane = Plane(origin=(0, y0, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0))
    return extrude(plane * Polygon(*points, align=None), y1 - y0, dir=(0, 1, 0))


def prism_x(points: Iterable[tuple[float, float]], x0: float, x1: float) -> Part:
    """An outline given as (y, z), from x0 to x1."""
    plane = Plane(origin=(x0, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    return extrude(plane * Polygon(*points, align=None), x1 - x0, dir=(1, 0, 0))


def slide(x: float = 0, y: float = 0, z: float = 0) -> Callable[[float], Location]:
    """B comes in along a straight line, starting (x, y, z) away from home."""
    return lambda t: Pos(x * (1 - t), y * (1 - t), z * (1 - t))


ROOT2 = sqrt(2)
