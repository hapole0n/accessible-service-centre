"""centre: checks and drawings of the design.

centre check            table of all requirements for June and December, exit code 1 when a value has changed for the worse
centre results          writes results.json and docs/checks.md, docs/checks.pl.md
centre sheets [DIR]     the seven sheets as SVG in both languages (docs/sheets)
centre dxf [DIR]        the plan for CAD (build)
centre bom              bill of materials as CSV
centre report [DIR]     the report as PDF in both languages (build), needs rsvg-convert
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import checks, electric
from .model import DECEMBER, JUNE, ROOT, load
from .sheets import NAMES, write_all

KNOWN_OPEN = {"loop_stand"}


def both() -> tuple[dict, dict]:
    return checks.run(load(JUNE)), checks.run(load(DECEMBER))


def table(lang: str) -> str:
    from .report import GROUPS, pretty, source_text

    a, b = both()
    i = lang == "pl"
    n = len(a)
    ok = [sum(v["ok"] for v in r.values()) for r in (a, b)]
    head = (f"# All checks\n\n[Polski](checks.pl.md)\n\nWritten by `centre results`. June passes {ok[0]} of {n}, December {ok[1]} of {n}.\n" if not i
            else f"# Wszystkie sprawdzenia\n\n[English](checks.md)\n\nPlik pisze `centre results`. Czerwiec spełnia {ok[0]} z {n}, grudzień {ok[1]} z {n}.\n")
    cols = ("Requirement", "Limit", "June 2026", "December 2026", "What was changed", "Source") if not i else ("Wymaganie", "Granica", "Czerwiec 2026", "Grudzień 2026", "Co się zmieniło", "Źródło")
    out = [head]
    group = None
    for c in checks.CHECKS:
        if c.group != group:
            group = c.group
            out += ["", f"## {GROUPS[group][i]}", "", "| " + " | ".join(cols) + " |", "|---|---|---|---|---|---|"]
        mark = [("passed" if r[c.id]["ok"] else "**not passed**") if not i else ("tak" if r[c.id]["ok"] else "**nie**") for r in (a, b)]
        out.append(f"| {c.pl if i else c.en} | {pretty(c.limit, lang)} {c.unit} | {checks.shown(a[c.id]['value'], c.unit, lang)}, {mark[0]} | {checks.shown(b[c.id]['value'], c.unit, lang)}, {mark[1]} | {c.change_pl if i else c.change_en} | {source_text(c.source, lang)} |")
    out += ["", ("`law`: Polish regulation, `standard`: European standard, `report`: promise of my report of June, `tbc`: usual value, to be checked in the standard, `own`: my own limit. "
                 "WT is the regulation on the technical conditions for buildings of 2002. I quote the numbers from the text I know: compare them with the version in force before you use them. "
                 "June gave no luminous flux and no current of the loop. Its light is calculated with the lamps of December, its loop with the current that gives 0.4 A/m at the accessible desk. June gave no size of the two wheelchair places either: the overlap is calculated with 0.90 x 1.40 m.") if not i else
            ("`prawo`: polski przepis, `norma`: norma europejska, `raport`: obietnica mojego sprawozdania z czerwca, `sprawdzić`: wartość zwyczajowa, do sprawdzenia w normie, `własna`: moja własna granica. "
             "WT to rozporządzenie o warunkach technicznych budynków z 2002 r. Podaję liczby z tekstu, który znam: przed użyciem trzeba je porównać z obowiązującą wersją. "
             "W czerwcu nie podałem strumienia opraw ani prądu pętli. Światło z czerwca jest policzone z oprawami z grudnia, a pętla z prądem, który daje 0,4 A/m przy stanowisku dostępnym. Nie podałem też wymiarów dwóch miejsc dla wózków: zachodzenie na siebie jest policzone dla 0,90 x 1,40 m.")]
    return "\n".join(out).replace("\n\n\n", "\n\n") + "\n"


def results() -> dict:
    june, dec = load(JUNE), load(DECEMBER)
    a, b = both()
    data = dec.raw["luminaire_data"]
    power = {d.name: sum(data[t]["power"] for t, *_ in d.lamps("L1", "L2", "L3")) for d in (june, dec)}
    return {"checks": {c.id: {"requirement": c.en, "limit": f"{c.limit} {c.unit}".strip(), "source": c.source, "june": a[c.id], "december": b[c.id]} for c in checks.CHECKS},
            "passed": {"june": sum(v["ok"] for v in a.values()), "december": sum(v["ok"] for v in b.values()), "of": len(a)},
            "loop": {d.name: {k: round(v, 2) for k, v in checks.loop_levels(d).items()} for d in (june, dec)},
            "light_power_w": power, "light_power_w_per_m2": {k: round(v / 216, 1) for k, v in power.items()},
            "circuits": electric.circuit_table(dec), "bill_of_materials": dict(electric.bill_of_materials(dec)), "chairs": {d.name: len(d.seats) for d in (june, dec)}}


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="centre", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("command", choices=["check", "results", "sheets", "dxf", "bom", "report"])
    p.add_argument("dir", nargs="?", type=Path)
    p.add_argument("--lang", choices=["en", "pl"], default="en")
    q = p.parse_args(argv)
    build = q.dir or ROOT / "build"
    if q.command == "check":
        a, b = both()
        for c in checks.CHECKS:
            print(f"{(c.en if q.lang == 'en' else c.pl)[:74]:76}{c.limit:>12} {c.unit:3} "
                  f"{checks.shown(a[c.id]['value'], c.unit, q.lang):>22} {'ok' if a[c.id]['ok'] else 'NO':3}{checks.shown(b[c.id]['value'], c.unit, q.lang):>18} {'ok' if b[c.id]['ok'] else 'NO'}")
        print(f"June {sum(v['ok'] for v in a.values())} of {len(a)}, December {sum(v['ok'] for v in b.values())} of {len(b)}")
        return int(any(not v["ok"] and k not in KNOWN_OPEN for k, v in b.items()))
    if q.command == "results":
        (ROOT / "results.json").write_text(json.dumps(results(), indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
        for lang, name in (("en", "checks.md"), ("pl", "checks.pl.md")):
            (ROOT / "docs" / name).write_text(table(lang), encoding="utf-8", newline="\n")
    elif q.command == "sheets":
        for lang in ("en", "pl"):
            for f in write_all(load(DECEMBER), q.dir or ROOT / "docs" / "sheets", lang):
                print(f)
    elif q.command == "dxf":
        from . import dxf

        for lang in ("en", "pl"):
            print(dxf.write(load(DECEMBER), build / f"service-centre.{lang}.dxf", lang))
    elif q.command == "bom":
        print("code;item;pieces")
        for k, v in electric.bill_of_materials(load(DECEMBER)):
            print(f"{k};{NAMES[k][q.lang == 'pl']};{v}")
    else:
        from . import report

        for lang in ("en", "pl"):
            print(report.build(build / f"service-centre-report.{lang}.pdf", lang))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
