import numpy as np
import pytest

from centre import light
from centre.model import DECEMBER, JUNE, Rect, load


def test_point_under_a_small_lamp():
    """A small cosine lamp gives flux / (pi h^2) directly below."""
    e = light.lambert(np.array(0.0), np.array(0.0), 0.0, 0, 0, 2.0, 0.01, 0.01, 1000)
    assert e == pytest.approx(1000 / (np.pi * 4), rel=1e-4)


def test_all_the_light_arrives_on_a_large_floor():
    v = np.arange(-50, 50, 0.2) + 0.1
    e = light.lambert(*np.meshgrid(v, v), 0.0, 0, 0, 3.0, 1.2, 0.3, 3200)
    assert e.sum() * 0.04 == pytest.approx(3200, rel=0.01)


def test_square_lamp_against_the_view_factor():
    """View factor of a point below the corner of a parallel rectangle, a textbook formula, four corners put together."""
    a, h = 0.6, 1.0
    x = a / h
    corner = 1 / (2 * np.pi) * 2 * x / np.sqrt(1 + x * x) * np.arctan(x / np.sqrt(1 + x * x))
    e = light.lambert(np.array(0.0), np.array(0.0), 0.0, 0, 0, h, 2 * a, 2 * a, 1000, (40, 40))
    assert e == pytest.approx(4 * corner * 1000 / (2 * a) ** 2, rel=1e-3)


def test_walls_stop_the_light():
    """The hall gets nothing from a lamp of a small room, and a small room has no way into the sum of the hall."""
    d = load(JUNE)
    d.raw["luminaires"] = [{"type": "L3", "at": [[2.0, 1.4]]}]
    e = light.illuminance(d, np.array([2.0, 2.0]), np.array([1.4, 4.0]))
    assert e[0] > 50 and e[1] == 0


def test_shadow_of_a_small_room():
    d = load(DECEMBER)
    ok = light._visible(d, "hall", 1.0, 5.0, np.array([1.0, 9.0, 12.0]), np.array([8.0, 0.5, 5.0]))
    assert ok.tolist() == [True, False, True]


def test_june_is_dark_at_the_entrance():
    june, december = (light.on_rect(load(p), Rect(7.2, 0.2, 12.8, 3.8), 0.0).mean() for p in (JUNE, DECEMBER))
    assert june < 0.5 * december
