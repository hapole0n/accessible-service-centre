"""Length of the circuits, current and voltage drop, each with the voltage of the circuit. The whole load is put at the far end, so the result is on the safe side."""
from __future__ import annotations

from .model import Design

COPPER = 56.0  # conductivity at 20 degrees, m / (ohm mm2)


def circuit_table(design: Design) -> list[dict]:
    board = next(d for d in design.devices if d.type == "RG")
    data = design.raw["luminaire_data"]
    ceiling = design.raw["room"]["h"]
    rows = []
    for c in design.raw["circuits"]:
        points = [(d.x, d.y, d.h, d.load) for d in design.devices if d.circuit == c["id"]]
        points += [(x, y, data[t]["z"], data[t]["power"]) for t, x, y in design.lamps(*c.get("of", []))]
        if c["id"] == "F3":
            points += [(s["x"], s["y"], s["h"], 4) for s in design.raw["exit_signs"]]
        length = max(abs(x - board.x) + abs(y - board.y) + (ceiling - board.h) + (ceiling - h) for x, y, h, _ in points)
        power = sum(p[3] for p in points)
        volt = c.get("volt", 230)
        drop = 100 * 2 * power * length / (COPPER * c["mm2"] * volt**2)
        rows.append({"id": c["id"], "name": c["name"], "breaker": c["breaker"], "mm2": c["mm2"], "kind": c["kind"], "volt": volt, "points": len(points), "power_w": power,
                     "length_m": round(length, 1), "current_a": round(power / volt, 2), "drop_percent": round(drop, 2)})
    return rows


def bill_of_materials(design: Design) -> list[tuple[str, int]]:
    count: dict[str, int] = {}
    for d in design.devices:
        count[d.type] = count.get(d.type, 0) + 1
    for t, *_ in design.lamps("L1", "L2", "L3", "AW"):
        count[t] = count.get(t, 0) + 1
    count["EW"] = len(design.raw["exit_signs"])
    count["SIGN"] = len(design.raw["signs"])
    return sorted(count.items())
