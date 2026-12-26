"""Signs: does the arrow lead to the exit, is the letter large enough, is the contrast high enough."""
from __future__ import annotations

import math

from .model import FACING, Design


def walk(sign: dict) -> tuple[float, float] | None:
    """Direction on the plan in which a person walks who looks at the sign and follows its arrow. None: go through the door below."""
    nx, ny = FACING[sign["faces"]]
    ahead = (-nx, -ny)                       # the reader looks against the side to which the sign is turned
    right = (ahead[1], -ahead[0])
    return {"up": ahead, "right": right, "left": (-right[0], -right[1]), "down": None}[sign["arrow"]]


def on_plan(sign: dict) -> tuple[float, float]:
    """The other way of reading: the arrow is a direction on the sheet."""
    return FACING[sign["arrow"]]


def leads_out(design: Design, sign: dict, way: tuple[float, float] | None) -> bool:
    """True when the direction brings the person nearer to the way out of the room in which the sign hangs."""
    room = design.room_of(sign["x"] + 0.2 * FACING[sign["faces"]][0], sign["y"] + 0.2 * FACING[sign["faces"]][1])
    door = design.door(room)
    if door is None:
        return False
    mid = (door["from"] + door["to"]) / 2
    ex, ey = (mid, door["at"]) if door["wall"] == "h" else (door["at"], mid)
    dx, dy = ex - sign["x"], ey - sign["y"]
    dist = math.hypot(dx, dy)
    if way is None:
        return dist < 0.75
    return dist < 0.75 or (way[0] * dx + way[1] * dy) / dist > 0.5


def luminance(colour: str) -> float:
    """Relative luminance of a colour #rrggbb (formula of WCAG)."""
    v = [int(colour[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in v)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: str, b: str) -> float:
    """Contrast ratio of WCAG, 1 to 21."""
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def smallest_letter(distance: float, acuity: float) -> float:
    """Height in mm of a letter that an eye with this acuity can just read: five minutes of arc at acuity 1.0."""
    return 1000 * distance * math.tan(math.radians(5 / 60)) / acuity


def acuity_needed(letter_mm: float, distance: float) -> float:
    return smallest_letter(distance, 1.0) / letter_mm
