"""The other moving pictures and charts of the README, all drawn from the design files.

python tools/films.py banner | loop | light | film FRAMES_DIR | compare | sheets | mp4 OUT_DIR FRAMES_DIR
"""
from __future__ import annotations

import math
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tools"), str(ROOT / "tools/style")]
import okna as o  # noqa: E402
from okna import Box  # noqa: E402
from ostre import Ostry, zapisz  # noqa: E402

from centre import checks, light, loop  # noqa: E402
from centre.model import DECEMBER, JUNE, load  # noqa: E402
from centre.plan import Plan  # noqa: E402
from centre.svg import Svg, convert  # noqa: E402

ASSETS = ROOT / "docs/assets"
FONT = ROOT / "tools/style/fonts/LiberationSans-Bold.ttf"
PX = 6.0           # pixels per millimetre of paper in the films
PLACES = {"A": "desk 1", "B": "desk 2", "C": "desk 3"}


def font(size):
    return ImageFont.truetype(str(FONT), size)


class Picture:
    """The plan as layers of the same size, on which films are painted. pw, ph: pixels."""

    def __init__(self, path, pw, ph, margin=0.6):
        self.d, self.pw, self.ph = load(path), pw, ph
        self.k = min(pw / (self.d.w + 2 * margin), ph / (self.d.d + 2 * margin))
        self.ox, self.oy = (pw - self.d.w * self.k) / 2, (ph - self.d.d * self.k) / 2
        self.cache = {}

    def layer(self, *names) -> Image.Image:
        key = names
        if key not in self.cache:
            s = Svg(self.pw / PX, self.ph / PX, None)
            p = Plan(s, self.d, self.ox / PX, self.oy / PX, 1000 / (self.k / PX))
            for n in names:
                if n == "devices":
                    p.devices("PR", "LC", "RS", "LA", "VD", "OD", "LP", "S", heights=False)
                elif n == "people":
                    p.furniture(people=True)
                else:
                    getattr(p, n)()
            with tempfile.TemporaryDirectory() as t:
                self.cache[key] = Image.open(convert(s.save(Path(t) / "a.svg"), Path(t) / "a.png", self.pw)).convert("RGBA").resize((self.pw, self.ph))
        return self.cache[key]

    def xy(self, x, y):
        return self.ox + x * self.k, self.oy + (self.d.d - y) * self.k

    def grid(self, step):
        """Coordinates of the building for every step-th pixel."""
        j, i = np.meshgrid(np.arange(0, self.pw, step) + step / 2, np.arange(0, self.ph, step) + step / 2)
        return (j - self.ox) / self.k, self.d.d - (i - self.oy) / self.k


def wipe(im: Image.Image, f: float) -> Image.Image:
    """The part of a layer that is drawn already, from left to right."""
    if f >= 1:
        return im
    out = Image.new("RGBA", im.size)
    w = int(im.width * f)
    if w > 0:
        out.paste(im.crop((0, 0, w, im.height)), (0, 0))
    return out


def fade(im: Image.Image, f: float) -> Image.Image:
    if f >= 1:
        return im
    a = im.copy()
    a.putalpha(im.getchannel("A").point(lambda v: int(v * max(f, 0))))
    return a


def ramp(i, a, b):
    return min(max((i - a) / (b - a), 0.0), 1.0)


def wheelchair(im, pic: Picture, x, y, yaw):
    s = Svg(12, 12, None)
    p = Plan(s, pic.d, 0, 0, 1000 / (pic.k / 10))
    p.ox, p.oy = 6 - x * p.k, 6 - (pic.d.d - y) * p.k
    p.wheelchair(x, y, math.degrees(yaw), size=1.15)
    with tempfile.TemporaryDirectory() as t:
        c = Image.open(convert(s.save(Path(t) / "a.svg"), Path(t) / "a.png", 120)).convert("RGBA")
    px, py = pic.xy(x, y)
    im.alpha_composite(c, (int(px - 60), int(py - 60)))


def field(pic: Picture, phase: float, strength: float) -> Image.Image:
    """Level of the loop at the height of the ear as coloured rings."""
    q = loop.loop_of(pic.d)
    gx, gy = pic.grid(2)
    c = pic.d.visitor_place(pic.d.accessible_desk())
    level = loop.db(loop.vertical_field(q, gx, gy, 1.2, loop.current_for(q, *c)))
    a = np.clip((level + 18) / 18, 0, 1)
    rings = .55 + .45 * np.sin(level * 1.6 + phase)
    rgba = np.zeros((*a.shape, 4), np.uint8)
    rgba[..., :3] = (0, 176, 176)
    rgba[..., 3] = (190 * a * rings * strength).astype(np.uint8)
    return Image.fromarray(rgba).resize((pic.pw, pic.ph), Image.BILINEAR)


