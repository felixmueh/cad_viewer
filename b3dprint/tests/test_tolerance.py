"""The tolerance profile: off by default, the A8 calibration reproduced, the global setting and its scope."""
import warnings
from dataclasses import replace

import pytest

from b3dprint import tolerance
from b3dprint.tolerance import ANET_A8_PLA, NOMINAL, Profile


@pytest.fixture(autouse=True)
def nominal_profile():
    """Every test starts and ends with the default profile, whatever another test set."""
    tolerance.set_profile(NOMINAL)
    yield
    tolerance.set_profile(NOMINAL)


def test_compensation_is_off_by_default():
    assert tolerance.current() is NOMINAL
    p = tolerance.current()
    assert (p.hole_z(3.4), p.hole_h(3.4), p.flat(5.5), p.bridged(2.4), p.countersink(5.9)) == (3.4, 3.4, 5.5, 2.4, 5.9)


# The A8's modelled sizes as its original helper computed them (vertical, horizontal, flat), checked once against it.
A8_REFERENCE = {1.5: (2.07, 1.95, 1.8), 2.0: (2.55, 2.45, 2.3), 2.5: (3.03, 2.95, 2.8), 3.0: (3.51, 3.45, 3.3),
                3.4: (3.906, 3.85, 3.7), 4.5: (4.99, 4.95, 4.8), 6.0: (6.46, 6.45, 6.3), 8.0: (8.4285, 8.45, 8.3),
                10.0: (10.39701, 10.45, 10.3), 16.4: (16.69622, 16.85, 16.7)}


@pytest.mark.parametrize("d", sorted(A8_REFERENCE))
def test_a8_profile_reproduces_the_calibration(d):
    vertical, horizontal, flat = A8_REFERENCE[d]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")              # 1.5 mm is under the calibrated range
        assert ANET_A8_PLA.hole_z(d) == pytest.approx(vertical, abs=1e-5)
    assert ANET_A8_PLA.hole_h(d) == pytest.approx(horizontal)
    assert ANET_A8_PLA.flat(d) == pytest.approx(flat)


@pytest.mark.parametrize("d", [2.0, 2.7, 3.4, 5.0, 6.0, 9.0])
def test_printed_size_inverts_the_compensation(d):
    p = ANET_A8_PLA
    assert p.printed_hole_z(p.hole_z(d)) == pytest.approx(d)
    assert p.printed_hole_h(p.hole_h(d)) == pytest.approx(d)
    assert p.printed_flat(p.flat(d)) == pytest.approx(d)


def test_a8_warns_under_its_calibrated_range():
    with pytest.warns(UserWarning, match="under the calibrated"):
        ANET_A8_PLA.hole_z(1.5)


def test_a_profile_without_a_table_adds_its_offset():
    p = Profile("plain", hole_z_offset=0.4)
    assert p.hole_z(4.0) == pytest.approx(4.4)
    assert p.printed_hole_z(4.4) == pytest.approx(4.0)


def test_set_profile_returns_the_previous_one_and_using_restores_it():
    assert tolerance.set_profile(ANET_A8_PLA) is NOMINAL
    assert tolerance.current() is ANET_A8_PLA
    with tolerance.using(NOMINAL):
        assert tolerance.current() is NOMINAL
    assert tolerance.current() is ANET_A8_PLA
    with pytest.raises(RuntimeError):
        with tolerance.using(NOMINAL):
            raise RuntimeError
    assert tolerance.current() is ANET_A8_PLA
    with pytest.raises(TypeError):
        tolerance.set_profile("A8")


@pytest.mark.parametrize("z, below, above", [(0.0, 0.0, 0.0), (0.1, 0.0, 0.2), (0.2, 0.2, 0.2), (7.43, 7.4, 7.6),
                                             (7.6, 7.6, 7.6), (7.6000001, 7.6, 7.6)])
def test_layer_grid_with_equal_layers(z, below, above):
    assert NOMINAL.layer_tops(z) == (pytest.approx(below), pytest.approx(above))


def test_layer_grid_follows_a_thicker_first_layer():
    p = replace(NOMINAL, first_layer_height=0.35, layer_height=0.2)
    assert p.snap_up(0.3) == pytest.approx(0.35)
    assert p.snap_up(0.4) == pytest.approx(0.55)
    assert p.snap_down(1.0) == pytest.approx(0.95)
