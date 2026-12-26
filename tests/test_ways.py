import numpy as np
import pytest

from centre import ways
from centre.model import DECEMBER, JUNE, load


def corridor(gap):
    free = np.ones((200, 300), bool)                     # 4 x 6 m
    c = round(gap / ways.CELL)
    free[:, 140:160] = False
    free[60 : 60 + c, 140:160] = True
    return ways.clearance(free)


@pytest.mark.parametrize("gap", [0.60, 0.80, 0.90, 1.20])
def test_width_of_a_known_gap(gap):
    assert ways.widest_way(corridor(gap), (1, 2), (5, 2)) == pytest.approx(gap, abs=0.04)


def test_closed_wall_means_no_way():
    free = np.ones((200, 300), bool)
    free[:, 140:160] = False
    assert ways.widest_way(ways.clearance(free), (1, 2), (5, 2)) == 0


def test_circle_in_an_empty_room():
    d, (x, y) = ways.largest_circle(ways.clearance(np.ones((200, 300), bool)), (3, 2), 1)
    assert d == pytest.approx(4, abs=0.04) and y == pytest.approx(2, abs=0.03)


def test_june_has_no_door_to_the_toilet():
    d = load(JUNE)
    dist = ways.clearance(ways.floor_grid(d))
    assert ways.widest_way(dist, (9, 0.9), (2, 1.5)) == 0


def test_every_drawn_route_of_december_has_090():
    """Not only a way exists: the line on the sheet itself keeps 0.45 m to everything."""
    d = load(DECEMBER)
    dist = ways.clearance(ways.floor_grid(d))
    for name, line in d.raw["routes"].items():
        for p, q in zip(line, line[1:], strict=False):
            for t in np.linspace(0, 1, 60):
                x, y = p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])
                if y > 0.45 and not (name == "waiting" and x < 8.0) and not (name == "desk" and y > 6.2):   # the ends are places to stop
                    assert dist[int(y / ways.CELL), int(x / ways.CELL)] >= 0.43, (name, x, y)


def test_nothing_overlaps_in_december():
    from centre.model import Rect

    d = load(DECEMBER)
    things = [*d.seats, *d.spaces, *(Rect.of(q) for q in [*d.desks, *d.furniture]), *(Rect.of(v) for v in d.raw["wc"].values())]
    for i, a in enumerate(things):
        for b in things[i + 1 :]:
            inner = Rect(b.x0 + 0.001, b.y0 + 0.001, b.x1 - 0.001, b.y1 - 0.001)
            assert not a.overlaps(inner), (a, b)


def test_wheelchair_in_front_of_the_ticket_machine():
    """The screen looks to the way and a circle of 1.50 m in front of it touches nothing."""
    from centre.model import FACING

    d = load(DECEMBER)
    m = next(f for f in d.furniture if f["id"] == "ticket machine")
    nx, ny = FACING[m["faces"]]
    x, y = (m["x0"] + m["x1"]) / 2 + nx * ((m["x1"] - m["x0"]) / 2 + 0.76), (m["y0"] + m["y1"]) / 2 + ny * ((m["y1"] - m["y0"]) / 2 + 0.76)
    dist = ways.clearance(ways.floor_grid(d))
    assert dist[int(y / ways.CELL), int(x / ways.CELL)] >= 0.75 - ways.CELL
    screen = next(q for q in d.devices if q.type == "BT")
    assert screen.control and screen.h == (0.80, 1.10) and (screen.x, screen.y) == (m["x0"], pytest.approx((m["y0"] + m["y1"]) / 2))


def test_switches_of_small_rooms_are_beside_the_handle():
    d = load(DECEMBER)
    checked = 0
    for q in d.devices:
        if q.type not in ("S", "RS") or q.room == "hall":
            continue
        door = d.door(q.room)
        along, across = (q.x, q.y) if door["wall"] == "h" else (q.y, q.x)
        assert across == door["at"]
        gap = along - door["to"] if door["hinge"] == "from" else door["from"] - along
        assert 0.2 <= gap <= 0.6, q
        checked += 1
    assert checked == 2
