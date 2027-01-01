"""Illuminance by the simplest calculation that can be checked: every lamp is a flat surface that shines with the cosine law.

Direct light: the lamp is cut into small pieces, each gives E = I cos(a) cos(b) / r^2. Reflected light: one average value per
room, the usual formula of the integrating sphere. Walls of the small rooms stop the light. Furniture does not.
A real project needs the photometric files of the chosen lamps and a program such as DIALux.
"""
from __future__ import annotations

import numpy as np

from .model import Design, luminaire_data


def lambert(px: np.ndarray, py: np.ndarray, pz: float, x: float, y: float, z: float, w: float, d: float, flux: float, n: tuple[int, int] = (6, 3)) -> np.ndarray:
    """Horizontal illuminance (lx) at height pz from a downward flat lamp w x d in the ceiling at height z."""
    e = np.zeros(np.broadcast(px, py).shape)
    h = z - pz
    for i in range(n[0]):
        for j in range(n[1]):
            dx = px - (x + ((i + 0.5) / n[0] - 0.5) * w)
            dy = py - (y + ((j + 0.5) / n[1] - 0.5) * d)
            r2 = dx * dx + dy * dy + h * h
            e += h * h / (r2 * r2)
    return e * flux / (np.pi * n[0] * n[1])


def _visible(design: Design, room: str, lx: float, ly: float, px: np.ndarray, py: np.ndarray) -> np.ndarray:
    """False where a small room stands between a lamp of the hall and a point of the hall."""
    ok = np.ones(np.broadcast(px, py).shape, bool)
    if room != "hall":
        return ok
    dx, dy = px - lx, py - ly
    dx, dy = np.where(np.abs(dx) < 1e-9, 1e-9, dx), np.where(np.abs(dy) < 1e-9, 1e-9, dy)
    for r in design.rooms.values():
        ax, bx = (r.x0 - lx) / dx, (r.x1 - lx) / dx
        ay, by = (r.y0 - ly) / dy, (r.y1 - ly) / dy
        t0 = np.maximum(np.minimum(ax, bx), np.minimum(ay, by))
        t1 = np.minimum(np.maximum(ax, bx), np.maximum(ay, by))
        ok &= ~((t0 < t1 - 1e-6) & (t1 > 1e-6) & (t0 < 1 - 1e-6))
    return ok


def room_mask(design: Design, room: str, px: np.ndarray, py: np.ndarray) -> np.ndarray:
    if room != "hall":
        r = design.rooms[room]
        return (px > r.x0) & (px < r.x1) & (py > r.y0) & (py < r.y1)
    ok = np.ones(np.broadcast(px, py).shape, bool)
    for r in design.rooms.values():
        ok &= ~((px > r.x0) & (px < r.x1) & (py > r.y0) & (py < r.y1))
    return ok


def _surfaces(design: Design, room: str, height: float) -> tuple[float, float]:
    """Area of the floor and of the walls of a room."""
    if room != "hall":
        r = design.rooms[room]
        return r.area, 2 * (r.x1 - r.x0 + r.y1 - r.y0) * height
    floor = design.w * design.d - sum(r.area for r in design.rooms.values())
    return floor, 2 * (design.w + design.d) * height      # the small rooms stand in corners, so the length of the walls does not change


def illuminance(design: Design, px: np.ndarray, py: np.ndarray, pz: float = 0.0, types: tuple[str, ...] = ("L1", "L2", "L3"), reflected: bool = True) -> np.ndarray:
    """Maintained horizontal illuminance on points of the plan at height pz."""
    data, mf, rho, height = luminaire_data(design)
    px, py = np.broadcast_arrays(np.asarray(px, float), np.asarray(py, float))
    total = np.zeros(px.shape)
    for room in ("hall", *design.rooms):
        mask = room_mask(design, room, px, py)
        if not mask.any():
            continue
        lamps = [(t, x, y) for t, x, y in design.lamps(*types) if design.room_of(x, y) == room]
        flux = 0.0
        x, y = px[mask], py[mask]
        e = np.zeros(x.shape)
        for t, lx, ly in lamps:
            q = data[t]
            flux += q["flux"]
            e += lambert(x, y, pz, lx, ly, q["z"], q["w"], q["d"], q["flux"]) * _visible(design, room, lx, ly, x, y)
        if reflected and flux:
            floor, walls = _surfaces(design, room, height)
            gx, gy = np.meshgrid(np.arange(0.1, design.w, 0.2), np.arange(0.1, design.d, 0.2))
            m = room_mask(design, room, gx, gy)
            on_floor = 0.0
            for t, lx, ly in lamps:
                q = data[t]
                on_floor += float((lambert(gx[m], gy[m], 0.0, lx, ly, q["z"], q["w"], q["d"], q["flux"], (2, 1)) * _visible(design, room, lx, ly, gx[m], gy[m])).sum()) * 0.04
            on_floor = min(on_floor, flux)
            first = on_floor * rho["floor"] + (flux - on_floor) * rho["walls"]
            area = 2 * floor + walls
            mean = (floor * (rho["floor"] + rho["ceiling"]) + walls * rho["walls"]) / area
            e += first / (area * (1 - mean))
        total[mask] = e * mf
    return total


def map_of(design: Design, pz: float = 0.0, step: float = 0.1, **kw) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    x, y = np.arange(step / 2, design.w, step), np.arange(step / 2, design.d, step)
    gx, gy = np.meshgrid(x, y)
    return x, y, illuminance(design, gx, gy, pz, **kw)


def on_rect(design: Design, r, pz: float, step: float = 0.1, **kw) -> np.ndarray:
    x = np.linspace(r.x0 + 0.05, r.x1 - 0.05, max(2, round((r.x1 - r.x0) / step)))
    y = np.linspace(r.y0 + 0.05, r.y1 - 0.05, max(2, round((r.y1 - r.y0) / step)))
    return illuminance(design, *np.meshgrid(x, y), pz, **kw)


def along(line: list[list[float]], step: float = 0.1) -> tuple[np.ndarray, np.ndarray]:
    """Points along a polyline."""
    xs, ys = [], []
    for (ax, ay), (bx, by) in zip(line, line[1:], strict=False):
        n = max(2, int(np.hypot(bx - ax, by - ay) / step))
        xs.append(np.linspace(ax, bx, n))
        ys.append(np.linspace(ay, by, n))
    return np.concatenate(xs), np.concatenate(ys)
