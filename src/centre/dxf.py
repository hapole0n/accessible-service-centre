"""The plan as a DXF file for CAD programs: metres, one layer per installation, text instead of outlines."""
from __future__ import annotations

from pathlib import Path

import ezdxf
from ezdxf.enums import TextEntityAlignment

from .model import WALL, Design, Rect

LAYERS = {"A-WALL": 7, "A-DOOR": 8, "A-FURN": 9, "A-SANI": 9, "A-WAY": 4, "A-TACTILE": 2, "A-SIGN": 5, "A-TEXT": 7, "A-DIM": 8, "E-LIGHT": 30, "E-EMERGENCY": 3, "E-EXIT": 3, "E-SOCKET": 5, "E-CONTROL": 30, "E-BOARD": 7,
          "T-CALL": 1, "T-DOOR": 6, "T-LOOP": 4}
LAYER_OF = {"S": "E-CONTROL", "C": "E-CONTROL", "RG": "E-BOARD", "PR": "T-CALL", "LC": "T-CALL", "RS": "T-CALL", "LA": "T-CALL", "CP": "T-CALL", "VD": "T-DOOR", "OD": "T-DOOR", "EZ": "T-DOOR", "M": "T-DOOR", "ZS": "T-DOOR", "LP": "T-LOOP", "BT": "E-CONTROL"}


def _rect(msp, r: Rect, layer: str):
    msp.add_lwpolyline([(r.x0, r.y0), (r.x1, r.y0), (r.x1, r.y1), (r.x0, r.y1)], close=True, dxfattribs={"layer": layer})


def wall_pieces(design: Design) -> list[Rect]:
    """All walls as rectangles, with gaps where the doors are."""
    t, h = 0.30, WALL / 2
    w, d = design.w, design.d
    whole = [("h", 0.0, Rect(-t, -t, w + t, 0)), ("h", None, Rect(-t, d, w + t, d + t)), ("v", None, Rect(-t, 0, 0, d)), ("v", None, Rect(w, 0, w + t, d))]
    for r in design.rooms.values():
        if r.x0 > 0:
            whole.append(("v", r.x0, Rect(r.x0 - h, 0, r.x0 + h, r.y1 - h)))
        if r.x1 < w and not any(o.x0 == r.x1 for o in design.rooms.values()):
            whole.append(("v", r.x1, Rect(r.x1 - h, 0, r.x1 + h, r.y1 - h)))
        whole.append(("h", r.y1, Rect(r.x0 - h if r.x0 else 0, r.y1 - h, r.x1 + h if r.x1 < w else w, r.y1 + h)))
    out = []
    for kind, at, r in whole:
        lo, hi = (r.x0, r.x1) if kind == "h" else (r.y0, r.y1)
        for q in sorted((q for q in design.doors if q["wall"] == kind and q["at"] == at and lo < q["from"] < hi), key=lambda q: q["from"]):
            out.append(Rect(lo, r.y0, q["from"], r.y1) if kind == "h" else Rect(r.x0, lo, r.x1, q["from"]))
            lo = q["to"]
        out.append(Rect(lo, r.y0, hi, r.y1) if kind == "h" else Rect(r.x0, lo, r.x1, hi))
    return out


