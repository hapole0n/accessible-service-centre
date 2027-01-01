"""A small ray tracer for the room: boxes, ellipsoids, cylinders and wheels, lit by the lamps of the design.

python tools/render.py still OUT.png [WIDTH]     one picture
python tools/render.py film DIR [WIDTH]          the frames of the film, one PNG per frame, finished frames are kept

Direct light comes from the calculated lamps with shadows, the rest of the light is ambient with occlusion. The roof and the
lamps themselves are left out, the walls towards the viewer are cut, so that one can look into the room.
"""
from __future__ import annotations

import math
import sys
import tempfile
from pathlib import Path

import numpy as np
from numba import njit, prange
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from centre.model import DECEMBER, FACING, Design, Rect, load  # noqa: E402
from centre.plan import Plan  # noqa: E402
from centre.svg import Svg, convert  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
BOX, BALL, CYL, WHEEL = 0, 1, 2, 3
WOOD, WHITE, DARK, STEEL, TEAL, SEAT = (.72, .52, .30), (.86, .85, .82), (.12, .13, .15), (.55, .57, .60), (.02, .42, .42), (.10, .36, .42)
WALLS, GLASS = (.88, .87, .84), (.55, .78, .84)
TEX_W, TEX_H = 256, 128


class Scene:
    def __init__(self):
        self.prims: list[tuple] = []
        self.groups: list[tuple[int, int]] = []
        self.tex: list[np.ndarray] = [np.zeros((TEX_H, TEX_W, 3), np.float32)]
        self._start = 0

    def add(self, kind, c, size, colour, yaw=0.0, glow=0.0, tex=0):
        self.prims.append((kind, *c, *size, math.cos(yaw), math.sin(yaw), *colour, glow, tex))

    def box(self, x0, y0, z0, x1, y1, z1, colour, **kw):
        self.add(BOX, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), ((x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2), colour, **kw)

    def close(self):
        """Ends a group: things that stand together and share one bounding box."""
        if len(self.prims) > self._start:
            self.groups.append((self._start, len(self.prims)))
        self._start = len(self.prims)

    def texture(self, text: str, fg: str, bg: str, size=96) -> int:
        im = Image.new("RGB", (TEX_W, TEX_H), bg)
        f = ImageFont.truetype(str(ROOT / "tools/style/fonts/LiberationSans-Bold.ttf"), size)
        ImageDraw.Draw(im).text((TEX_W / 2, TEX_H / 2), text, font=f, fill=fg, anchor="mm")
        self.tex.append((np.asarray(im, np.float32) / 255) ** 2.2)
        return len(self.tex) - 1

    def arrays(self):
        self.close()
        p = np.array(self.prims, np.float64)
        r = np.where(p[:, 0] == BOX, np.hypot(p[:, 4], p[:, 5]), np.maximum(p[:, 4], p[:, 5]))
        lo, hi = [], []
        for a, b in self.groups:
            q, s = p[a:b], r[a:b]
            zz = np.where(q[:, 0] == WHEEL, q[:, 4], q[:, 6])
            lo.append((*(q[:, 1:3] - s[:, None]).min(0), (q[:, 3] - zz).min()))
            hi.append((*(q[:, 1:3] + s[:, None]).max(0), (q[:, 3] + zz).max()))
        return p, np.array(self.groups, np.int64), np.array(lo) - 1e-4, np.array(hi) + 1e-4, np.array(self.tex, np.float32)


def turn(x, y, yaw):
    return x * math.cos(yaw) - y * math.sin(yaw), x * math.sin(yaw) + y * math.cos(yaw)


def person(s: Scene, x, y, yaw, coat, skin=(.62, .43, .32), hair=(.10, .07, .05), sitting=False, seat=0.46):
    """yaw: direction in which the person looks."""
    def at(u, v):
        a, b = turn(u, v, yaw)
        return x + a, y + b
    if sitting:
        s.add(BALL, (*at(-.03, 0), seat + .32), (.14, .21, .33), coat, yaw)
        s.add(BALL, (*at(0, 0), seat + .76), (.105, .09, .125), skin, yaw)
        s.add(BALL, (*at(-.03, 0), seat + .80), (.108, .10, .115), hair, yaw)
        for v in (-.10, .10):
            s.add(BALL, (*at(.22, v), seat + .06), (.25, .085, .085), DARK, yaw)
            s.add(BALL, (*at(.42, v), seat - .20), (.07, .07, .24), DARK, yaw)
        for v in (-.21, .21):
            s.add(BALL, (*at(.14, v), seat + .27), (.19, .05, .06), coat, yaw)
    else:
        s.add(BALL, (*at(0, 0), 1.14), (.15, .22, .36), coat, yaw)
        s.add(BALL, (*at(.02, 0), 1.61), (.105, .09, .13), skin, yaw)
        s.add(BALL, (*at(-.01, 0), 1.65), (.11, .10, .12), hair, yaw)
        for v in (-.10, .10):
            s.add(BALL, (*at(0, v), .44), (.09, .09, .46), DARK, yaw)
        for v in (-.24, .24):
            s.add(BALL, (*at(.03, v), 1.08), (.07, .055, .30), coat, yaw)
    s.close()


