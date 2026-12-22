"""Hardware with measured sizes: nuts, screws, washers, bearings.

The parts library, kept apart from the printing features: plain frozen dataclasses with the sizes of the parts
actually in the drawer, plus `solid()` for assemblies. Features take these objects (`nut_pocket_z_up(M3_HEX_NUT)`);
a part not listed here is one line, e.g. `HexNut("M6", thread=6, af=10.0, thickness=5.0, source="DIN 934")`.

`source` says where each size comes from: "measured <date>" for a part measured with calipers, or the norm for a
nominal size not yet measured. Replace a nominal size once the part is measured.

Solids, in each part's own frame:
- nuts and washers: axis Z, centred on the origin (z from -thickness/2 to +thickness/2); a hex nut has two
  corners on the X axis (flats facing +-Y), a square nut its sides along X and Y; the thread is a plain bore;
- screws: axis Z, pointing down (-Z); z = 0 is the head's bearing face (under a cap or button head) or the head's
  top (a countersunk head); the length is the norm's (under the head, or overall for countersunk);
- bearings: axis Z, centred on the origin.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import sqrt
from typing import Literal

from build123d import Align, Box, Cone, Cylinder, Part, Pos, RegularPolygon, extrude

_MIN = (Align.CENTER, Align.CENTER, Align.MIN)


# ==============================================================================
# Kinds of hardware
# ==============================================================================

@dataclass(frozen=True)
class HexNut:
    name: str
    thread: float           # nominal thread diameter
    af: float               # across flats
    thickness: float
    source: str = ""

    @property
    def across_corners(self) -> float:
        return 2 * self.af / sqrt(3)

    def solid(self) -> Part:
        body = extrude(RegularPolygon(self.af / 2, 6, major_radius=False), self.thickness)
        return Pos(0, 0, -self.thickness / 2) * (body - Cylinder(self.thread / 2, self.thickness, align=_MIN))


@dataclass(frozen=True)
class SquareNut:
    name: str
    thread: float
    side: float
    thickness: float
    source: str = ""

    def solid(self) -> Part:
        return Box(self.side, self.side, self.thickness) - Cylinder(self.thread / 2, self.thickness)


@dataclass(frozen=True)
class Washer:
    name: str
    id: float
    od: float
    thickness: float
    source: str = ""

    def solid(self) -> Part:
        return Cylinder(self.od / 2, self.thickness) - Cylinder(self.id / 2, self.thickness)


@dataclass(frozen=True)
class Bearing:
    name: str
    id: float
    od: float
    width: float
    source: str = ""

    @property
    def thickness(self) -> float:
        """The width along the axis (the name the pause pockets use for any round insert)."""
        return self.width

    def solid(self) -> Part:
        return Cylinder(self.od / 2, self.width) - Cylinder(self.id / 2, self.width)


@dataclass(frozen=True)
class Screw:
    name: str
    thread: float
    head: Literal["cap", "button", "countersunk"]
    head_d: float
    head_h: float           # for a countersunk head: the cone's height, (head_d - thread) / 2 for 90 deg
    clearance: float        # the clearance hole (ISO 273 medium unless noted)
    source: str = ""

    def solid(self, length: float) -> Part:
        if self.head == "countersunk":
            cone_h = (self.head_d - self.thread) / 2
            head = Pos(0, 0, -cone_h) * Cone(self.thread / 2, self.head_d / 2, cone_h, align=_MIN)
            return head + Pos(0, 0, -length) * Cylinder(self.thread / 2, length - cone_h + 0.01, align=_MIN)
        head = Cylinder(self.head_d / 2, self.head_h, align=_MIN)
        return head + Pos(0, 0, -length) * Cylinder(self.thread / 2, length + 0.01, align=_MIN)


# ==============================================================================
# The parts in use
# ==============================================================================

# Nuts
M2_HEX_NUT = HexNut("M2 hex nut", 2.0, af=3.86, thickness=1.46, source="measured 2026-12-22")
M3_HEX_NUT = HexNut("M3 hex nut DIN 934", 3.0, af=5.5, thickness=2.4,
                    source="across flats measured 2026-12-08; thickness DIN 934 nominal")
M4_HEX_NUT = HexNut("M4 hex nut DIN 934", 4.0, af=7.0, thickness=3.2, source="DIN 934 nominal")
M5_HEX_NUT = HexNut("M5 hex nut DIN 934", 5.0, af=8.0, thickness=4.0, source="DIN 934 nominal")
M4_SQUARE_NUT = SquareNut("M4 square nut (assortment)", 4.0, side=6.8, thickness=3.2, source="measured 2026-12-18")
M4_SQUARE_NUT_DIN557 = SquareNut("M4 square nut DIN 557", 4.0, side=7.0, thickness=3.2, source="DIN 557 nominal")

# Screws (clearance holes ISO 273 medium: M2 2.4, M3 3.4, M4 4.5, M5 5.5)
M2_CAP_SCREW = Screw("M2 DIN 912", 2.0, "cap", head_d=3.8, head_h=2.0, clearance=2.4, source="DIN 912 nominal")
M3_CAP_SCREW = Screw("M3 DIN 912", 3.0, "cap", head_d=5.5, head_h=3.0, clearance=3.4, source="DIN 912 nominal")
M3_CSK_SCREW = Screw("M3 countersunk DIN 7991 / ISO 10642", 3.0, "countersunk", head_d=5.5, head_h=1.25,
                     clearance=3.4, source="head measured 5.5 on 2026-12-08 (DIN 7991 says 6.0), 90 deg")
M4_CAP_SCREW = Screw("M4 DIN 912", 4.0, "cap", head_d=7.0, head_h=4.0, clearance=4.5, source="DIN 912 nominal")
M4_BUTTON_SCREW = Screw("M4 ISO 7380-1", 4.0, "button", head_d=7.6, head_h=2.2, clearance=4.5,
                        source="ISO 7380-1 nominal")
M5_CAP_SCREW = Screw("M5 DIN 912", 5.0, "cap", head_d=8.5, head_h=5.0, clearance=5.5, source="DIN 912 nominal")

# Washers
M3_WASHER = Washer("M3 washer DIN 125", 3.2, 7.0, 0.5, source="DIN 125 nominal")
M4_FENDER_WASHER = Washer("M4 large washer 4.3 x 16 x 1", 4.3, 16.0, 1.0, source="seller's size")

# Bearings
BEARING_623 = Bearing("623", 3.0, 10.0, 4.0, source="nominal")
BEARING_688 = Bearing("688", 8.0, 16.0, 5.0, source="nominal")
BEARING_6805 = Bearing("6805", 25.0, 37.0, 7.0, source="nominal")
