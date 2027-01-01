"""The floor plan as layers. Every layer can be drawn alone, the sheets and the films put them together."""
from __future__ import annotations

import math

from .model import FACING, WALL, Design, Device, Rect
from .svg import GREY, INK, Svg, n

TEAL, RED, BLUE, AMBER, GREEN, PURPLE = "#007a7a", "#c62828", "#1450b4", "#b56a00", "#1b7f3b", "#6a3fa0"
COLOUR = {"G": BLUE, "GW": BLUE, "GF": BLUE, "IP": BLUE, "GK": BLUE, "GD": BLUE, "RG": INK, "S": AMBER, "C": AMBER, "PR": RED, "LC": RED, "RS": RED, "LA": RED, "CP": RED,
          "VD": PURPLE, "OD": PURPLE, "EZ": PURPLE, "M": PURPLE, "ZS": PURPLE, "LP": TEAL, "BT": BLUE}


class Plan:
    """Draws a design on a canvas. (ox, oy) is the upper left corner of the room on the paper, scale is 1:scale."""

    def __init__(self, svg: Svg, design: Design, ox: float, oy: float, scale: float = 75, lang: str = "en"):
        self.s, self.d, self.ox, self.oy, self.k, self.lang = svg, design, ox, oy, 1000 / scale, lang

    def x(self, v: float) -> float:
        return self.ox + v * self.k

    def y(self, v: float) -> float:
        return self.oy + (self.d.d - v) * self.k

    def pts(self, line):
        return [(self.x(a), self.y(b)) for a, b in line]

    def t(self, en: str, pl: str) -> str:
        return en if self.lang == "en" else pl

    def box(self, r: Rect, **kw):
        self.s.rect(self.x(r.x0), self.y(r.y1), (r.x1 - r.x0) * self.k, (r.y1 - r.y0) * self.k, **kw)

    # layers ---------------------------------------------------------------------------------------------------------
    def floor(self, tint: str = "#fbfaf7"):
        self.box(Rect(0, 0, self.d.w, self.d.d), fill=tint, stroke=None)
        for name, colour in (("wc", "#eaf3f4"), ("tech", "#f0efec"), ("consult", "#f4efe6")):
            self.box(self.d.rooms[name], fill=colour, stroke=None)

    def walls(self):
        s, d, k = self.s, self.d, self.k
        t = 0.30 * k                                     # outer wall 30 cm
        x0, y0, w, h = self.ox, self.oy, d.w * k, d.d * k
        s.path(f"M{n(x0 - t)} {n(y0 - t)}h{n(w + 2 * t)}v{n(h + 2 * t)}h{n(-w - 2 * t)}z M{n(x0)} {n(y0)}v{n(h)}h{n(w)}v{n(-h)}z", stroke=None, fill="#2d3138")
        for r in d.rooms.values():
            for a in (Rect(r.x0 - WALL / 2, r.y0, r.x0 + WALL / 2, r.y1), Rect(r.x1 - WALL / 2, r.y0, r.x1 + WALL / 2, r.y1), Rect(r.x0 - WALL / 2, r.y1 - WALL / 2, r.x1 + WALL / 2, r.y1 + WALL / 2)):
                if 0.01 < (a.x0 + a.x1) / 2 < d.w - 0.01 or a.x1 - a.x0 > 1:
                    self.box(Rect(max(a.x0, 0), a.y0, min(a.x1, d.w), a.y1), fill="#2d3138", stroke=None)
        for q in d.doors:
            self._door(q, t)

    def _door(self, q: dict, t: float):
        s, k = self.s, self.k
        a, b, at = q["from"], q["to"], q["at"]
        if q["room"] == "hall":
            s.rect(self.x(a), self.y(0) - 0.05, (b - a) * k, t + 0.1, fill="#ffffff", stroke=None)
            if q["kind"] == "sliding":
                m = (a + b) / 2
                for u0, u1 in ((a - 0.55, m - 0.55), (m + 0.55, b + 0.55)):
                    s.rect(self.x(u0), self.y(0) + 0.35 * t, (u1 - u0) * k, 0.25 * t, fill="#bfe3ea", stroke=INK, sw=0.15)
            else:
                s.line([(self.x(a), self.y(0)), (self.x(b), self.y(0))], stroke=GREY, sw=0.15)
            return
        w = b - a
        if q["wall"] == "h":
            self.box(Rect(a, at - WALL / 2, b, at + WALL / 2), fill="#ffffff", stroke=None)
            hx, sy = self.x(a), 1 if q["opens"] == "up" else -1
            s.line([(hx, self.y(at)), (hx, self.y(at + sy * w))], sw=0.45)
            s.path(f"M{n(hx)} {n(self.y(at + sy * w))}A{n(w * k)} {n(w * k)} 0 0 {1 if sy > 0 else 0} {n(self.x(b))} {n(self.y(at))}", stroke=GREY, sw=0.13)
        else:
            self.box(Rect(at - WALL / 2, a, at + WALL / 2, b), fill="#ffffff", stroke=None)
            hy = self.y(a)
            s.line([(self.x(at), hy), (self.x(at + w), hy)], sw=0.45)
            s.path(f"M{n(self.x(at + w))} {n(hy)}A{n(w * k)} {n(w * k)} 0 0 0 {n(self.x(at))} {n(self.y(b))}", stroke=GREY, sw=0.13)

    def furniture(self, colour: str = "#5d636b", people: bool = False):
        s, d, k = self.s, self.d, self.k
        sw = 0.16
        for r in d.seats:
            self.box(r, fill="#ffffff", stroke=colour, sw=sw, rx=0.08 * k)
            if d.name != "june":
                self.box(Rect(r.x0 + 0.04, r.y0 + 0.02, r.x1 - 0.04, r.y0 + 0.11), fill="#d8dbdf", stroke=None)
        for q in d.desks:
            r = Rect.of(q)
            self.box(r, fill="#f3dfbf" if q["accessible"] else "#ffffff", stroke=colour, sw=0.25)
            if d.name != "june":
                cx = (r.x0 + r.x1) / 2
                self.box(Rect(cx - 0.26, r.y1 - 0.24, cx + 0.26, r.y1 - 0.16), fill=colour, stroke=None)
                s.circle(self.x(cx), self.y(r.y1 + 0.42), 0.24 * k, fill="#ffffff", stroke=colour, sw=sw)
                if not q["accessible"]:
                    s.circle(self.x(cx), self.y(r.y0 - 0.45), 0.2 * k, fill="#ffffff", stroke=colour, sw=sw)
        for q in d.furniture:
            r = Rect.of(q)
            self.box(r, fill="#ffffff", stroke=colour, sw=sw)
            if q["id"] == "cabinets":
                m = round((r.x1 - r.x0) / 0.8)
                for i in range(1, m):
                    u = r.x0 + (r.x1 - r.x0) * i / m
                    s.line([(self.x(u), self.y(r.y0)), (self.x(u), self.y(r.y1))], stroke=colour, sw=0.1)
            if "faces" in q:                                 # a line on the side to which it looks
                nx, ny = FACING[q["faces"]]
                cx, cy = r.centre
                ax, ay = cx + nx * (r.x1 - r.x0) / 2, cy + ny * (r.y1 - r.y0) / 2
                s.line(self.pts([(ax - ny * 0.15, ay - nx * 0.15), (ax + ny * 0.15, ay + nx * 0.15)]), stroke=BLUE, sw=0.9)
            if q["id"] == "table":
                for x, y in ((r.x0 + 0.4, r.y1 + 0.35), (r.x1 - 0.4, r.y1 + 0.35), (r.x1 + 0.4, (r.y0 + r.y1) / 2)):
                    s.circle(self.x(x), self.y(y), 0.23 * k, fill="#ffffff", stroke=colour, sw=sw)
        self._sanitary(colour)
        if people:
            for p in d.spaces:
                self.wheelchair((p.x0 + p.x1) / 2, (p.y0 + p.y1) / 2, 90)

    def _sanitary(self, colour):
        s, k, q = self.s, self.k, self.d.raw["wc"]
        if not q["bowl"]:
            return
        b, w = Rect.of(q["bowl"]), Rect.of(q["basin"])
        cx = (b.x0 + b.x1) / 2
        self.box(Rect(b.x0, 0, b.x1, 0.18), fill="#ffffff", stroke=colour, sw=0.16)
        s.raw(f'<ellipse cx="{n(self.x(cx))}" cy="{n(self.y(0.45))}" rx="{n(0.18 * k)}" ry="{n(0.26 * k)}" fill="#ffffff" stroke="{colour}" stroke-width="0.16"/>')
        for dx in (-0.35, 0.35):
            s.line([(self.x(cx + dx), self.y(0)), (self.x(cx + dx), self.y(0.8))], stroke=TEAL, sw=0.6, cap="round")
        self.box(w, fill="#ffffff", stroke=colour, sw=0.16, rx=0.12 * k)
        s.circle(self.x((w.x0 + w.x1) / 2 - 0.03), self.y((w.y0 + w.y1) / 2), 0.15 * k, fill="#ffffff", stroke=colour, sw=0.12)

    def wheelchair(self, x: float, y: float, heading: float, colour: str = TEAL, size: float = 1.0):
        """Plan symbol of a person in a wheelchair, heading in degrees, 0 looks to the right, 90 up the sheet."""
        k = self.k * size
        self.s.raw(f'<g transform="translate({n(self.x(x))} {n(self.y(y))}) rotate({n(-heading)}) scale({n(k)})" fill="none" stroke="{colour}" stroke-width="{0.035}" stroke-linejoin="round" stroke-linecap="round">'
                   '<rect x="-0.35" y="-0.33" width="0.62" height="0.08" rx="0.04"/><rect x="-0.35" y="0.25" width="0.62" height="0.08" rx="0.04"/>'
                   '<rect x="-0.3" y="-0.22" width="0.5" height="0.44" rx="0.06" fill="#ffffff"/><path d="M0.2 -0.14H0.6 M0.2 0.14H0.6 M0.6 -0.2V-0.04 M0.6 0.04V0.2"/>'
                   f'<ellipse cx="-0.08" cy="0" rx="0.13" ry="0.27" fill="#ffffff"/><circle cx="-0.03" cy="0" r="0.115" fill="{colour}"/></g>')

    def rooms(self, size: float = 2.9):
        s, t = self.s, self.t
        june = self.d.name == "june"
        names = [(t("Toilet", "WC"), 1.05, 2.5, 0), (t("Technical room", "Pom. techniczne"), 5.5, 2.45 if june else 2.3, 0), (t("Consultation", "Konsultacje"), 16.3, 3.45, 0),
                 (t("Waiting area", "Poczekalnia"), 4.0, 10.85, 0), (t("Service desks", "Stanowiska obsługi"), 13.6, 9.05, 0), (t("Entrance", "Wejście"), 9.0, -0.62, 0)]
        for name, x, y, _ in names:
            s.text(self.x(x), self.y(y), name, size, True, anchor="middle", halo="#ffffff" if y > 0 else None)

    def routes(self, colour: str = TEAL):
        for name, line in self.d.raw["routes"].items():
            self.s.line(self.pts(line), stroke=colour, sw=0.55 if name == "desk" else 0.4, dash="2.2 1.1", cap="round")

    def tactile(self):
        k = self.k
        for line in self.d.raw.get("tactile_lines", []):
            for p, q in zip(line, line[1:], strict=False):
                length = math.hypot(q[0] - p[0], q[1] - p[1])
                ux, uy = (q[0] - p[0]) / length, (q[1] - p[1]) / length
                for o in (-0.09, -0.03, 0.03, 0.09):
                    a, b = (p[0] - uy * o, p[1] + ux * o), (q[0] - uy * o, q[1] + ux * o)
                    self.s.line(self.pts([a, b]), stroke="#c9a227", sw=0.028 * k)
        done = set()
        for line in self.d.raw.get("tactile_lines", []):
            for x, y in line:
                if (x, y) in done:
                    continue
                done.add((x, y))
                self.box(Rect(x - 0.2, y - 0.2, x + 0.2, y + 0.2), fill="#f6e3a1", stroke="#c9a227", sw=0.12)
                for i in range(4):
                    for j in range(4):
                        self.s.circle(self.x(x - 0.135 + 0.09 * i), self.y(y - 0.135 + 0.09 * j), 0.022 * k, fill="#a5820f", stroke=None)

    def circles(self):
        c = self.d.raw["turning_circle"]
        self.s.circle(self.x(c["x"]), self.y(c["y"]), c["r"] * self.k, stroke=TEAL, sw=0.3, dash="1.6 0.9")
        self.s.text(self.x(c["x"]) + 1.5, self.y(c["y"]) - 1.5, "Ø 1.50" if self.lang == "en" else "Ø 1,50", 2.4, fill=TEAL, halo="#ffffff")

    def loop(self, fill: bool = True):
        q = self.d.raw["loop"]
        self.box(Rect(q["x0"], q["y0"], q["x1"], q["y1"]), fill="#00a0a0" if fill else None, stroke=None, op=0.13)
        self.box(Rect(q["x0"], q["y0"], q["x1"], q["y1"]), stroke=TEAL, sw=0.5, dash="1.2 0.8", rx=0.8)

    def symbol(self, code: str, x: float, y: float, colour: str, r: float = 2.0, square: bool = False):
        if square:
            self.s.rect(self.x(x) - r, self.y(y) - r, 2 * r, 2 * r, fill="#ffffff", stroke=colour, sw=0.35)
        else:
            self.s.circle(self.x(x), self.y(y), r, fill="#ffffff", stroke=colour, sw=0.35)
        size = 2.3 if len(code) == 1 else 1.95
        self.s.text(self.x(x), self.y(y) + size * 0.36, code, size, True, colour, "middle")

    def devices(self, *types: str, heights: bool = True):
        """Symbols beside the wall on which the device hangs, with the height in metres."""
        for q in self.d.devices:
            if q.type not in types:
                continue
            dx, dy = self._away(q) if self.d.name != "june" else (0, 0)
            far = 0.24
            if q.type == "VD" and self.d.name != "june":     # the only device outside
                dy, far = -1, 0.55
            x, y = q.x + dx * far, q.y + dy * far
            if dx or dy:
                self.s.line(self.pts([(q.x, q.y), (x, y)]), stroke=COLOUR[q.type], sw=0.3)
            self.symbol(q.type, x, y, COLOUR[q.type], square=q.type in ("RG", "CP", "ZS", "GF", "GK", "GD", "VD", "EZ", "M", "LP", "BT"))
            if heights and q.h is not None and self.d.name != "june":
                h = " - ".join(f"{v:.2f}" for v in (q.h if isinstance(q.h, tuple) else (q.h,)))
                h = h if self.lang == "en" else h.replace(".", ",")
                if dy < 0:
                    self.s.text(self.x(x), self.y(y) + 4.6, h, 1.9, fill=COLOUR[q.type], anchor="middle", halo="#ffffff")
                elif dx < 0:
                    self.s.text(self.x(x) - 2.6, self.y(y) + 0.7, h, 1.9, fill=COLOUR[q.type], anchor="end", halo="#ffffff")
                elif dx > 0:
                    self.s.text(self.x(x) + 2.6, self.y(y) + 0.7, h, 1.9, fill=COLOUR[q.type], halo="#ffffff")
                else:
                    self.s.text(self.x(x), self.y(y) - 2.7, h, 1.9, fill=COLOUR[q.type], anchor="middle", halo="#ffffff")

    def _away(self, q: Device) -> tuple[float, float]:
        """Unit vector from the wall into the room, 0,0 for a device that stands free."""
        d, e, x, y = self.d, 0.02, q.x, q.y
        if x < e:
            return 1, 0
        if x > d.w - e:
            return -1, 0
        if y < e:
            return 0, 1
        if y > d.d - e:
            return 0, -1
        for name, r in d.rooms.items():
            if abs(y - r.y1) < e and r.x0 <= x <= r.x1:
                return (0, -1) if q.room == name else (0, 1)
            if name == "consult" and abs(x - r.x0) < e and y <= r.y1:
                return (1, 0) if q.room == name else (-1, 0)
            if name in ("wc", "tech") and abs(x - r.x1) < e and y <= r.y1:
                return -1, 0
        return 0, 0

    def lamps(self, *types: str):
        size = {"L1": (1.2, 0.3), "L2": (1.2, 0.3), "L3": (0.6, 0.6), "AW": (0.26, 0.26)}
        fill = {"L1": "#ffe9a8", "L2": "#ffd166", "L3": "#fff3cf", "AW": "#d9f2df"}
        for t, x, y in self.d.lamps(*types):
            w, h = size[t]
            colour = GREEN if t == "AW" else AMBER
            if t == "AW":
                self.s.circle(self.x(x), self.y(y), 1.9, fill=fill[t], stroke=colour, sw=0.3)
                self.s.text(self.x(x), self.y(y) + 0.65, t, 1.8, True, colour, "middle")
            else:
                self.box(Rect(x - w / 2, y - h / 2, x + w / 2, y + h / 2), fill=fill[t], stroke=colour, sw=0.3)
                self.s.text(self.x(x), self.y(y) + 0.8, t, 2.2, True, "#7a4700", "middle")

    def exit_signs(self):
        for q in self.d.raw["exit_signs"]:
            nx, ny = FACING[q["faces"]] if self.d.name != "june" else (0, 0)
            cx, cy = self.x(q["x"] + 0.2 * nx), self.y(q["y"] + 0.2 * ny)
            turn = math.degrees(math.atan2(-nx, -ny)) if self.d.name != "june" else 0      # the reader stands on the side of the front
            self.s.raw(f'<g transform="translate({n(cx)} {n(cy)}) rotate({n(turn)})">')
            self.s.rect(-3.1, -1.6, 6.2, 3.2, fill="#0b8a43", stroke=None, rx=0.3)
            a = {"right": 0, "down": -90 if self.d.name != "june" else 90, "left": 180, "up": -90}[q["arrow"]]      # down on a door means: through this door
            self.s.raw(f'<g transform="rotate({a})">')
            self.s.line([(-1.5, 0), (1.4, 0)], stroke="#ffffff", sw=0.55)
            self.s.line([(0.4, -0.95), (1.45, 0), (0.4, 0.95)], stroke="#ffffff", sw=0.55)
            self.s.raw("</g></g>")

    def escape(self):
        for line in self.d.raw["escape_lines"]:
            self.s.line(self.pts(line), stroke=GREEN, sw=0.7, dash="3 1.4", op=0.85)

    def signs(self):
        for f in self.d.furniture:
            if f["id"] == "ticket machine":
                self.s.text(self.x((f["x0"] + f["x1"]) / 2), self.y(f["y1"] + 0.22), self.t("ticket machine", "biletomat"), 2.1, True, BLUE, "middle", halo="#ffffff")
        for q in self.d.raw["signs"]:
            if q["id"] == "tactile plan":
                self.s.text(self.x(10.65), self.y(1.72) + 1.9, self.t("tactile plan", "plan dotykowy"), 2.1, True, TEAL, "middle", halo="#ffffff")
                continue
            nx, ny = FACING[q["faces"]]
            w = q["w"] * self.k
            horizontal = ny != 0
            x, y = self.x(q["x"] + 0.06 * nx), self.y(q["y"] + 0.06 * ny)
            bw, bh = (w, 1.0) if horizontal else (1.0, w)
            self.s.rect(x - bw / 2, y - bh / 2, bw, bh, fill=q["bg"], stroke=None)

    def dimensions(self):
        s, d = self.s, self.d
        dec = (lambda v: f"{v:.2f}") if self.lang == "en" else (lambda v: f"{v:.2f}".replace(".", ","))
        off = 0.30 * self.k + 4

        def across(xs, y):
            s.line([(self.x(xs[0]), y), (self.x(xs[-1]), y)], sw=0.13, stroke=GREY)
            for x in xs:
                s.line([(self.x(x) - 0.8, y + 0.8), (self.x(x) + 0.8, y - 0.8)], sw=0.25)
            for a, b in zip(xs, xs[1:], strict=False):
                s.text((self.x(a) + self.x(b)) / 2, y - 0.9, dec(b - a), 2.2, anchor="middle")

        def up(ys, x):
            s.line([(x, self.y(ys[0])), (x, self.y(ys[-1]))], sw=0.13, stroke=GREY)
            for y in ys:
                s.line([(x - 0.8, self.y(y) + 0.8), (x + 0.8, self.y(y) - 0.8)], sw=0.25)
            for a, b in zip(ys, ys[1:], strict=False):
                s.text(x - 0.9, (self.y(a) + self.y(b)) / 2, dec(b - a), 2.2, anchor="middle", rotate=-90)

        across([0, d.w], self.y(d.d) - off - 4)
        up([0, d.d], self.x(0) - off - 4)
        if d.name != "june":
            a = next(q for q in d.desks if q["accessible"])
            row = d.raw["seats"]
            across([0, row["cols"][0], row["cols"][3] + row["w"], row["cols"][4], d.spaces[0].x1, a["x0"], a["x1"], d.desks[1]["x0"], d.desks[1]["x1"], d.desks[2]["x0"], d.desks[2]["x1"], d.w], self.y(d.d) - off)
            up([0, 3, row["rows"][0], row["rows"][0] + row["d"], row["rows"][1], row["rows"][1] + row["d"], row["rows"][2], row["rows"][2] + row["d"], d.d], self.x(0) - off)
            door = d.doors[0]
            across([0, 4, 7, door["from"], door["to"], 13, d.w], self.y(0) + off + 5)