def wheelchair(s: Scene, x, y, yaw, coat, skin=(.70, .50, .38), hair=(.25, .12, .05)):
    def at(u, v):
        a, b = turn(u, v, yaw)
        return x + a, y + b
    for v in (-.29, .29):
        s.add(WHEEL, (*at(-.08, v), .30), (.30, .26, .018), DARK, yaw + math.pi / 2)
        s.add(WHEEL, (*at(-.08, v * 1.08), .30), (.255, .24, .008), STEEL, yaw + math.pi / 2)
        s.add(WHEEL, (*at(.36, v * .8), .09), (.09, 0, .018), DARK, yaw + math.pi / 2)
    s.add(BOX, (*at(0, 0), .45), (.23, .22, .03), DARK, yaw)
    s.add(BOX, (*at(-.22, 0), .70), (.02, .21, .22), TEAL, yaw)
    s.add(BOX, (*at(.52, 0), .12), (.09, .17, .012), STEEL, yaw)
    person(s, x, y, yaw, coat, skin, hair, True, .47)


def dog(s: Scene, x, y, yaw):
    def at(u, v):
        a, b = turn(u, v, yaw)
        return x + a, y + b
    c = (.55, .36, .16)
    s.add(BALL, (*at(0, 0), .42), (.30, .11, .13), c, yaw)
    s.add(BALL, (*at(.33, 0), .60), (.13, .075, .085), c, yaw)
    s.add(BALL, (*at(-.33, 0), .50), (.12, .025, .03), c, yaw)
    s.add(BOX, (*at(.06, 0), .53), (.05, .125, .04), (.8, .45, .02), yaw)
    for u in (-.2, .2):
        for v in (-.07, .07):
            s.add(CYL, (*at(u, v), .17), (.03, .03, .17), c, yaw)
    s.close()


def capybara(s: Scene, x, y, yaw, z=.47):
    def at(u, v):
        a, b = turn(u, v, yaw)
        return x + a, y + b
    c = (.33, .18, .08)
    s.add(BALL, (*at(-.05, 0), z + .16), (.23, .15, .16), c, yaw)
    s.add(BALL, (*at(.16, 0), z + .33), (.14, .09, .10), c, yaw)
    s.add(BOX, (*at(.27, 0), z + .31), (.03, .065, .06), (.12, .06, .03), yaw)
    for v in (-.07, .07):
        s.add(BALL, (*at(.08, v), z + .43), (.025, .02, .03), (.12, .06, .03), yaw)
    s.add(BALL, (*at(.12, 0), z + .455), (.05, .05, .045), (.95, .38, .02), yaw)
    s.close()


