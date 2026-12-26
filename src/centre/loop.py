"""Magnetic field of an induction loop by the law of Biot and Savart.

A hearing aid in position T hears the vertical part of the field. The unit is A/m, the reference of EN 60118-4 is 0.4 A/m.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

REFERENCE = 0.4  # A/m, peak level of speech in EN 60118-4
SEATED, STANDING = 1.20, 1.70  # listening heights, m


@dataclass(frozen=True)
class Loop:
    x0: float
    y0: float
    x1: float
    y1: float
    z: float = 0.0
    turns: int = 1

    @property
    def centre(self) -> tuple[float, float]:
        return (self.x0 + self.x1) / 2, (self.y0 + self.y1) / 2

    @property
    def length(self) -> float:
        return 2 * (self.x1 - self.x0 + self.y1 - self.y0) * self.turns

    def corners(self) -> list[tuple[float, float]]:
        return [(self.x0, self.y0), (self.x1, self.y0), (self.x1, self.y1), (self.x0, self.y1)]


def loop_of(design) -> Loop:
    q = design.raw["loop"]
    return Loop(q["x0"], q["y0"], q["x1"], q["y1"], q["z"], q["turns"])


def vertical_field(loop: Loop, px, py, pz, current: float = 1.0) -> np.ndarray:
    """Hz in A/m. Closed formula for a straight piece of wire, summed over the four sides."""
    px, py, pz = np.broadcast_arrays(np.asarray(px, float), np.asarray(py, float), np.asarray(pz, float))
    hz = np.zeros(px.shape)
    c = loop.corners()
    for (ax, ay), (bx, by) in zip(c, c[1:] + c[:1], strict=True):
        length = np.hypot(bx - ax, by - ay)
        ux, uy = (bx - ax) / length, (by - ay) / length
        rx, ry, rz = px - ax, py - ay, pz - loop.z
        along = rx * ux + ry * uy
        side = ux * ry - uy * rx                     # vertical part of (direction x distance)
        rho2 = np.maximum(side**2 + rz**2, 1e-9)
        s = along / np.sqrt(along**2 + rho2) + (length - along) / np.sqrt((length - along) ** 2 + rho2)
        hz += side / rho2 * s
    return hz * current * loop.turns / (4 * np.pi)


def summed_field(loop: Loop, x: float, y: float, z: float, current: float = 1.0, n: int = 4000) -> float:
    """The same by adding up n short pieces per side. Only for the tests."""
    hz = 0.0
    c = loop.corners()
    for (ax, ay), (bx, by) in zip(c, c[1:] + c[:1], strict=True):
        t = (np.arange(n) + 0.5) / n
        rx, ry = x - (ax + (bx - ax) * t), y - (ay + (by - ay) * t)
        r3 = (rx**2 + ry**2 + (z - loop.z) ** 2) ** 1.5
        hz += float((((bx - ax) * ry - (by - ay) * rx) / n / r3).sum())
    return hz * current * loop.turns / (4 * np.pi)


def current_for(loop: Loop, x: float, y: float, z: float = SEATED, field: float = REFERENCE) -> float:
    """Current that gives the wanted field at one point."""
    return field / abs(float(vertical_field(loop, x, y, z)))


def db(field) -> np.ndarray:
    """Level against 0.4 A/m."""
    return 20 * np.log10(np.maximum(np.abs(field), 1e-9) / REFERENCE)
