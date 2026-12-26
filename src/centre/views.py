"""Views of the walls with the heights of everything on them, and two people who have to reach it."""
from __future__ import annotations

from .model import FACING, Design, Rect
from .plan import COLOUR, GREEN, TEAL
from .svg import GREY, INK, Svg, n

LOW, HIGH = 0.80, 1.10       # band for everything that is pressed


class Wall:
    """One wall seen from the front. `axis` h: a wall along x at y = at, v: along y at x = at. `look` is where the viewer looks."""

    def __init__(self, svg: Svg, design: Design, ox: float, oy: float, axis: str, at: float, lo: float, hi: float, look: str, lang: str, scale: float = 50):
        self.s, self.d, self.ox, self.oy, self.k, self.lang = svg, design, ox, oy, 1000 / scale, lang
        self.axis, self.at, self.lo, self.hi, self.look = axis, at, lo, hi, look
        fx, fy = FACING[look]
        rx, ry = fy, -fx                                    # the right hand of the viewer on the plan
        self.flip = (rx if axis == "h" else ry) < 0
        self.height = design.raw["room"]["h"]

    def u(self, v: float) -> float:
        return self.ox + ((self.hi - v) if self.flip else (v - self.lo)) * self.k

    def z(self, h: float) -> float:
        return self.oy + (self.height - h) * self.k

    def num(self, v: float) -> str:
        return f"{v:.2f}" if self.lang == "en" else f"{v:.2f}".replace(".", ",")

    def box(self, a: float, b: float, z0: float, z1: float, **kw):
        x0, x1 = sorted((self.u(a), self.u(b)))
        self.s.rect(x0, self.z(z1), x1 - x0, (z1 - z0) * self.k, **kw)

    def draw(self, title: str, people: tuple[tuple[str, float], ...] = ()):
        s, k = self.s, self.k
        w, h = (self.hi - self.lo) * k, self.height * k
        s.rect(self.ox, self.oy, w, h, fill="#faf8f3", stroke=None)
        s.rect(self.ox, self.z(HIGH), w, (HIGH - LOW) * k, fill="#cfeceb", stroke=None)
        s.rect(self.ox, self.oy + h, w, 1.6, fill="#2d3138", stroke=None)
        s.rect(self.ox, self.oy, w, h, sw=0.3)
        s.text(self.ox, self.oy - 2, title, 3, True)
        for z in (LOW, HIGH):
            s.text(self.ox + w + 0.8, self.z(z) + 0.8, self.num(z), 2, fill=TEAL)
        self._doors()
        self._objects()
        for kind, where in people:
            (self.seated if kind == "seated" else self.standing)(where)
        self._devices()
        self._signs()

    def _doors(self):
        for q in self.d.doors:
            if q["wall"] != self.axis or abs(q["at"] - self.at) > 0.01 or not self.lo <= q["from"] <= self.hi:
                continue
            self.box(q["from"] - 0.06, q["to"] + 0.06, 0, q["h"] + 0.06, fill="#2d3138", stroke=None)
            glass = q["kind"] == "sliding"
            self.box(q["from"], q["to"], 0, q["h"], fill="#dff1f5" if glass else "#e9d3ae", stroke=None)
            if glass:
                m = (q["from"] + q["to"]) / 2
                self.s.line([(self.u(m), self.z(0)), (self.u(m), self.z(q["h"]))], sw=0.3)
                for z in (0.95, 1.45):                       # stripes that make the glass visible
                    self.box(q["from"], q["to"], z, z + 0.1, fill="#f2c230", stroke=None)
            else:
                x = q["to"] - 0.08
                self.box(x - 0.13, x, 0.98, 1.0, fill=INK, stroke=None)
            self.s.text((self.u(q["from"]) + self.u(q["to"])) / 2, self.z(0.12), self.num(q["clear"]), 2.2, anchor="middle")

    def _objects(self):
        s, k, q = self.s, self.k, self.d.raw["wc"]
        if self.axis == "h" and self.at == 0 and self.lo < 1.2:
            b = Rect.of(q["bowl"])
            cx = (b.x0 + b.x1) / 2
            self.box(cx - 0.2, cx + 0.2, 0.46, 0.95, fill="#ffffff", stroke=GREY)
            s.path(f"M{n(self.u(cx) - 0.19 * k)} {n(self.z(0.46))}h{n(0.38 * k)}l{n(-0.08 * k)} {n(0.40 * k)}h{n(-0.22 * k)}z", fill="#ffffff", stroke=INK, sw=0.2)
            for dx in (-0.35, 0.35):
                self.box(cx + dx - 0.02, cx + dx + 0.02, 0.0, 0.80, fill=None, stroke=GREY, dash="0.8 0.6")
                self.box(cx + dx - 0.03, cx + dx + 0.03, 0.72, 0.80, fill=TEAL, stroke=None)
            w = Rect.of(q["basin"])
            self.box(w.x0, w.x1, 0.70, 0.84, fill="#ffffff", stroke=INK, sw=0.2, rx=0.5)
            self.box(w.x1 - 0.03, w.x1, 1.0, 1.9, fill="#bfe3ea", stroke=INK, sw=0.12)

    def desk(self, q: dict):
        """Front of a service desk."""
        s = self.s
        self.box(q["x0"], q["x1"], q["h"] - 0.04, q["h"], fill="#b98a4b", stroke=INK, sw=0.15)
        if q["accessible"]:
            for x in (q["x0"], q["x1"] - 0.06):
                self.box(x, x + 0.06, 0, q["h"] - 0.04, fill="#e6cfa5", stroke=INK, sw=0.15)
            s.line([(self.u(q["x0"] + 0.25), self.z(0)), (self.u(q["x0"] + 0.25), self.z(q["knee"]["h"]))], sw=0.18, stroke=TEAL)
            s.text(self.u(q["x0"] + 0.25) + 0.8, self.z(0.3), self.num(q["knee"]["h"]), 2.2, True, TEAL)
        else:
            self.box(q["x0"] + 0.04, q["x1"] - 0.04, 0, q["h"] - 0.04, fill="#e6cfa5", stroke=INK, sw=0.15)
        s.text(self.u(q["x1"]) - 0.4, self.z(q["h"]) - 0.8, self.num(q["h"]), 2.2, True, anchor="end")

    def _on(self, x: float, y: float) -> float | None:
        a, b = (x, y) if self.axis == "h" else (y, x)
        return a if abs(b - self.at) < 0.02 and self.lo <= a <= self.hi else None

    def _faces_me(self, x: float, y: float) -> bool:
        """Devices inside a small room are not visible from the hall."""
        fx, fy = FACING[self.look]
        px, py = x - 0.15 * fx, y - 0.15 * fy
        want = self.d.room_of((self.lo + self.hi) / 2 - 0.15 * fx, self.at - 0.15 * fy) if self.axis == "h" else self.d.room_of(self.at - 0.15 * fx, (self.lo + self.hi) / 2)
        return self.d.room_of(px, py) == want

    def _devices(self):
        s = self.s
        for q in self.d.devices:
            a = self._on(q.x, q.y)
            if a is None or q.type == "VD" or (q.room == "wc" and self.lo > 3.9) or (q.type == "RS" and self.look != "up") or (q.type == "LA" and self.look == "up"):
                continue
            if q.type in ("RS",) and not self._faces_me(q.x, q.y):
                continue
            c = COLOUR[q.type]
            s.rect(self.u(a) - 1.5, self.z(q.h) - 1.5, 3, 3, fill="#ffffff", stroke=c, sw=0.35, rx=0.3)
            s.text(self.u(a), self.z(q.h) + 0.7, q.type, 1.9, True, c, "middle")
            s.text(self.u(a), self.z(q.h) + 3.9, self.num(q.h), 2, fill=c, anchor="middle", halo="#faf8f3")
        cord = next(q for q in self.d.devices if q.type == "LC")
        if self.axis == "h" and self.at == 0 and self.lo <= cord.x <= self.hi:
            s.line([(self.u(cord.x), self.z(self.height)), (self.u(cord.x), self.z(cord.h))], stroke=COLOUR["LC"], sw=0.35)
            for z in (0.12, 0.95):
                s.circle(self.u(cord.x), self.z(z), 0.9, fill="#ffffff", stroke=COLOUR["LC"], sw=0.4)
            s.text(self.u(cord.x) + 1.6, self.z(0.10) - 0.4, "LC " + self.num(cord.h), 2, fill=COLOUR["LC"], halo="#faf8f3")

    def _signs(self):
        s = self.s
        for q in self.d.raw["exit_signs"]:
            a = self._on(q["x"], q["y"])
            fx, fy = FACING[self.look]
            if a is None or FACING[q["faces"]] != (-fx, -fy):
                continue
            w = 2 * q["height_mm"] / 1000
            self.box(a - w / 2, a + w / 2, q["h"] - w / 4, q["h"] + w / 4, fill=GREEN, stroke=None)
            r = {"right": 0, "down": 90, "left": 180, "up": -90}[q["arrow"]]
            s.raw(f'<g transform="translate({n(self.u(a))} {n(self.z(q["h"]))}) rotate({r}) scale({n(w * self.k / 8)})">')
            s.line([(-1.5, 0), (1.4, 0)], stroke="#ffffff", sw=0.5)
            s.line([(0.4, -1), (1.45, 0), (0.4, 1)], stroke="#ffffff", sw=0.5)
            s.raw("</g>")
            s.text(self.u(a), self.z(q["h"]) + w / 4 * self.k + 2.4, self.num(q["h"]), 2, fill=GREEN, anchor="middle", halo="#faf8f3")
        for q in self.d.raw["signs"]:
            a = self._on(q["x"], q["y"])
            if a is not None and self.look != "up" and q["id"] in ("toilet", "consultation"):
                self.box(a - q["w"] / 2, a + q["w"] / 2, q["h"] - q["d"] / 2, q["h"] + q["d"] / 2, fill=q["bg"], stroke=None)
                s.text(self.u(a), self.z(q["h"]) + 0.6, "WC" if q["id"] == "toilet" else "i", 2.4, True, q["fg"], "middle")
                s.text(self.u(a), self.z(q["h"] + q["d"] / 2) - 0.8, self.num(q["h"]), 2, anchor="middle", halo="#faf8f3")

    def seated(self, at: float, colour: str = "#5b7fa6"):
        """A person in a wheelchair seen from behind, with the largest reach to the front."""
        s, k, x = self.s, self.k, self.u(at)
        for dx in (-0.29, 0.29):
            s.rect(x + (dx - 0.03) * k, self.z(0.6), 0.07 * k, 0.6 * k, fill="#30353c", stroke=None, rx=0.5)
        for dx in (-0.21, 0.17):
            s.rect(x + dx * k, self.z(0.92), 0.04 * k, 0.5 * k, fill="#30353c", stroke=None)
        s.rect(x - 0.27 * k, self.z(0.48), 0.54 * k, 0.06 * k, fill="#30353c", stroke=None)
        for dx in (-0.15, 0.06):
            s.rect(x + dx * k, self.z(0.42), 0.09 * k, 0.34 * k, fill=colour, stroke=None, rx=0.5)
        s.rect(x - 0.2 * k, self.z(1.0), 0.4 * k, 0.55 * k, fill=colour, stroke=None, rx=1.4)
        s.circle(x, self.z(1.21), 0.115 * k, fill=colour, stroke=None)
        s.path(f"M{n(x - 0.55 * k)} {n(self.z(1.1))}A{n(0.75 * k)} {n(0.75 * k)} 0 0 1 {n(x + 0.55 * k)} {n(self.z(1.1))}", stroke=TEAL, sw=0.25, dash="1 0.7")

    def standing(self, at: float, colour: str = "#8c97a5"):
        s, k, x = self.s, self.k, self.u(at)
        s.rect(x - 0.19 * k, self.z(1.42), 0.38 * k, 0.72 * k, fill=colour, stroke=None, rx=1.6)
        for dx in (-0.1, 0.1):
            s.rect(x + (dx - 0.07) * k, self.z(0.8), 0.14 * k, 0.8 * k, fill=colour, stroke=None, rx=0.6)
        s.circle(x, self.z(1.60), 0.11 * k, fill=colour, stroke=None)