def build(d: Design, visitor=None, door=0.0, call="A 47", loop_on=1.0) -> Scene:
    s = Scene()
    t = 0.2
    s.box(-t, d.d, 0, d.w + t, d.d + t, 2.7, WALLS)
    s.box(-t, 0, 0, 0, d.d, 2.7, WALLS)
    s.box(d.w, 0, 0, d.w + t, d.d, 2.7, WALLS)
    s.close()
    cut = 1.15
    for a, b in ((-t, d.doors[0]["from"]), (d.doors[0]["to"], d.w + t)):
        s.box(a, -t, 0, b, 0, cut, WALLS)
    q = d.doors[0]
    m, half = (q["from"] + q["to"]) / 2, (q["to"] - q["from"]) / 2
    for side in (-1, 1):
        a = m if side > 0 else m - half
        a += side * door * half * .95
        s.box(a + .02, -.13, 0, a + half - .02, -.09, cut, GLASS)
        s.box(a + .02, -.135, .92, a + half - .02, -.085, 1.02, (.9, .62, .05))
    s.close()
    w = .06
    for r, gaps in ((d.rooms["wc"], d.door("wc")), (d.rooms["tech"], d.door("tech"))):
        s.box(r.x1 - w, 0, 0, r.x1 + w, r.y1, cut, WALLS)
        s.box(r.x0, r.y1 - w, 0, gaps["from"], r.y1 + w, cut, WALLS)
        s.box(gaps["to"], r.y1 - w, 0, r.x1, r.y1 + w, cut, WALLS)
        width = gaps["to"] - gaps["from"]
        s.box(gaps["from"] - .02, r.y1 + .02, .01, gaps["from"] + .03, r.y1 + width, cut, WOOD)
    r, g = d.rooms["consult"], d.door("consult")
    s.close()
    s.box(r.x0 - w, 0, 0, r.x0 + w, g["from"], cut, WALLS)
    s.box(r.x0 - w, g["to"], 0, r.x0 + w, r.y1 + w, cut, WALLS)
    s.box(r.x0, r.y1 - w, 0, r.x1, r.y1 + w, cut, WALLS)
    s.box(r.x0 + .05, g["from"] - .02, .01, r.x0 + g["clear"], g["from"] + .03, cut, WOOD)
    s.close()
    for c in d.seats:
        s.box(c.x0 + .03, c.y0 + .05, .42, c.x1 - .03, c.y1, .47, SEAT)
        s.box(c.x0 + .03, c.y0 + .02, .47, c.x1 - .03, c.y0 + .08, .88, SEAT)
        s.box(c.x0 + .27, c.y0 + .1, 0, c.x1 - .27, c.y1 - .1, .42, STEEL)
        s.close()
    for i, q in enumerate(d.desks):
        x0, x1, y0, y1, h = q["x0"], q["x1"], q["y0"], q["y1"], q["h"]
        s.box(x0, y0, h - .04, x1, y1, h, WOOD)
        s.box(x0, y0 + .02, 0, x0 + .05, y1, h - .04, WHITE)
        s.box(x1 - .05, y0 + .02, 0, x1, y1, h - .04, WHITE)
        s.box(x0, y1 - .16 if q["accessible"] else y0 + .05, .0, x1, y1 - .12 if q["accessible"] else y0 + .09, h - .04, WHITE)
        cx = (x0 + x1) / 2
        s.box(cx - .27, y1 - .22, h + .10, cx + .27, y1 - .19, h + .44, DARK)
        s.box(cx - .03, y1 - .19, h, cx + .03, y1 - .16, h + .2, DARK)
        s.close()
        sign = next(z for z in d.raw["signs"] if z["id"] == f"desk {q['id']}")
        tex = s.texture(sign["text"][0], sign["fg"], sign["bg"], 110)
        s.box(cx - .4, sign["y"] - .03, sign["h"] - .2, cx + .4, sign["y"] + .03, sign["h"] + .2, (0, .02, .1), tex=tex, glow=.35)
        s.close()
        person(s, cx, y1 + .5, -math.pi / 2, [(.62, .16, .12), (.16, .26, .55), (.75, .55, .12)][i], sitting=h < 1, hair=[(.35, .10, .03), (.08, .06, .05), (.6, .45, .2)][i])
        if h < 1 and not q["accessible"]:
            s.box(cx - .22, y0 - .7, .42, cx + .22, y0 - .26, .46, SEAT)
            s.box(cx - .02, y0 - .5, 0, cx + .02, y0 - .46, .42, STEEL)
            s.close()
    for q in d.furniture:
        r = Rect.of(q)
        if q["id"] == "table":
            s.box(r.x0, r.y0, q["h"] - .04, r.x1, r.y1, q["h"], WOOD)
            s.box((r.x0 + r.x1) / 2 - .3, (r.y0 + r.y1) / 2 - .06, 0, (r.x0 + r.x1) / 2 + .3, (r.y0 + r.y1) / 2 + .06, q["h"] - .04, STEEL)
        elif q["id"] == "tactile plan":
            s.box(r.x0 + .3, r.y0 + .15, 0, r.x1 - .3, r.y1 - .15, .9, STEEL)
            s.box(r.x0, r.y0, .9, r.x1, r.y1, .95, (.93, .90, .75))
            s.box(r.x0 + .1, r.y0 + .08, .95, r.x1 - .1, r.y1 - .08, .965, TEAL)
        elif q["id"] == "ticket machine":
            s.box(r.x0, r.y0, 0, r.x1, r.y1, q["h"], (.06, .12, .28))
            touch = next(v.h for v in d.devices if v.type == "BT")          # the screen looks to the way, on the side x0
            s.box(r.x0 - .012, r.y0 + .05, touch[0], r.x0, r.y1 - .05, touch[1], (.6, .85, .9), glow=.6)
            s.box(r.x0 - .008, r.y0 + .05, touch[1] + .06, r.x0, r.y1 - .05, touch[1] + .16, (.9, .62, .05), glow=.2)
        else:
            n = 8
            for i in range(n):
                a = r.x0 + (r.x1 - r.x0) * i / n
                s.box(a + .01, r.y0, 0, a + (r.x1 - r.x0) / n - .01, r.y1, q["h"], WHITE)
        s.close()
    b, k = Rect.of(d.raw["wc"]["bowl"]), Rect.of(d.raw["wc"]["basin"])
    cx = (b.x0 + b.x1) / 2
    s.box(b.x0, 0, .4, b.x1, .18, .95, (.95, .95, .95))
    s.add(BALL, (cx, .45, .36), (.19, .28, .12), (.95, .95, .95))
    for u in (-.35, .35):
        s.box(cx + u - .02, 0, .74, cx + u + .02, .8, .79, TEAL)
    s.box(k.x0, k.y0, .70, k.x1 - .06, k.y1, .84, (.95, .95, .95))
    s.box(.69, .34, .1, .71, .36, 1.15, (.8, .05, .03))
    s.close()
    z = next(q for q in d.raw["signs"] if q["id"] == "display")
    s.box(z["x"] - z["w"] / 2, d.d - .06, z["h"] - .42, z["x"] + z["w"] / 2, d.d - .01, z["h"] + .28, DARK, tex=s.texture(call, z["fg"], z["bg"], 84), glow=.9)
    s.close()
    for q in d.raw["exit_signs"]:
        if q["id"] in ("X2",):
            fx, fy = FACING[q["faces"]]
            s.box(q["x"] - .09, q["y"] - .2, 1.0, q["x"] - .05, q["y"] + .2, 1.2, (.0, .35, .08), glow=.5)
            s.close()
    # people
    person(s, 1.5, 9.62, math.pi / 2, (.70, .62, .20), sitting=True)
    person(s, 5.1, 7.92, math.pi / 2, (.18, .42, .22), sitting=True, hair=(.55, .55, .55))
    person(s, 2.7, 6.22, math.pi / 2, (.55, .22, .45), sitting=True, hair=(.45, .22, .05))
    for x in (15.3, 16.2):
        s.box(x - .22, 2.75, .42, x + .22, 3.2, .46, SEAT)
        s.box(x - .22, 3.17, .46, x + .22, 3.22, .85, SEAT)
        s.box(x - .03, 2.95, 0, x + .03, 3.0, .42, STEEL)
        s.close()
    person(s, 15.3, 3.0, -math.pi / 2, (.25, .45, .30), sitting=True, hair=(.05, .04, .04))
    capybara(s, 16.2, 2.95, -math.pi / 2)
    person(s, 5.7, 6.22, math.pi / 2, (.75, .30, .12), sitting=True, hair=(.1, .07, .05))
    wheelchair(s, 7.05, 7.95, math.pi / 2, (.80, .42, .10))
    person(s, 16.65, 6.35, math.pi / 2, (.30, .32, .60), hair=(.05, .04, .04))
    person(s, 14.45, 6.35, math.pi / 2, (.20, .50, .60), sitting=True, hair=(.65, .50, .25))
    person(s, 9.0, 3.25, math.pi / 2, (.45, .10, .16), hair=(.15, .08, .04))
    dog(s, 8.52, 3.4, math.pi / 2)
    if visitor:
        wheelchair(s, *visitor, (.03, .50, .46))
    return s


