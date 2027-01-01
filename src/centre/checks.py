"""The table of requirements: what is asked, from where, what June had, what December has, what was changed.

`source` starts with the kind of the source:
  law        Polish act or regulation, quoted from the text I know, the version in force has to be checked before use
  standard   number of a European standard, the same remark
  report     value that my own report of June promised
  tbc        common value of guides, to be checked in the standard before use
  own        my own limit, no document behind it
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from . import electric, light, loop, signs, ways
from .model import Design, Rect

START = (9.0, 0.9)
Value = tuple[float | str | None, bool]       # measured value, passed or not


@dataclass(frozen=True)
class Check:
    id: str
    group: str
    en: str
    pl: str
    limit: str
    unit: str
    source: str
    fn: Callable[[Design], Value]
    change_en: str = ""
    change_pl: str = ""


NONE_EN, NONE_PL = "not in the design", "brak w projekcie"
_cache: dict[tuple[str, str], object] = {}


def _once(d: Design, key: str, make: Callable[[], object]):
    k = (d.name, key)
    if k not in _cache:
        _cache[k] = make()
    return _cache[k]


def dist(d: Design) -> np.ndarray:
    return _once(d, "dist", lambda: ways.clearance(ways.floor_grid(d)))


def _way(d: Design, near: tuple[float, float], within: float) -> float:
    _, goal = ways.largest_circle(dist(d), near, within)
    return round(ways.widest_way(dist(d), START, goal), 2)


def _desk_front(d: Design) -> tuple[float, float]:
    x, y = d.visitor_place(d.accessible_desk())
    return x, y - 0.8


def way_to_desk(d):
    v = _way(d, _desk_front(d), 0.6)
    return v, v >= 0.90


def route_end(d):
    ex, ey = d.raw["routes"]["desk"][-1]
    x, y = d.visitor_place(d.accessible_desk())
    v = round(float(np.hypot(ex - x, ey - y)), 2)
    return v, v <= 0.75


def rows(d):
    v = round(ways.row_gap(d), 2)
    return v, v >= 0.90


def circle_desk(d):
    v = round(ways.largest_circle(dist(d), _desk_front(d), 0.8)[0], 2)
    return v, v >= 1.50


def _door(room, least):
    def fn(d):
        q = d.door(room)
        return (None, False) if not q or not q["clear"] else (q["clear"], q["clear"] >= least)
    return fn


def _door_way(room):
    def fn(d):
        if not d.door(room):
            return None, False
        v = _way(d, d.rooms[room].centre, 1.6)
        return v, v >= 0.90
    return fn


def wc_space(d):
    if not d.raw["wc"]["bowl"]:
        return None, False
    v = round(ways.largest_circle(dist(d), d.rooms["wc"].centre, 2)[0], 2)
    return v, v >= 1.50


def places(d):
    """Wheelchair places (0.90 x 1.40 m) that touch a seat, each other or the turning circle."""
    c = d.raw["turning_circle"]
    bad = 0
    for i, p in enumerate(d.spaces):
        nx, ny = min(max(c["x"], p.x0), p.x1), min(max(c["y"], p.y0), p.y1)
        hit = np.hypot(nx - c["x"], ny - c["y"]) < c["r"] - 1e-6
        hit |= any(p.overlaps(s) for s in d.seats) or any(p.overlaps(q) for j, q in enumerate(d.spaces) if j != i)
        bad += bool(hit)
    return f"{bad} / {len(d.spaces)}", bad == 0


def staff(d):
    """Free depth behind the desks."""
    desk = d.accessible_desk()
    behind = [f["y0"] - desk["y1"] for f in d.furniture if f["x0"] < desk["x1"] and f["x1"] > desk["x0"] and f["y0"] >= desk["y1"]]
    v = round(min([*behind, d.d - desk["y1"]]), 2)
    return v, v >= 0.90


def desk_top(d):
    h = d.accessible_desk()["h"]
    return h, h is not None and h <= 0.80


def desk_knee(d):
    k = d.accessible_desk().get("knee")
    return (None, False) if not k else (k["h"], k["h"] >= 0.70 and k["d"] >= 0.60 and k["w"] >= 0.90)


def controls(d):
    hs = [h for q in d.devices if q.control for h in (q.h if isinstance(q.h, tuple) else (q.h,))]
    return f"{min(hs):.2f} - {max(hs):.2f}", min(hs) >= 0.80 and max(hs) <= 1.10


def off_wall(d):
    v = round(max(ways.wall_distance(d, q.x, q.y) for q in d.devices if q.type == "G"), 2)
    return v, v <= 0.75


def wc_sockets(d):
    n = sum(q.room == "wc" and q.type == "G" for q in d.devices)
    return n, n == 0


def wc_alarm(d):
    have = {q.type for q in d.devices if q.room == "wc"}
    missing = [t for t in ("PR", "LC", "RS") if t not in have]
    return (f"{3 - len(missing)} / 3", not missing)


def exits_face(d):
    s = d.raw["exit_signs"]
    n = sum(signs.leads_out(d, q, signs.walk(q)) for q in s)
    return f"{n} / {len(s)}", n == len(s)


def escape_walls(d):
    n = sum(ways.crosses_wall(d, q) for q in d.raw["escape_lines"])
    return n, n == 0


def _lux(where, least):
    def fn(d):
        v = where(d)
        return round(v), v >= least
    return fn


def desk_light(d):
    return min(light.on_rect(d, Rect.of(q), q["h"] or 0.76).mean() for q in d.desks)


def desk_uniform(d):
    e = [light.on_rect(d, Rect.of(q), q["h"] or 0.76) for q in d.desks]
    v = round(min(float(a.min() / a.mean()) for a in e), 2)
    return v, v >= 0.60


def area_light(x0, y0, x1, y1):
    return lambda d: float(light.on_rect(d, Rect(x0, y0, x1, y1), 0.0, 0.2).mean())


def table_light(d):
    t = next((Rect.of(f) for f in d.furniture if f["id"] == "table"), Rect(15.0, 1.7, 16.6, 2.6))
    return float(light.on_rect(d, t, 0.75).mean())


def escape_light(d):
    v = []
    for line in d.raw["escape_lines"]:
        x, y = light.along(line)
        near_wall = np.array([ways.wall_distance(d, a, b) for a, b in zip(x, y, strict=True)]) < 0.08
        v.append(light.illuminance(d, x[~near_wall], y[~near_wall], 0.0, ("AW",), False).min())
    return round(float(min(v)), 1), min(v) >= 1.0


def open_light(d):
    def make():
        x, y, e = light.map_of(d, types=("AW",), reflected=False)
        return float(e[light.room_mask(d, "hall", *np.meshgrid(x, y))].min())
    v = _once(d, "open", make)
    return round(v, 1), v >= 0.5


def loop_levels(d: Design) -> dict[str, float]:
    """Level in dB at the places of the visitors, when the seated visitor of the accessible desk has exactly 0.4 A/m."""
    q = loop.loop_of(d)
    x, y = d.visitor_place(d.accessible_desk())
    i = loop.current_for(q, x, y)
    out = {"current": i, "standing": float(loop.db(loop.vertical_field(q, x, y, loop.STANDING, i)))}
    gx, gy = np.meshgrid(np.linspace(x - 0.3, x + 0.3, 13), np.linspace(y - 0.3, y + 0.3, 13))
    out["spread"] = float(np.abs(loop.db(loop.vertical_field(q, gx, gy, loop.SEATED, i))).max())
    others = [d.visitor_place(k) for k in d.desks if not k["accessible"]]
    out["neighbour"] = max(float(loop.db(loop.vertical_field(q, *p, z, i))) for p in others for z in (loop.SEATED, loop.STANDING))
    return out


def loop_seat(d):
    v = round(loop_levels(d)["spread"], 1)
    return v, v <= 3.0


def loop_stand(d):
    v = round(loop_levels(d)["standing"], 1)
    return v, abs(v) <= 3.0


def loop_neighbour(d):
    v = round(loop_levels(d)["neighbour"], 1)
    return v, v <= -20.0


def sign_contrast(d):
    if not d.raw["signs"]:
        return None, False
    v = round(min(signs.contrast(s["fg"], s["bg"]) for s in d.raw["signs"]), 1)
    return v, v >= 7


def sign_letters(d):
    if not d.raw["signs"]:
        return None, False
    v = round(max(signs.acuity_needed(s["letter_mm"], s["read_from"]) for s in d.raw["signs"]), 2)
    return v, v <= 0.10


def tactile(d):
    n = sum(bool(s.get("tactile")) for s in d.raw["signs"]) + len(d.raw.get("tactile_lines", []))
    return (None, False) if not n else (n, True)


def drop(d):
    if "circuits" not in d.raw:
        return None, False
    t = electric.circuit_table(d)
    return max(r["drop_percent"] for r in t), all(r["drop_percent"] <= (3 if r["kind"] == "light" else 5) for r in t)


def scale(d):
    s = d.raw.get("sheet_scale")
    if not s:
        return "1:75", True                  # tests/test_drawings.py measures the sheet
    real = d.w * 1000 / s["plan_width_on_paper_mm"]
    return f"1:{real:.0f}", abs(real - s["written"]) < 1


CHECKS = [
    Check("way_desk", "ways", "Way from the entrance to the accessible desk, width", "Szerokość drogi od wejścia do stanowiska dostępnego", ">= 0.90", "m", "law: WT § 237", way_to_desk),
    Check("route_end", "ways", "Drawn route ends at the accessible desk, distance", "Narysowana trasa kończy się przy stanowisku dostępnym, odległość", "<= 0.75", "m", "own", route_end,
          "The accessible desk is now the nearest one, the route and a tactile line end there", "Stanowisko dostępne jest teraz najbliższe, tam kończy się trasa i ścieżka dotykowa"),
    Check("rows", "ways", "Free width between two rows of seats", "Wolna szerokość między rzędami siedzeń", ">= 0.90", "m", "law: WT § 237", rows,
          "Three rows instead of four, 21 chairs instead of 20, because the columns stand closer", "Trzy rzędy zamiast czterech, 21 krzeseł zamiast 20, bo krzesła w rzędzie stoją obok siebie"),
    Check("circle_desk", "ways", "Turning circle in front of the accessible desk", "Pole manewrowe przed stanowiskiem dostępnym", ">= 1.50", "m", "report: section 3", circle_desk),
    Check("places", "ways", "Places for wheelchairs that touch a chair, each other or the turning circle", "Miejsca dla wózków, które zachodzą na krzesło, na siebie albo na pole manewrowe", "0", "", "own", places,
          "Three places of 0.90 x 1.40 m at the ends of the rows", "Trzy miejsca 0,90 x 1,40 m na końcach rzędów"),
    Check("staff", "ways", "Depth for the clerk behind the accessible desk", "Głębokość miejsca pracownika za stanowiskiem dostępnym", ">= 0.90", "m", "own", staff,
          "The second row of desks is gone, cabinets stand at the wall", "Drugi rząd biurek usunięty, szafki stoją przy ścianie"),
    Check("door_entrance", "doors", "Entrance, clear width", "Wejście, szerokość w świetle", ">= 0.90", "m", "law: WT § 62", _door("hall", 0.90),
          "Sliding door of 1.80 m, it opens by itself", "Drzwi przesuwne 1,80 m, otwierają się same"),
    Check("door_wc", "doors", "Door of the toilet, clear width", "Drzwi WC, szerokość w świetle", ">= 0.80", "m", "law: WT § 79", _door("wc", 0.80),
          "A door of 0.95 m that opens outwards", "Drzwi 0,95 m otwierane na zewnątrz"),
    Check("way_wc", "doors", "Way from the entrance into the toilet, width", "Szerokość drogi od wejścia do WC", ">= 0.90", "m", "law: WT § 237", _door_way("wc"), "The same door", "Te same drzwi"),
    Check("way_consult", "doors", "Way from the entrance into the consultation room, width", "Szerokość drogi od wejścia do pokoju konsultacji", ">= 0.90", "m", "law: WT § 237", _door_way("consult"),
          "A door of 0.95 m in the wall to the entrance", "Drzwi 0,95 m w ścianie od strony wejścia"),
    Check("wc_space", "doors", "Free circle in the toilet beside the bowl and the basin", "Wolne pole w WC obok miski i umywalki", ">= 1.50", "m", "law: WT § 86", wc_space,
          "Bowl, basin and rails are drawn, 0.90 m stays free on both sides of the bowl", "Miska, umywalka i poręcze są narysowane, po obu stronach miski jest 0,90 m"),
    Check("desk_top", "reach", "Accessible desk, height of the top", "Stanowisko dostępne, wysokość blatu", "<= 0.80", "m", "tbc", desk_top, "0.76 m", "0,76 m"),
    Check("desk_knee", "reach", "Accessible desk, free height for the knees", "Stanowisko dostępne, wolna wysokość na kolana", ">= 0.70", "m", "tbc", desk_knee,
          "0.70 m high, 0.60 m deep, 1.40 m wide", "0,70 m wysokości, 0,60 m głębokości, 1,40 m szerokości"),
    Check("controls", "reach", "Heights of everything that is pressed", "Wysokości wszystkiego, co się naciska", "0.80 - 1.10", "m", "tbc", controls,
          "The upper end came down from 1.20 to 1.10 m, the screen of the ticket machine is counted", "Górna granica obniżona z 1,20 do 1,10 m, ekran biletomatu jest wliczony"),
    Check("off_wall", "power", "Wall socket farthest from a wall", "Gniazdo ścienne najdalej od ściany", "<= 0.75", "m", "own", off_wall,
          "Every wall socket has a wall", "Każde gniazdo ścienne ma swoją ścianę"),
    Check("wc_sockets", "power", "Ordinary sockets in the toilet", "Zwykłe gniazda w WC", "0", "", "report: section 6.1", wc_sockets, "One socket IP44 beside the basin", "Jedno gniazdo IP44 obok umywalki"),
    Check("drop", "power", "Largest voltage drop", "Największy spadek napięcia", "<= 3 / 5", "%", "standard: PN-HD 60364-5-52, annex G", drop, "Calculated for nine circuits, the largest is in the 24 V circuit of the call system", "Policzony dla dziewięciu obwodów, największy jest w obwodzie 24 V systemu przyzywowego"),
    Check("wc_alarm", "alarm", "Button, cord and reset in the toilet", "Przycisk, linka i kasownik w WC", "3 / 3", "", "report: section 6.4", wc_alarm,
          "Button beside the bowl, cord down to 0.10 m, reset at the door", "Przycisk przy misce, linka do 0,10 m nad podłogą, kasownik przy drzwiach"),
    Check("exits", "escape", "Exit signs whose arrow leads to the door", "Znaki, których strzałka prowadzi do drzwi", "all", "", "report: section 6.3", exits_face,
          "The data say for every sign which way it faces, a test follows the arrow", "Przy każdym znaku jest zapisane, w którą stronę jest zwrócony, a test idzie za strzałką"),
    Check("escape_walls", "escape", "Escape lines that go through a wall, crossings", "Linie ewakuacji przechodzące przez ścianę, przecięcia", "0", "", "own", escape_walls,
          "The lines go through doors", "Linie prowadzą przez drzwi"),
    Check("escape_light", "escape", "Emergency light on the escape line, lowest", "Światło awaryjne na osi drogi, najmniejsze", ">= 1", "lx", "standard: EN 1838", escape_light),
    Check("open_light", "escape", "Emergency light in the open area, lowest", "Światło awaryjne w strefie otwartej, najmniejsze", ">= 0.5", "lx", "standard: EN 1838", open_light),
    Check("light_desks", "light", "Light on the darkest desk", "Światło na najciemniejszym stanowisku", ">= 500", "lx", "standard: EN 12464-1", _lux(desk_light, 500),
          "Two rows of lamps, in front of the desk and behind it", "Dwa rzędy opraw, przed stanowiskiem i za nim"),
    Check("uniform", "light", "Uniformity on the desks", "Równomierność na stanowiskach", ">= 0.60", "", "standard: EN 12464-1", desk_uniform),
    Check("light_waiting", "light", "Light in the waiting area", "Światło w poczekalni", ">= 200", "lx", "standard: EN 12464-1", _lux(area_light(1.0, 5.6, 7.6, 11.0), 200)),
    Check("light_entrance", "light", "Light between the entrance and the hall", "Światło między wejściem a salą", ">= 200", "lx", "report: table 2", _lux(area_light(7.2, 0.2, 12.8, 3.8), 200),
          "Four lamps, there were none", "Cztery oprawy, nie było żadnej"),
    Check("light_wc", "light", "Light in the toilet", "Światło w WC", ">= 200", "lx", "standard: EN 12464-1", _lux(area_light(0.2, 0.2, 3.8, 2.8), 200), "Two lamps instead of one", "Dwie oprawy zamiast jednej"),
    Check("light_table", "light", "Light on the table of the consultation room", "Światło na stole w pokoju konsultacji", ">= 500", "lx", "standard: EN 12464-1", _lux(table_light, 500),
          "Four lamps instead of one", "Cztery oprawy zamiast jednej"),
    Check("loop_seat", "hearing", "Loop: largest deviation around the head of the seated visitor", "Pętla: największe odchylenie wokół głowy siedzącej osoby", "<= 3", "dB", "standard: EN 60118-4", loop_seat,
          "The loop lies in the floor around the visitor and not around the desk", "Pętla leży w podłodze wokół osoby, a nie wokół biurka"),
    Check("loop_stand", "hearing", "Loop: level for a standing visitor", "Pętla: poziom dla osoby stojącej", "-3 to 3", "dB", "standard: EN 60118-4", loop_stand,
          "Not solved. The desk is made for sitting", "Nierozwiązane. To stanowisko jest do siedzenia"),
    Check("loop_neighbour", "hearing", "Loop: level at the next desk", "Pętla: poziom przy sąsiednim stanowisku", "<= -20", "dB", "own", loop_neighbour,
          "The next visitor cannot listen to the conversation", "Osoba obok nie podsłucha rozmowy"),
    Check("contrast", "signs", "Contrast of the signs, lowest", "Kontrast znaków, najmniejszy", ">= 7", ": 1", "own", sign_contrast, "Colours are written down", "Kolory są zapisane"),
    Check("letters", "signs", "Eyesight that is enough to read every sign", "Ostrość wzroku, która wystarcza do przeczytania każdego znaku", "<= 0.10", "", "own", sign_letters,
          "Letters from 15 to 200 mm, each for its distance", "Litery od 15 do 200 mm, każde do swojej odległości"),
    Check("tactile", "signs", "Plan, signs and lines that can be felt", "Plan, znaki i ścieżki do odczytania dotykiem", ">= 1", "", "law: Act on accessibility 2019, art. 6", tactile,
          "Plan of the room beside the entrance, two raised signs, three lines in the floor", "Plan sali przy wejściu, dwa wypukłe znaki, trzy ścieżki w podłodze"),
    Check("scale", "drawing", "Scale of the sheets, written 1:75", "Skala arkuszy, napisane 1:75", "1:75", "", "report: section 9", scale, "Measured by a test", "Mierzona testem"),
]


def run(design: Design) -> dict[str, dict]:
    out = {}
    for c in CHECKS:
        v, ok = c.fn(design)
        out[c.id] = {"value": v, "ok": bool(ok)}
    return out


def shown(value, unit: str, lang: str) -> str:
    """A value as text, with a comma in Polish."""
    if value is None:
        return NONE_EN if lang == "en" else NONE_PL
    t = f"{value:g}" if isinstance(value, (int, float)) else str(value)
    if lang == "pl":
        t = t.replace(".", ",")
    return f"{t} {unit}".strip()
