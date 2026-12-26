import math

import pytest

from centre import signs
from centre.model import DECEMBER, JUNE, load


@pytest.mark.parametrize(("faces", "arrow", "way"), [("up", "right", (-1, 0)), ("up", "left", (1, 0)), ("up", "up", (0, -1)), ("left", "right", (0, -1)), ("right", "left", (0, -1)), ("down", "right", (1, 0))])
def test_direction_of_an_arrow_on_a_wall(faces, arrow, way):
    assert signs.walk({"faces": faces, "arrow": arrow}) == pytest.approx(way)


def test_all_exit_signs_of_december_lead_out():
    d = load(DECEMBER)
    assert all(signs.leads_out(d, s, signs.walk(s)) for s in d.raw["exit_signs"])


def test_june_is_wrong_in_both_ways_of_reading():
    d = load(JUNE)
    s = d.raw["exit_signs"]
    assert sum(signs.leads_out(d, q, signs.walk(q)) for q in s) == 4
    assert sum(signs.leads_out(d, q, signs.on_plan(q)) for q in s) == 2


def test_contrast_has_the_known_ends():
    assert signs.contrast("#000000", "#ffffff") == pytest.approx(21)
    assert signs.contrast("#777777", "#ffffff") == pytest.approx(4.48, abs=0.01)
    assert signs.contrast("#123456", "#123456") == 1


def test_line_of_the_eye_chart():
    """The letter of acuity 1.0 for 6 m is 8.7 mm high."""
    assert signs.smallest_letter(6, 1.0) == pytest.approx(8.73, abs=0.01)
    assert signs.acuity_needed(87.3, 6) == pytest.approx(0.1, abs=0.001)
    assert math.isclose(signs.smallest_letter(6, 0.1), 10 * signs.smallest_letter(6, 1.0))
