import numpy as np
import pytest

from centre import checks, loop
from centre.model import DECEMBER, load

SQUARE = loop.Loop(-1.0, -0.8, 1.0, 0.8)


def test_centre_of_a_rectangle_against_the_closed_formula():
    a, b = 2.0, 1.6
    assert loop.vertical_field(SQUARE, 0, 0, 0) == pytest.approx(2 * np.hypot(a, b) / (np.pi * a * b))


@pytest.mark.parametrize("z", [0.0, 0.4, 1.2, 1.7])
def test_axis_against_the_textbook_formula(z):
    a, b = 1.0, 0.8                                       # half sides
    d = np.sqrt(a * a + b * b + z * z)
    assert loop.vertical_field(SQUARE, 0, 0, z) == pytest.approx(a * b / (np.pi * d) * (1 / (a * a + z * z) + 1 / (b * b + z * z)))


@pytest.mark.parametrize("p", [(0.3, 0.2, 1.2), (2.4, 0.1, 1.2), (-1.7, 1.9, 0.5), (0.0, 0.0, 1.7)])
def test_formula_against_the_sum_of_short_pieces(p):
    assert loop.vertical_field(SQUARE, *p) == pytest.approx(loop.summed_field(SQUARE, *p), rel=1e-5)


def test_flux_through_a_plane():
    """What goes up inside comes down outside. What is missing on a plane of 120 x 120 m is the far field of a dipole, m sqrt(2) / (pi L)."""
    v = np.arange(-60, 60, 0.1) + 0.05
    h = loop.vertical_field(SQUARE, *np.meshgrid(v, v), 1.0)
    assert h.sum() * 0.01 == pytest.approx(3.2 * np.sqrt(2) / (np.pi * 60), rel=0.01)


def test_far_away_it_is_a_dipole():
    far = float(loop.vertical_field(SQUARE, 0, 0, 40.0))
    assert far == pytest.approx(2 * 3.2 / (4 * np.pi * 40**3), rel=0.01)


def test_two_turns_double_the_field_and_current_is_found():
    two = loop.Loop(-1, -0.8, 1, 0.8, turns=2)
    assert loop.vertical_field(two, 0.2, 0, 1.2) == pytest.approx(2 * loop.vertical_field(SQUARE, 0.2, 0, 1.2))
    i = loop.current_for(two, 0.2, 0.1)
    assert loop.vertical_field(two, 0.2, 0.1, 1.2, i) == pytest.approx(0.4)
    assert loop.db(0.4) == pytest.approx(0) and loop.db(0.04) == pytest.approx(-20)


def test_neighbour_cannot_listen():
    assert checks.loop_levels(load(DECEMBER))["neighbour"] < -20