def floor_texture(d: Design, loop_level=1.0, px=80) -> np.ndarray:
    """The floor with the tactile lines and the loop, drawn by the same code as the sheets."""
    from centre import loop

    svg = Svg(d.w * 10, d.d * 10)
    p = Plan(svg, d, 0, 0, 100)
    p.floor("#cfc6b6")
    for name, c in (("wc", "#a9bfc4"), ("tech", "#b5b3ad"), ("consult", "#c4a982")):
        p.box(d.rooms[name], fill=c, stroke=None)
    k = p.k
    for i in range(1, 18):
        svg.line([(i * k, 0), (i * k, d.d * k)], stroke="#b9b09f", sw=.12)
    for i in range(1, 12):
        svg.line([(0, i * k), (d.w * k, i * k)], stroke="#b9b09f", sw=.12)
    for r in d.spaces:
        p.box(r, stroke="#0a6f6f", sw=.35, rx=1)
    p.tactile()
    with tempfile.TemporaryDirectory() as tmp:
        f = svg.save(Path(tmp) / "f.svg")
        im = np.asarray(Image.open(convert(f, Path(tmp) / "f.png", round(d.w * px))).convert("RGB"), np.float32) / 255
    a = im[::-1] ** 2.2
    if loop_level > 0:
        q = loop.loop_of(d)
        h, w = a.shape[:2]
        gx, gy = np.meshgrid((np.arange(w) + .5) / px, (np.arange(h) + .5) / px)
        level = loop.db(loop.vertical_field(q, gx, gy, 1.2, loop.current_for(q, *q.centre)))
        band = np.clip((level + 15) / 15, 0, 1) ** 1.2 * (0.72 + 0.28 * (np.sin(level * 2.1) > 0))
        a = a * (1 - .8 * band[..., None] * loop_level) + np.array((.0, .75, .72)) * (band[..., None] * loop_level)
    return a.astype(np.float32)


