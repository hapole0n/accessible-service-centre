"""Reads a design file. Everything else in the package works on the `Design` made here."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]
JUNE, DECEMBER = ROOT / "design" / "june.yaml", ROOT / "design" / "room.yaml"
WALL = 0.12  # thickness of the walls of the small rooms, m
FACING = {"up": (0.0, 1.0), "down": (0.0, -1.0), "left": (-1.0, 0.0), "right": (1.0, 0.0)}


@dataclass(frozen=True)
class Rect:
    """An axis parallel rectangle on the floor, metres."""

    x0: float
    y0: float
    x1: float
    y1: float

    @classmethod
    def of(cls, d: dict) -> Rect:
        return cls(d["x0"], d["y0"], d["x1"], d["y1"])

    @property
    def centre(self) -> tuple[float, float]:
        return (self.x0 + self.x1) / 2, (self.y0 + self.y1) / 2

    @property
    def area(self) -> float:
        return (self.x1 - self.x0) * (self.y1 - self.y0)

    def contains(self, x: float, y: float) -> bool:
        return self.x0 <= x <= self.x1 and self.y0 <= y <= self.y1

    def overlaps(self, other: Rect) -> bool:
        return self.x0 < other.x1 and other.x0 < self.x1 and self.y0 < other.y1 and other.y0 < self.y1


@dataclass(frozen=True)
class Device:
    """One socket, switch, button, panel. `h` is a height, a (low, high) band or None when the design does not say it."""

    type: str
    x: float
    y: float
    h: float | tuple[float, float] | None
    room: str
    control: bool = False
    circuit: str | None = None
    load: float = 0.0
    on: str | None = None


@dataclass
class Design:
    name: str
    raw: dict[str, Any]
    rooms: dict[str, Rect]
    seats: list[Rect]
    spaces: list[Rect]
    devices: list[Device] = field(default_factory=list)

    @property
    def w(self) -> float:
        return self.raw["room"]["w"]

    @property
    def d(self) -> float:
        return self.raw["room"]["d"]

    @property
    def doors(self) -> list[dict]:
        return self.raw["doors"]

    @property
    def desks(self) -> list[dict]:
        return self.raw["desks"]

    @property
    def furniture(self) -> list[dict]:
        return self.raw["furniture"]

    def door(self, room: str) -> dict | None:
        return next((d for d in self.doors if d["room"] == room), None)

    def room_of(self, x: float, y: float) -> str:
        for name, r in self.rooms.items():
            if r.x0 < x < r.x1 and r.y0 < y < r.y1:
                return name
        return "hall"

    def lamps(self, *types: str) -> list[tuple[str, float, float]]:
        return [(g["type"], *at) for g in self.raw["luminaires"] if g["type"] in types for at in g["at"]]

    def accessible_desk(self) -> dict:
        return next(d for d in self.desks if d["accessible"])

    def visitor_place(self, desk: dict) -> tuple[float, float]:
        """Middle of the place in front of a desk: a wheelchair of 1.20 m with the feet 0.45 m under the desk, so the head is 0.55 m before the edge."""
        return (desk["x0"] + desk["x1"]) / 2, desk["y0"] - 0.55


def load(path: str | Path) -> Design:
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    rooms = {k: Rect.of(v) for k, v in raw["rooms"].items()}
    s = raw["seats"]
    seats = [Rect(x, y, round(x + s["w"], 3), round(y + s["d"], 3)) for y in s["rows"] for x in s["cols"]]
    spaces = []
    for p in raw["wheelchair_spaces"]:
        w, d = p["w"] or 0.90, p["d"] or 1.40
        spaces.append(Rect(p["x"] - w / 2, p["y"] - d / 2, p["x"] + w / 2, p["y"] + d / 2))
    design = Design(raw["name"], raw, rooms, seats, spaces)
    for g in raw["devices"]:
        h = tuple(g["h"]) if isinstance(g["h"], list) else g["h"]
        for x, y in g["at"]:
            design.devices.append(Device(g["type"], x, y, h, g.get("room") or design.room_of(x, y), g.get("control", False), g.get("circuit"), g.get("load", 0.0), g.get("on")))
    return design


def luminaire_data(design: Design) -> tuple[dict, float, dict, float]:
    """Lamp data, maintenance factor, reflectances and ceiling height. June has none of them and borrows those of December."""
    raw = design.raw if "luminaire_data" in design.raw else yaml.safe_load(DECEMBER.read_text(encoding="utf-8"))
    return raw["luminaire_data"], raw["maintenance_factor"], raw["reflectances"], raw["room"]["h"]
