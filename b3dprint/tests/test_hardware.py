"""The parts library's solids match their sizes and frames."""
from math import sqrt

import pytest

from b3dprint import hardware as hw


@pytest.mark.parametrize("nut", [hw.M2_HEX_NUT, hw.M3_HEX_NUT, hw.M4_HEX_NUT, hw.M5_HEX_NUT])
def test_hex_nut_solid(nut):
    bb = nut.solid().bounding_box()
    assert (bb.size.X, bb.size.Y, bb.size.Z) == (pytest.approx(nut.af * 2 / sqrt(3)), pytest.approx(nut.af),
                                                 pytest.approx(nut.thickness))
    assert bb.center().Z == pytest.approx(0)


def test_the_measured_m2_nut():
    assert (hw.M2_HEX_NUT.af, hw.M2_HEX_NUT.thickness) == (3.86, 1.46)
    assert "measured" in hw.M2_HEX_NUT.source


def test_square_nut_washer_bearing_solids():
    assert hw.M4_SQUARE_NUT.solid().bounding_box().size.X == pytest.approx(6.8)
    assert hw.M4_FENDER_WASHER.solid().bounding_box().size.X == pytest.approx(16)
    assert hw.BEARING_623.solid().bounding_box().size.Z == pytest.approx(4)
    assert hw.BEARING_623.thickness == 4


@pytest.mark.parametrize("screw", [hw.M3_CAP_SCREW, hw.M3_CSK_SCREW, hw.M4_BUTTON_SCREW])
def test_screw_solid_points_down_from_z0(screw):
    s = screw.solid(10)
    bb = s.bounding_box()
    assert s.is_valid
    assert bb.min.Z == pytest.approx(-10, abs=0.02)
    assert bb.max.Z == pytest.approx(0 if screw.head == "countersunk" else screw.head_h)
