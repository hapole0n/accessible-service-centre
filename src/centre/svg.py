"""A small SVG canvas. The unit is one millimetre of paper, so a scale of 1:75 is really 1:75."""
from __future__ import annotations

import subprocess
from html import escape
from pathlib import Path

INK, GREY, PALE = "#1f2328", "#8b9098", "#eceef0"
FONT = "Liberation Sans, Arimo, Arial, Helvetica, sans-serif"


def n(v: float) -> str:
    return f"{v:.2f}".rstrip("0").rstrip(".") or "0"


class Svg:
    def __init__(self, w: float, h: float, background: str | None = "#ffffff"):
        self.w, self.h = w, h
        self.items: list[str] = []
        self.defs: list[str] = []
        if background:
            self.rect(0, 0, w, h, fill=background, stroke=None)

    @staticmethod
    def _style(fill, stroke, sw, dash=None, op=None, cap=None) -> str:
        s = f' fill="{fill or "none"}"'
        if stroke:
            s += f' stroke="{stroke}" stroke-width="{n(sw)}"'
        if dash:
            s += f' stroke-dasharray="{dash}"'
        if op is not None:
            s += f' opacity="{n(op)}"'
        if cap:
            s += f' stroke-linecap="{cap}" stroke-linejoin="{cap}"'
        return s

    def rect(self, x, y, w, h, fill=None, stroke=INK, sw=0.18, dash=None, rx=0, op=None):
        r = f' rx="{n(rx)}"' if rx else ""
        self.items.append(f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}"{r}{self._style(fill, stroke, sw, dash, op)}/>')

    def line(self, pts, stroke=INK, sw=0.18, dash=None, fill=None, close=False, op=None, cap=None):
        d = "M" + " L".join(f"{n(x)} {n(y)}" for x, y in pts) + ("Z" if close else "")
        self.items.append(f'<path d="{d}"{self._style(fill, stroke, sw, dash, op, cap)}/>')

    def path(self, d, stroke=INK, sw=0.18, fill=None, dash=None, op=None, cap=None):
        self.items.append(f'<path d="{d}"{self._style(fill, stroke, sw, dash, op, cap)}/>')

    def circle(self, x, y, r, fill=None, stroke=INK, sw=0.18, dash=None, op=None):
        self.items.append(f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(r)}"{self._style(fill, stroke, sw, dash, op)}/>')

    def text(self, x, y, s, size=2.6, bold=False, fill=INK, anchor="start", rotate=0, halo=None):
        """size is the height of the letters in millimetres of the font body, y is the base line."""
        t = f' transform="rotate({n(rotate)} {n(x)} {n(y)})"' if rotate else ""
        b = ' font-weight="bold"' if bold else ""
        a = f' text-anchor="{anchor}"' if anchor != "start" else ""
        k = f' stroke="{halo}" stroke-width="{n(size * 0.28)}" stroke-linejoin="round" paint-order="stroke"' if halo else ""
        self.items.append(f'<text x="{n(x)}" y="{n(y)}" font-size="{n(size)}" fill="{fill}"{b}{a}{k}{t}>{escape(str(s))}</text>')

    def raw(self, s: str):
        self.items.append(s)

    def source(self) -> str:
        defs = f"<defs>{''.join(self.defs)}</defs>" if self.defs else ""
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{n(self.w)}mm" height="{n(self.h)}mm" viewBox="0 0 {n(self.w)} {n(self.h)}" font-family="{FONT}">'
                + defs + "\n" + "\n".join(self.items) + "\n</svg>\n")

    def save(self, path: str | Path) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.source(), encoding="utf-8", newline="\n")
        return path


def convert(svg: str | Path, out: str | Path, width: int | None = None) -> Path:
    """SVG to PNG or PDF with rsvg-convert (package librsvg2-bin)."""
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["rsvg-convert", "-f", out.suffix[1:], "-o", str(out)]
    if width:
        cmd += ["-w", str(width)]
    subprocess.run([*cmd, str(svg)], check=True)
    return out