def tag(im, x, y, text, fill, fg="#ffffff", size=25):
    d = ImageDraw.Draw(im)
    f = font(size)
    w = d.textlength(text, font=f)
    d.rounded_rectangle([x - w / 2 - 9, y - size * .72, x + w / 2 + 9, y + size * .72], 7, fill=fill)
    d.text((x, y), text, font=f, fill=fg, anchor="mm")


def banner():
    fps, n, june_end, room_from = 10, 104, 20, 74
    pw, ph = 2 * 372, 2 * 216
    old, new = Picture(JUNE, pw, ph), Picture(DECEMBER, pw, ph)
    res = [checks.run(old.d), checks.run(new.d)]
    passed = [sum(v["ok"] for v in r.values()) for r in res]
    show = [("toilet has a door", "door_wc"), ("way into the toilet", "way_wc"), ("way between seats", "rows"), ("place behind the desk", "staff"), ("exit signs lead out", "exits"), ("light at the entrance", "light_entrance"), ("light on the desks", "light_desks"),
            ("loop at the seat", "loop_seat"), ("loop at the next desk", "loop_neighbour"), ("signs can be felt", "tactile")]
    route = [*new.d.raw["routes"]["desk"]]
    route[0] = [9.0, -0.35]
    length = sum(math.dist(a, b) for a, b in zip(route, route[1:], strict=False))
    paper = (251, 250, 247, 255)
    room = Image.new("RGBA", (pw, ph), (0, 128, 128, 255))
    photo = Image.open(ASSETS / "room.jpg").convert("RGB").resize((pw, round(pw * 9 / 16)), Image.LANCZOS)
    room.paste(photo, (0, (ph - photo.height) // 2))
    frames = []
    for i in range(n):
        s = Ostry(840, 280)
        c = s.window(8, 8, 252, 236, "accessible-service-centre", "info", status=["study design, not built"])
        s.text(c.x + 10, c.y + 4, "A room for", "h1s", o.NAVY)
        s.text(c.x + 10, c.y + 36, "everybody", "h1s", o.NAVY)
        s.lines(c.x + 11, c.y + 78, ["Sockets, light, alarm, signs and", "an induction loop for a student", "service centre of 18 x 12 m.", "", "In June 2026 I forgot the doors.", "In December a program checks", "the design and draws it again."], "ui", step=16)
        im = Image.new("RGBA", (pw, ph), paper)
        june = i < june_end
        pic = old if june else new
        if june:
            im.alpha_composite(pic.layer("floor", "walls", "furniture", "exit_signs", "routes"))       # complete at once: many places show only the first frame
            for x, y in ((2.0, 1.4), (5.5, 1.4), (15.5, 2.0)):
                tag(im, *pic.xy(x, y), "no door", "#c62828" if i % 8 < 5 else "#7d1717", size=21)
            title = "June 2026, as I handed it in"
        else:
            j = i - june_end
            im.alpha_composite(wipe(pic.layer("floor", "tactile", "walls"), ramp(j, 0, 7)))
            if j >= 24:
                im.alpha_composite(field(pic, -j * .5, ramp(j, 40, 46)))
            im.alpha_composite(wipe(pic.layer("furniture"), ramp(j, 4, 10)))
            im.alpha_composite(wipe(pic.layer("signs", "exit_signs"), ramp(j, 8, 14)))
            im.alpha_composite(fade(pic.layer("devices"), ramp(j, 44, 50)))
            if j > 9:
                u = ramp(j, 11, 41)
                dist = length * u * u * (3 - 2 * u)
                x, y, yaw = path_point(route, dist)
                if u == 1:
                    yaw = math.pi / 2
                wheelchair(im, pic, x, y, yaw)
            f = ramp(i, room_from, room_from + 8)
            if f > 0:
                im = Image.blend(im, room, f)
            title = "December 2026, corrected" if f < .5 else "The same room, calculated picture"
        w = s.window(266, 8, 382, 249 - 13, title, "house")
        s.foto(Box(w.x + 1, w.y + 1, pw // 2, ph // 2 - 5), im.convert("RGB").crop((0, 5, pw, ph - 5)))
        r = s.window(654, 8, 178, 236, "check", "term", status=[f"{passed[0 if june else 1]} of {len(res[0])} passed" if (june or i > june_end + 44) else "running"])
        s.sunken(Box(r.x + 1, r.y + 1, r.w - 2, r.h - 2), o.BLACK)
        k0 = i - june_end - 14
        for m, (label, key) in enumerate(show):
            old_ok, new_ok = res[0][key]["ok"], res[1][key]["ok"]
            ok = old_ok if june or m * 3 > k0 else new_ok
            s.text(r.x + 8, r.y + 7 + m * 18, "ok" if ok else "no", "term", o.GREEN if ok else (255, 96, 80))
            s.text(r.x + 28, r.y + 7 + m * 18, label, "term", (215, 215, 215))
        s.taskbar([("house", "accessible-service-centre"), ("house", "plan"), ("term", "check")], clock="10.06" if june else "26.12", active=1)
        frames.append(s.gotowa())
    ms = [int(1000 / fps)] * n
    ms[0] = 1200
    ms[-1] = 3200
    print("banner", zapisz(frames, ASSETS / "banner.webp", ms, quality=84, kmin=2, kmax=3))
    return frames, ms


def path_point(line, s):
    def at(q):
        for p, r in zip(line, line[1:], strict=False):
            n = math.dist(p, r)
            if q <= n:
                return p[0] + (r[0] - p[0]) * q / n, p[1] + (r[1] - p[1]) * q / n
            q -= n
        return tuple(line[-1])
    pts = [at(max(0, s + v)) for v in np.linspace(-.4, .4, 9)]
    return float(np.mean([p[0] for p in pts])), float(np.mean([p[1] for p in pts])), math.atan2(pts[-1][1] - pts[0][1], pts[-1][0] - pts[0][0])


def loop_film():
    """Level of the loop on a plane that moves from the head of a child to that of a tall person."""
    pw, ph = 2 * 404, 2 * 270
    pics = [Picture(JUNE, pw, ph), Picture(DECEMBER, pw, ph)]
    frames, ms, still = [], [], []
    n = 36
    data = []
    for pic in pics:
        q = loop.loop_of(pic.d)
        c = pic.d.visitor_place(pic.d.accessible_desk())
        data.append((q, loop.current_for(q, *c), pic.grid(4)))
    colours = np.array([(8, 20, 44), (20, 60, 96), (0, 118, 130), (60, 180, 160), (190, 225, 140), (255, 236, 150)], float)
    stops = np.array((-40, -30, -20, -10, -3, 3), float)
    for i in range(n):
        z = 1.35 - .35 * math.cos(2 * math.pi * i / n)
        s = Ostry(840, 332)
        for m, (pic, title) in enumerate(zip(pics, ("June: loop around two desks", "December: loop around the visitor"), strict=True)):
            q, current, (gx, gy) = data[m]
            level = loop.db(loop.vertical_field(q, gx, gy, z, current))
            rgb = np.stack([np.interp(level, stops, colours[:, k]) for k in range(3)], -1)
            im = Image.fromarray(rgb.astype(np.uint8)).resize((pw, ph), Image.BICUBIC).convert("RGBA")
            for name, strength in (("walls", 1.0), ("furniture", .55)):
                im.alpha_composite(fade(pic.layer(name), strength))
            x0, y0 = pic.xy(q.x0, q.y1)
            x1, y1 = pic.xy(q.x1, q.y0)
            ImageDraw.Draw(im).rectangle([x0, y0, x1, y1], outline="#ffffff", width=3)
            for desk in pic.d.desks:
                x, y = pic.d.visitor_place(desk)
                v = float(loop.db(loop.vertical_field(q, x, y, z, current)))
                px, py = pic.xy(x, y - 1.15)
                main_ = desk["accessible"]
                tag(im, px, py, f"{v:+.0f} dB" if abs(v) >= .5 else "0 dB", "#c62828" if (not main_ and v > -20) or (main_ and abs(v) > 3) else "#1b7f3b", size=21)
                a, b = pic.xy(x, y)
                ImageDraw.Draw(im).ellipse([a - 8, b - 8, a + 8, b + 8], fill="#ffffff", outline="#101010", width=2)
            w = s.window(6 + 416 * m, 6, 412, 300, title, "wave", active=m == 1)
            s.foto(Box(w.x, w.y + 1, pw // 2, ph // 2), im.convert("RGB"))
        s.text(12, 312, f"height of the ear {z:.2f} m, 0 dB = 0.4 A/m for a seated visitor at the accessible desk", "uib", o.WHITE)
        for k, (v, c) in enumerate(zip(stops, colours, strict=True)):
            s.rect(Box(590 + 40 * k, 311, 12, 12), tuple(int(e) for e in c))
            s.text(605 + 40 * k, 311, f"{v:.0f}", "ui", o.WHITE)
        frames.append(s.gotowa())
        ms.append(110)
        still.append(z)
    print("loop", zapisz(frames, ASSETS / "loop.webp", ms, quality=84, kmin=2, kmax=3))
    return frames, ms


def light_film():
    """The lamps go on one after another. Every frame is the calculated light of the lamps that are on."""
    pw, ph = 2 * 404, 2 * 270
    pics = [Picture(JUNE, pw, ph), Picture(DECEMBER, pw, ph)]
    steps = 24
    stops = np.array((0, 100, 200, 300, 400, 500, 650), float)
    colours = np.array([(20, 22, 48), (84, 66, 122), (190, 116, 100), (236, 170, 88), (248, 208, 116), (253, 234, 170), (255, 252, 236)], float)
    import copy

    from centre.model import Rect

    maps, lamps, value = [], [], []
    for pic in pics:
        d = pic.d
        order = sorted(d.lamps("L1", "L2", "L3"), key=lambda v: (-v[2], v[1]))
        got = []
        for i in range(steps + 1):
            part = copy.copy(d)
            part.raw = dict(d.raw)
            on = order[: round(len(order) * i / steps)]
            part.raw["luminaires"] = [{"type": t, "at": [[x, y]]} for t, x, y in on]
            x, y, e = light.map_of(part, 0.0, .1)
            desk = min(light.on_rect(part, Rect.of(q), q["h"] or .76).mean() for q in d.desks)
            got.append((e, on, desk, light.on_rect(part, Rect(7.2, .2, 12.8, 3.8), 0.0, .2).mean(), light.on_rect(part, Rect(.2, .2, 3.8, 2.8), 0.0, .2).mean()))
        maps.append(got)
        lamps.append(order)
        value.append(got[-1][2:])
    frames, ms = [], []
    for i in range(steps + 1):
        s = Ostry(840, 332)
        for m, (pic, title) in enumerate(zip(pics, ("June: 20 lamps", f"December: {len(lamps[1])} lamps"), strict=True)):
            e, on, desk, door, wc = maps[m][i]
            rgb = np.stack([np.interp(e[::-1], stops, colours[:, k]) for k in range(3)], -1).astype(np.uint8)
            im = Image.new("RGBA", (pw, ph), (45, 49, 56, 255))
            w0, h0 = round(pic.d.w * pic.k), round(pic.d.d * pic.k)
            im.paste(Image.fromarray(rgb).resize((w0, h0), Image.BICUBIC), (round(pic.ox), round(pic.oy)))
            im.alpha_composite(pic.layer("walls"))
            im.alpha_composite(fade(pic.layer("furniture"), .5))
            dr = ImageDraw.Draw(im)
            for t, x, y in on:
                a, b = (.6, .15) if t != "L3" else (.3, .3)
                dr.rectangle([*pic.xy(x - a, y + b), *pic.xy(x + a, y - b)], fill="#ffffff", outline="#8a5a00", width=2)
            if i:
                for (x, y), v, need in (((14.4, 5.5), desk, 500), ((10.1, 2.4), door, 200), ((2.0, 1.9), wc, 200)):
                    tag(im, *pic.xy(x, y), f"{v:.0f} lx", "#1b7f3b" if v >= need else "#c62828", size=23)
            w = s.window(6 + 416 * m, 6, 412, 300, title, "lamp", active=m == 1)
            s.foto(Box(w.x, w.y + 1, pw // 2, ph // 2), im.convert("RGB"))
        s.text(12, 312, "needed: 500 lx on the darkest desk, 200 lx at the entrance and in the toilet, the same lamps in both", "uib", o.WHITE)
        for k, (v, c) in enumerate(zip(stops, colours, strict=True)):
            s.rect(Box(612 + 32 * k, 311, 9, 12), tuple(int(q) for q in c))
            s.text(623 + 32 * k, 312, f"{v:.0f}", "small", o.WHITE)
        frames.append(s.gotowa())
        ms.append(140 if i else 500)
    ms[-1] = 3500
    print("light", zapisz(frames, ASSETS / "light.webp", ms, quality=84, kmin=2, kmax=3), value)
    return frames, ms


def room_film(folder):
    """The frames of tools/render.py in a window."""
    files = sorted(Path(folder).glob("*.png"))
    frames = []
    for f in files:
        im = Image.open(f).convert("RGB")
        s = Ostry(im.width // 2 + 20, im.height // 2 + 56)
        w = s.window(6, 6, im.width // 2 + 10, im.height // 2 + 45, "room.exe, the design of December", "house", status=["study design, not built", "computer picture, light from the calculated lamps"])
        s.foto(Box(w.x + 1, w.y, im.width // 2, im.height // 2), im)
        frames.append(s.gotowa())
    ms = [140] * len(frames)
    ms[0], ms[-1] = 900, 2600
    print("room", zapisz(frames, ASSETS / "room.webp", ms, quality=80, kmin=2, kmax=3))
    return frames, ms


def compare():
    """June and December side by side, mistakes of June with numbers."""
    pw, ph = 2 * 404, 2 * 280
    s = Ostry(840, 322)
    a, b = Picture(JUNE, pw, ph), Picture(DECEMBER, pw, ph)
    one = Image.new("RGBA", (pw, ph), (251, 250, 247, 255))
    for n in ("floor", "loop", "walls", "routes", "furniture", "circles", "exit_signs"):
        one.alpha_composite(a.layer(n))
    dr = ImageDraw.Draw(one)
    for i, (x, y) in enumerate(((2.0, 1.4), (5.7, 6.65), (12.45, 7.7), (14.35, 5.9), (17.3, 7.3), (13.0, 4.75), (10.0, 3.4), (8.75, 4.95)), 1):
        px, py = a.xy(x, y)
        dr.ellipse([px - 17, py - 17, px + 17, py + 17], fill="#c62828", outline="#ffffff", width=3)
        dr.text((px, py), str(i), font=font(23), fill="#ffffff", anchor="mm")
    two = Image.new("RGBA", (pw, ph), (251, 250, 247, 255))
    for n in ("floor", "tactile", "loop", "walls", "routes", "people", "signs", "exit_signs"):
        two.alpha_composite(b.layer(n))
    for m, (im, title) in enumerate(((one, "June 2026, as I handed it in"), (two, "December 2026, corrected"))):
        w = s.window(6 + 416 * m, 6, 412, 310, title, "house", active=m == 1)
        s.foto(Box(w.x, w.y + 1, pw // 2, ph // 2), im.convert("RGB"))
    Image.fromarray(s.gotowa()).save(ASSETS / "compare.png", optimize=True)


def sheets():
    """The wall views and the first sheet in windows."""
    from centre.sheets import write_all

    with tempfile.TemporaryDirectory() as t:
        files = write_all(load(DECEMBER), Path(t), "en")
        w = 1640
        big = [Image.open(convert(files[i], Path(t) / f"{i}.png", w * 2)).convert("RGB") for i in (0, 5)]
        k = 2 * w / 420
        for im, crop, name, title in ((big[0], (12, 27, 292, 230), "plan.png", "P-00, plan, ways and dimensions, 1:75"), (big[1], (12, 27, 412, 187), "walls.png", "P-05, heights and reach, 1:50")):
            c = im.crop([round(v * k) for v in crop])
            c = c.resize((w, round(c.height * w / c.width)), Image.LANCZOS)
            c = c.crop((0, 0, w, c.height // 2 * 2))
            s = Ostry(w // 2 + 20, c.height // 2 + 58)
            q = s.window(5, 5, w // 2 + 10, c.height // 2 + 48, title, "house", status=["study design, not built", "drawn from design/room.yaml"])
            s.foto(Box(q.x + 1, q.y + 1, w // 2, c.height // 2), c)
            Image.fromarray(s.gotowa()).save(ASSETS / name, optimize=True)


def mp4(out, folder):
    """The films as H.264 for the release."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for name, (frames, ms) in (("centre_june_december", banner()), ("centre_loop", loop_film()), ("centre_light", light_film()), ("centre_room", room_film(folder))):
        h, w = frames[0].shape[:2]
        p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", "20", "-i", "-", "-an", "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-map_metadata", "-1", str(out / f"{name}.mp4")], stdin=subprocess.PIPE)
        for f, t in zip(frames, ms, strict=True):
            for _ in range(max(1, round(t / 50))):
                p.stdin.write(f.tobytes())
        p.stdin.close()
        if p.wait():
            raise SystemExit("ffmpeg failed")


def main():
    jobs = {"banner": banner, "loop": loop_film, "light": light_film, "compare": compare, "sheets": sheets, "film": room_film, "mp4": mp4}
    if len(sys.argv) < 2 or sys.argv[1] not in jobs:
        raise SystemExit(__doc__)
    jobs[sys.argv[1]](*sys.argv[2:])


if __name__ == "__main__":
    main()