@njit(fastmath=True, cache=True)
def _hit(p, ox, oy, oz, dx, dy, dz, tmax):
    """Distance and normal of the nearest point of one thing, tmax when it is missed."""
    kind = int(p[0])
    c, s = p[7], p[8]
    x, y, z = ox - p[1], oy - p[2], oz - p[3]
    lx, ly = c * x + s * y, -s * x + c * y
    ex, ey = c * dx + s * dy, -s * dx + c * dy
    nx = ny = nz = 0.0
    t = tmax
    if kind == 0:
        ix = 1 / ex if abs(ex) > 1e-12 else 1e12
        iy = 1 / ey if abs(ey) > 1e-12 else 1e12
        iz = 1 / dz if abs(dz) > 1e-12 else 1e12
        ax, bx = (-p[4] - lx) * ix, (p[4] - lx) * ix
        ay, by = (-p[5] - ly) * iy, (p[5] - ly) * iy
        az, bz = (-p[6] - z) * iz, (p[6] - z) * iz
        if ax > bx:
            ax, bx = bx, ax
        if ay > by:
            ay, by = by, ay
        if az > bz:
            az, bz = bz, az
        t0, t1 = max(ax, ay, az), min(bx, by, bz)
        if t0 <= t1 and 1e-5 < t0 < tmax:
            t = t0
            if t0 == ax:
                nx = -1.0 if ex > 0 else 1.0
            elif t0 == ay:
                ny = -1.0 if ey > 0 else 1.0
            else:
                nz = -1.0 if dz > 0 else 1.0
    elif kind == 1:
        a = (ex / p[4]) ** 2 + (ey / p[5]) ** 2 + (dz / p[6]) ** 2
        b = lx * ex / p[4] ** 2 + ly * ey / p[5] ** 2 + z * dz / p[6] ** 2
        q = (lx / p[4]) ** 2 + (ly / p[5]) ** 2 + (z / p[6]) ** 2 - 1
        disc = b * b - a * q
        if disc > 0:
            u = (-b - math.sqrt(disc)) / a
            if 1e-5 < u < tmax:
                t = u
                nx, ny, nz = (lx + u * ex) / p[4] ** 2, (ly + u * ey) / p[5] ** 2, (z + u * dz) / p[6] ** 2
                m = 1 / math.sqrt(nx * nx + ny * ny + nz * nz)
                nx, ny, nz = nx * m, ny * m, nz * m
    elif kind == 2:
        a = ex * ex + ey * ey
        b = lx * ex + ly * ey
        disc = b * b - a * (lx * lx + ly * ly - p[4] ** 2)
        if disc > 0 and a > 1e-12:
            u = (-b - math.sqrt(disc)) / a
            if 1e-5 < u < tmax and abs(z + u * dz) <= p[6]:
                t = u
                nx, ny = (lx + u * ex) / p[4], (ly + u * ey) / p[4]
    else:                                                 # wheel: axis along local x, radii p[4] outside, p[5] inside, half width p[6]
        if abs(ex) > 1e-9:
            for side in (-1.0, 1.0):
                u = (side * p[6] - lx) / ex
                if 1e-5 < u < t:
                    r2 = (ly + u * ey) ** 2 + (z + u * dz) ** 2
                    if p[5] ** 2 <= r2 <= p[4] ** 2:
                        t = u
                        nx, ny, nz = (-1.0 if ex > 0 else 1.0), 0.0, 0.0
        a = ey * ey + dz * dz
        b = ly * ey + z * dz
        for r, out in ((p[4], 1.0), (p[5], -1.0)):
            disc = b * b - a * (ly * ly + z * z - r * r)
            if disc > 0 and a > 1e-12 and r > 0:
                u = (-b - out * math.sqrt(disc)) / a
                if 1e-5 < u < t and abs(lx + u * ex) <= p[6]:
                    t = u
                    nx, ny, nz = 0.0, out * (ly + u * ey) / r, out * (z + u * dz) / r
    return t, c * nx - s * ny, s * nx + c * ny, nz