def write(design: Design, path: Path, lang: str = "en") -> Path:
    doc = ezdxf.new("R2010", setup=True)
    doc.header["$INSUNITS"] = 6      # metres
    for name, colour in LAYERS.items():
        doc.layers.add(name, color=colour)
    msp = doc.modelspace()
    for r in wall_pieces(design):
        _rect(msp, r, "A-WALL")
    for q in design.doors:
        a, b, at, w = q["from"], q["to"], q["at"], q["to"] - q["from"]
        if q["kind"] != "swing":
            msp.add_line((a, at), (b, at), dxfattribs={"layer": "A-DOOR"})
        elif q["wall"] == "h":
            msp.add_line((a, at), (a, at + w), dxfattribs={"layer": "A-DOOR"})
            msp.add_arc((a, at), w, 0, 90, dxfattribs={"layer": "A-DOOR"})
        else:
            msp.add_line((at, a), (at + w, a), dxfattribs={"layer": "A-DOOR"})
            msp.add_arc((at, a), w, 0, 90, dxfattribs={"layer": "A-DOOR"})
    for r in design.seats:
        _rect(msp, r, "A-FURN")
    for q in [*design.desks, *design.furniture]:
        _rect(msp, Rect.of(q), "A-FURN")
    for v in design.raw["wc"].values():
        if v:
            _rect(msp, Rect.of(v), "A-SANI")
    for line in design.raw["routes"].values():
        msp.add_lwpolyline(line, dxfattribs={"layer": "A-WAY", "linetype": "DASHED", "ltscale": 0.3})
    for line in design.raw.get("tactile_lines", []):
        msp.add_lwpolyline(line, dxfattribs={"layer": "A-TACTILE", "const_width": 0.3})
    q = design.raw["loop"]
    _rect(msp, Rect(q["x0"], q["y0"], q["x1"], q["y1"]), "T-LOOP")
    size = {"L1": (1.2, 0.3), "L2": (1.2, 0.3), "L3": (0.6, 0.6), "AW": (0.15, 0.15)}

    def label(s, x, y, layer, h=0.12):
        msp.add_text(s, height=h, dxfattribs={"layer": layer, "style": "LiberationSans"}).set_placement((x, y), align=TextEntityAlignment.MIDDLE_CENTER)

    for kind, x, y in design.lamps("L1", "L2", "L3", "AW"):
        w, h = size[kind]
        layer = "E-EMERGENCY" if kind == "AW" else "E-LIGHT"
        _rect(msp, Rect(x - w / 2, y - h / 2, x + w / 2, y + h / 2), layer)
        label(kind, x, y, layer, 0.1)
    for v in design.devices:
        layer = LAYER_OF.get(v.type, "E-SOCKET")
        msp.add_circle((v.x, v.y), 0.12, dxfattribs={"layer": layer})
        label(v.type, v.x, v.y, layer, 0.09)
        if v.h is not None:
            hs = v.h if isinstance(v.h, tuple) else (v.h,)
            label("h=" + "-".join(f"{h:.2f}" for h in hs), v.x, v.y - 0.2, layer, 0.07)
    for s in design.raw["exit_signs"]:
        _rect(msp, Rect(s["x"] - 0.2, s["y"] - 0.1, s["x"] + 0.2, s["y"] + 0.1), "E-EXIT")
        label(s["id"], s["x"], s["y"], "E-EXIT", 0.1)
    for s in design.raw["signs"]:
        label(s["text"][lang == "pl"], s["x"], s["y"] + 0.15, "A-SIGN")
    for (en, pl), x, y in ((("Toilet", "WC"), 1.05, 2.5), (("Technical room", "Pom. techniczne"), 5.5, 2.3), (("Consultation", "Konsultacje"), 16.3, 3.45), (("Waiting area", "Poczekalnia"), 4, 10.85), (("Service desks", "Stanowiska obsługi"), 13.6, 9.05)):
        label(en if lang == "en" else pl, x, y, "A-TEXT", 0.22)
    label("Study design, not built" if lang == "en" else "Projekt studencki, niezbudowany", 9, 13.4, "A-TEXT", 0.3)
    for base, a, b, angle in (((0, 12.8), (0, 12), (18, 12), 0), ((-0.8, 0), (0, 0), (0, 12), 90)):
        msp.add_linear_dim(base=base, p1=a, p2=b, angle=angle, dimstyle="EZDXF", override={"dimtxt": 0.2, "dimasz": 0.15, "dimlfac": 1}, dxfattribs={"layer": "A-DIM"}).render()
    path.parent.mkdir(parents=True, exist_ok=True)
    doc.saveas(path)
    return path


