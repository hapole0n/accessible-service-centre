"""Widths of the ways: how wide a disc can travel from the entrance to a place without touching anything.

The floor becomes a grid of 2 cm cells. The distance of every free cell to the nearest obstacle is known, and the widest way
is found by raising the radius until the start and the goal are no longer connected.
"""
from __future__ import annotations

import numpy as np
from scipy import ndimage

from .model import WALL, Design, Rect

CELL = 0.02


def _fill(grid: np.ndarray, r: Rect, value: bool) -> None:
    i0, i1 = int(round(r.y0 / CELL)), int(round(r.y1 / CELL))
    j0, j1 = int(round(r.x0 / CELL)), int(round(r.x1 / CELL))
    grid[max(i0, 0) : max(i1, 0), max(j0, 0) : max(j1, 0)] = value


def floor_grid(design: Design, spaces_taken: bool = True) -> np.ndarray:
    """True where the floor is free. Wheelchair spaces count as taken, because somebody may sit there."""
    free = np.ones((int(round(design.d / CELL)), int(round(design.w / CELL))), bool)
    t = WALL / 2
    for r in design.rooms.values():
        for wall in (Rect(r.x0 - t, r.y0, r.x0 + t, r.y1), Rect(r.x1 - t, r.y0, r.x1 + t, r.y1), Rect(r.x0, r.y0 - t, r.x1, r.y0 + t), Rect(r.x0, r.y1 - t, r.x1, r.y1 + t)):
            _fill(free, wall, False)
    for d in design.doors:
        if d["room"] == "hall":
            continue
        if d["wall"] == "h":
            _fill(free, Rect(d["from"], d["at"] - t, d["to"], d["at"] + t), True)
        else:
            _fill(free, Rect(d["at"] - t, d["from"], d["at"] + t, d["to"]), True)
    things = [*design.seats, *(design.spaces if spaces_taken else []), *(Rect.of(d) for d in design.desks), *(Rect.of(f) for f in design.furniture)]
    things += [Rect.of(v) for v in design.raw["wc"].values() if v]
    for r in things:
        _fill(free, r, False)
    return free


def clearance(free: np.ndarray) -> np.ndarray:
    """Distance in metres from the middle of every free cell to the nearest obstacle or outer wall."""
    padded = np.pad(free, 1, constant_values=False)
    return ndimage.distance_transform_edt(padded)[1:-1, 1:-1] * CELL - CELL / 2


def _cell(p: tuple[float, float], shape: tuple[int, int]) -> tuple[int, int]:
    return min(int(p[1] / CELL), shape[0] - 1), min(int(p[0] / CELL), shape[1] - 1)


def widest_way(dist: np.ndarray, start: tuple[float, float], goal: tuple[float, float]) -> float:
    """Diameter of the largest disc that gets from start to goal, 0 when there is no way at all."""
    a, b = _cell(start, dist.shape), _cell(goal, dist.shape)
    lo, hi = 0.0, float(min(dist[a], dist[b]))
    if hi <= 0:
        return 0.0

    def connected(r: float) -> bool:
        lab, _ = ndimage.label(dist >= r, structure=np.ones((3, 3)))
        return lab[a] != 0 and lab[a] == lab[b]

    if not connected(CELL / 2):
        return 0.0
    while hi - lo > CELL / 4:
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if connected(mid) else (lo, mid)
    return 2 * lo


def largest_circle(dist: np.ndarray, near: tuple[float, float], within: float) -> tuple[float, tuple[float, float]]:
    """Largest free circle with its centre at most `within` metres from a point: diameter and centre."""
    yy, xx = np.indices(dist.shape)
    x, y = (xx + 0.5) * CELL, (yy + 0.5) * CELL
    d = np.where(np.hypot(x - near[0], y - near[1]) <= within, dist, -1.0)
    i, j = np.unravel_index(int(np.argmax(d)), d.shape)
    return 2 * float(d[i, j]), (float(x[i, j]), float(y[i, j]))


def row_gap(design: Design) -> float:
    """Free width between two rows of seats."""
    s = design.raw["seats"]
    rows = sorted(s["rows"])
    return min(b - a for a, b in zip(rows, rows[1:], strict=False)) - s["d"]


def crosses_wall(design: Design, line: list[list[float]]) -> int:
    """How many times a line on the plan goes through a wall where there is no door."""
    hits = 0
    for r in design.rooms.values():
        sides = [("v", r.x0, r.y0, r.y1), ("v", r.x1, r.y0, r.y1), ("h", r.y0, r.x0, r.x1), ("h", r.y1, r.x0, r.x1)]
        for kind, at, lo, hi in sides:
            k = 0 if kind == "v" else 1
            for p, q in zip(line, line[1:], strict=False):
                if (p[k] - at) * (q[k] - at) >= 0:
                    continue
                s = p[1 - k] + (at - p[k]) / (q[k] - p[k]) * (q[1 - k] - p[1 - k])
                door = any(d["wall"] == kind and d["at"] == at and d["from"] <= s <= d["to"] for d in design.doors)
                hits += lo < s < hi and not door
    return hits


def wall_distance(design: Design, x: float, y: float) -> float:
    """Distance from a point to the nearest wall."""
    best = min(x, y, design.w - x, design.d - y)
    for r in design.rooms.values():
        for ax, ay, bx, by in ((r.x0, r.y0, r.x0, r.y1), (r.x1, r.y0, r.x1, r.y1), (r.x0, r.y0, r.x1, r.y0), (r.x0, r.y1, r.x1, r.y1)):
            px, py = min(max(x, ax), bx), min(max(y, ay), by)
            best = min(best, float(np.hypot(x - px, y - py)))
    return best