@njit(fastmath=True, cache=True)
def _trace(P, G, lo, hi, ox, oy, oz, dx, dy, dz, tmax, first):
    """Nearest hit. first: stop at any hit (for shadows)."""
    best, who, nx, ny, nz = tmax, -1, 0.0, 0.0, 0.0
    ix = 1 / dx if abs(dx) > 1e-12 else 1e12
    iy = 1 / dy if abs(dy) > 1e-12 else 1e12
    iz = 1 / dz if abs(dz) > 1e-12 else 1e12
    for g in range(G.shape[0]):
        ax, bx = (lo[g, 0] - ox) * ix, (hi[g, 0] - ox) * ix
        ay, by = (lo[g, 1] - oy) * iy, (hi[g, 1] - oy) * iy
        az, bz = (lo[g, 2] - oz) * iz, (hi[g, 2] - oz) * iz
        t0 = max(min(ax, bx), min(ay, by), min(az, bz))
        t1 = min(max(ax, bx), max(ay, by), max(az, bz))
        if t0 > t1 or t1 < 0 or t0 > best:
            continue
        for k in range(G[g, 0], G[g, 1]):
            t, a, b, c = _hit(P[k], ox, oy, oz, dx, dy, dz, best)
            if t < best:
                best, who, nx, ny, nz = t, k, a, b, c
                if first:
                    return best, who, nx, ny, nz
    return best, who, nx, ny, nz


@njit(parallel=True, fastmath=True, cache=True)
def _image(P, G, lo, hi, T, F, lamps, cam, right, up, ahead, w, h, zoom, spp, rays, room, seed):
    out = np.zeros((h, w, 11), np.float32)        # colour 0-2, light 3, own light 4, normal 5-7, position 8-10
    ppm = F.shape[1] / room[0]
    nl = lamps.shape[0]
    for i in prange(h):
        np.random.seed(seed + i)
        weight = np.zeros(nl)
        for j in range(w):
            for s in range(spp):
                u = ((j + (s % 2 + np.random.random()) / 2) / w - .5) * 2 * zoom
                v = (.5 - (i + (s // 2 % 2 + np.random.random()) / 2) / h) * 2 * zoom * h / w
                dx, dy, dz = ahead[0] + u * right[0] + v * up[0], ahead[1] + u * right[1] + v * up[1], ahead[2] + u * right[2] + v * up[2]
                m = 1 / math.sqrt(dx * dx + dy * dy + dz * dz)
                dx, dy, dz = dx * m, dy * m, dz * m
                t, who, nx, ny, nz = _trace(P, G, lo, hi, cam[0], cam[1], cam[2], dx, dy, dz, 1e9, False)
                tf = -cam[2] / dz if dz < 0 else 1e9
                glow = 0.0
                if tf < t:
                    t, who, nx, ny, nz = tf, -2, 0.0, 0.0, 1.0
                x, y, z = cam[0] + t * dx, cam[1] + t * dy, cam[2] + t * dz
                if who == -2 and not (0 <= x <= room[0] and 0 <= y <= room[1]) or who == -1:
                    out[i, j, 1] += .216                                 # the desktop around the model
                    out[i, j, 2] += .216
                    out[i, j, 4] += 1
                    out[i, j, 10] -= 50
                    continue
                if who == -2:
                    c = F[min(int(y * ppm), F.shape[0] - 1), min(int(x * ppm), F.shape[1] - 1)]
                    cr, cg, cb = c[0], c[1], c[2]
                else:
                    q = P[who]
                    cr, cg, cb, glow = q[9], q[10], q[11], q[12]
                    if q[13] > 0 and ny < -.9:
                        tu, tv = (x - q[1] + q[4]) / (2 * q[4]), (q[3] + q[6] - z) / (2 * q[6])
                        c = T[int(q[13]), min(max(int(tv * T.shape[1]), 0), T.shape[1] - 1), min(max(int(tu * T.shape[2]), 0), T.shape[2] - 1)]
                        cr, cg, cb = c[0], c[1], c[2]
                x, y, z = x + nx * 2e-3, y + ny * 2e-3, z + nz * 2e-3
                total = 0.0
                for k in range(nl):
                    lx, ly, lz = lamps[k, 0] - x, lamps[k, 1] - y, lamps[k, 2] - z
                    d2 = lx * lx + ly * ly + lz * lz
                    e = lamps[k, 3] / math.pi * max(lz, 0.0) * max(nx * lx + ny * ly + nz * lz, 0.0) / (d2 * d2)
                    weight[k] = e
                    total += e
                seen = 0.0
                if total > 0:
                    for _ in range(rays):
                        pick, k = np.random.random() * total, 0
                        while k < nl - 1 and pick > weight[k]:
                            pick -= weight[k]
                            k += 1
                        lx, ly, lz = lamps[k, 0] + (np.random.random() - .5) * 1.2 - x, lamps[k, 1] + (np.random.random() - .5) * .3 - y, lamps[k, 2] - z
                        n = math.sqrt(lx * lx + ly * ly + lz * lz)
                        _, hit, _, _, _ = _trace(P, G, lo, hi, x, y, z, lx / n, ly / n, lz / n, n, True)
                        seen += hit == -1
                    seen /= rays
                open_ = 0.0
                for _ in range(rays):
                    while True:
                        ax, ay, az = np.random.random() * 2 - 1, np.random.random() * 2 - 1, np.random.random() * 2 - 1
                        n2 = ax * ax + ay * ay + az * az
                        if .01 < n2 < 1:
                            break
                    n = 1 / math.sqrt(n2)
                    ax, ay, az = nx * 1.01 + ax * n, ny * 1.01 + ay * n, nz * 1.01 + az * n
                    n = 1 / math.sqrt(ax * ax + ay * ay + az * az)
                    ax, ay, az = ax * n, ay * n, az * n
                    reach = 1.6
                    if az < 0 and -z / az < reach:
                        open_ += .35
                        continue
                    _, hit, _, _, _ = _trace(P, G, lo, hi, x, y, z, ax, ay, az, reach, True)
                    open_ += hit == -1
                open_ /= rays
                light = .0017 * total * seen + .52 * open_ * (.8 + .2 * nz)
                for k, value in enumerate((cr, cg, cb, light, glow, nx, ny, nz, x, y, z)):
                    out[i, j, k] += value
            for k in range(11):
                out[i, j, k] /= spp
    return out


@njit(parallel=True, fastmath=True, cache=True)
def _smooth(a, passes):
    """Takes the grain out of the light: an average over neighbours that lie on the same surface, in growing steps."""
    h, w = a.shape[:2]
    light = a[:, :, 3].copy()
    kernel = (.0625, .25, .375, .25, .0625)
    for q in range(passes):
        step = 1 << q
        new = light.copy()
        for i in prange(h):
            for j in range(w):
                total = weight = 0.0
                for u in range(-2, 3):
                    for v in range(-2, 3):
                        y, x = i + u * step, j + v * step
                        if not (0 <= y < h and 0 <= x < w):
                            continue
                        n = a[i, j, 5] * a[y, x, 5] + a[i, j, 6] * a[y, x, 6] + a[i, j, 7] * a[y, x, 7]
                        if n < .8:
                            continue
                        off = abs((a[y, x, 8] - a[i, j, 8]) * a[i, j, 5] + (a[y, x, 9] - a[i, j, 9]) * a[i, j, 6] + (a[y, x, 10] - a[i, j, 10]) * a[i, j, 7])
                        k = kernel[u + 2] * kernel[v + 2] * n**8 * math.exp(-off * 40 - abs(light[y, x] - light[i, j]) * (2.0 + 3.0 * q))
                        total += k * light[y, x]
                        weight += k
                if weight > 0:
                    new[i, j] = total / weight
        light = new
    return light


def look(target, distance, azimuth, elevation):
    """Camera: azimuth 0 looks from the entrance side, positive goes to the right."""
    a, e = math.radians(azimuth), math.radians(elevation)
    ahead = np.array((-math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), -math.sin(e)))
    right = np.array((math.cos(a), math.sin(a), 0.0))
    return np.array(target) - distance * ahead, right, np.cross(right, ahead), ahead


def picture(d: Design, w: int, h: int, visitor=None, door=0.0, call="A 47", loop_level=1.0, view=((8.85, 5.0, 0.3), 34.0, -14.0, 49.0), zoom=.352, spp=4, rays=2, floor=None, seed=1) -> Image.Image:
    data = d.raw["luminaire_data"]
    lamps = np.array([(x, y, data[t]["z"], data[t]["flux"]) for t, x, y in d.lamps("L1", "L2", "L3")])
    P, G, lo, hi, T = build(d, visitor, door, call).arrays()
    F = floor_texture(d, loop_level) if floor is None else floor
    q = _image(P, G, lo, hi, T, F, lamps, *look(*view), w, h, zoom, spp, rays, np.array((d.w, d.d)), seed)
    light = _smooth(q, 4)[..., None] * np.array((1.06, 1.0, .93)) * 1.08
    a = np.clip(q[..., :3] * (light + q[..., 4:5]), 0, None)
    a = np.where(a < .7, a, .7 + .3 * (1 - np.exp(-(a - .7) / .3)))            # soft end of the bright parts
    return Image.fromarray((np.clip(a, 0, 1) ** (1 / 2.2) * 255 + .5).astype(np.uint8))


def on_line(line, s):
    """Point and direction at the distance s along a line, corners are rounded by looking a little ahead."""
    def at(q):
        for p, r in zip(line, line[1:], strict=False):
            n = math.hypot(r[0] - p[0], r[1] - p[1])
            if q <= n:
                return p[0] + (r[0] - p[0]) * q / n, p[1] + (r[1] - p[1]) * q / n
            q -= n
        return line[-1]
    pts = [at(max(0, s + o)) for o in np.linspace(-.45, .45, 9)]
    x, y = np.mean([p[0] for p in pts]), np.mean([p[1] for p in pts])
    return float(x), float(y), math.atan2(pts[-1][1] - pts[0][1], pts[-1][0] - pts[0][0])


FRAMES = 44


def frame(i: float) -> dict:
    """What happens at the moment i of the film, 0 to 56."""
    line = [(9.3, -2.0), (9.3, 1.2), (9.68, 2.2), (9.68, 5.0), (12.1, 5.1), (12.1, 6.35)]
    length = sum(math.dist(a, b) for a, b in zip(line, line[1:], strict=False))
    u = min(max((i - 4) / 40, 0), 1)
    s = length * (u * u * (3 - 2 * u)) if u < 1 else length
    x, y, yaw = on_line(line, s) if s < length - .45 else (line[-1][0], 6.0 + (s - length + .45) * .55, math.pi / 2)
    door = min(max((i - 4) / 7, 0), 1) * min(max((27 - i) / 7, 0), 1)
    glow = min(max((i - 40) / 8, 0), 1)
    zoom = .352 - .142 * (lambda q: q * q * (3 - 2 * q))(min(max((i - 14) / 34, 0), 1))
    f = (.352 - zoom) / .142
    return {"visitor": (x, y, yaw), "door": door, "loop_level": glow, "call": "A 47" if i < 12 else "A 48", "zoom": zoom, "view": ((8.85 + 2.0 * f, 5.0 + .8 * f, .3), 34.0, -14.0 + 4 * f, 49.0 - 3 * f)}


def main():
    d = load(DECEMBER)
    out = Path(sys.argv[2])
    w = int(sys.argv[3]) if len(sys.argv) > 3 else 1600
    if sys.argv[1] == "still":
        out.parent.mkdir(parents=True, exist_ok=True)
        picture(d, w, w * 9 // 16, visitor=(12.1, 6.2, math.pi / 2), spp=8, rays=2).save(out, **({"quality": 92} if out.suffix == ".jpg" else {}))
        return
    out.mkdir(parents=True, exist_ok=True)
    floors = {}
    for i in range(FRAMES):
        f = out / f"{i:03}.png"
        if f.exists():
            continue
        q = frame(i * 56 / FRAMES)
        k = round(q["loop_level"], 3)
        floors[k] = floors.get(k) if k in floors else floor_texture(d, k)
        picture(d, w, w * 9 // 16, floor=floors[k], spp=4, rays=1, seed=1, **q).save(f)
        print(i, flush=True)


if __name__ == "__main__":
    main()
