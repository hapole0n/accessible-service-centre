"""The report as one PDF: text on A4, then the seven sheets on A3."""
from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

from pypdf import PdfReader, PdfWriter
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from . import checks, electric
from .model import DECEMBER, JUNE, ROOT, load
from .sheets import NAMES, write_all
from .svg import convert

FONTS = ROOT / "tools" / "style" / "fonts"
TEAL = colors.HexColor("#007a7a")

GROUPS = {"ways": ("Ways", "Drogi"), "doors": ("Doors and the toilet", "Drzwi i WC"), "reach": ("Heights", "Wysokości"), "power": ("Power", "Zasilanie"), "alarm": ("Call for help", "Wezwanie pomocy"),
          "escape": ("Way out", "Ewakuacja"), "light": ("Light", "Światło"), "hearing": ("Induction loop", "Pętla indukcyjna"), "signs": ("Signs", "Oznaczenia"), "drawing": ("Drawing", "Rysunek")}


def styles() -> dict[str, ParagraphStyle]:
    pdfmetrics.registerFont(TTFont("LS", str(FONTS / "LiberationSans-Regular.ttf")))
    pdfmetrics.registerFont(TTFont("LSB", str(FONTS / "LiberationSans-Bold.ttf")))
    pdfmetrics.registerFontFamily("LS", normal="LS", bold="LSB", italic="LS", boldItalic="LSB")
    p = ParagraphStyle("p", fontName="LS", fontSize=10, leading=14.5, spaceAfter=7, alignment=TA_LEFT)
    return {"p": p, "h1": ParagraphStyle("h1", p, fontName="LSB", fontSize=24, leading=29, spaceAfter=6), "h2": ParagraphStyle("h2", p, fontName="LSB", fontSize=14, leading=18, spaceBefore=10, spaceAfter=6, textColor=TEAL, keepWithNext=1),
            "small": ParagraphStyle("small", p, fontSize=7.8, leading=9.8, spaceAfter=0), "smallb": ParagraphStyle("smallb", p, fontName="LSB", fontSize=7.8, leading=9.8, spaceAfter=0),
            "cap": ParagraphStyle("cap", p, fontSize=8.5, leading=11, textColor=colors.HexColor("#555b63"))}


TEXT = {
    "en": {
        "title": "Accessible student service centre", "sub": "Electrical and low voltage installations. Study design, corrected in December 2026.", "by": "Oleh Kropyva",
        "warn": "<b>This is a study design. It was not built. It is not a project for a permit or for the execution of works.</b> The numbers from regulations and standards are quoted to show the method and have to be compared with the documents in force before anybody uses them.",
        "h_what": "What this is",
        "what": ["In June 2026 I handed in a concept for the course Universal Design: a service centre of 18 x 12 m with a waiting area, three desks, a consultation room, a toilet for everybody and a technical room, with sockets, light, emergency light, call system, induction loop and video intercom.",
                 "In December the same room was written down as data and checked by a program. The design of June passes {june} of {n} checks. The most visible mistake: the three small rooms, the toilet for everybody among them, have no door on any sheet. The corrected design passes {dec} of {n}."],
        "h_res": "All checks", "cols": ["Requirement", "Limit", "June", "December", "Source"],
        "src": "Sources: <b>law</b> Polish regulation (WT: technical conditions for buildings, 2002, with changes), <b>standard</b> number of the standard, <b>report</b> what my report of June promised, <b>tbc</b> usual value, to be checked in the standard, <b>own</b> my own limit. June gave no flux of the lamps, so both designs are calculated with the lamps of December and differ only in the positions.",
        "h_open": "What is still open",
        "open": ["The loop is right for a seated visitor. A standing visitor hears it {stand} dB weaker, outside of the 3 dB of EN 60118-4. The accessible desk is made for sitting, desk 3 for standing has no loop.",
                 "Light is calculated with the cosine law and one average value for the reflected part. Glare is not calculated.",
                 "Loads are assumed. Short circuit, impedance of the fault loop and selectivity are not calculated. Metal in the floor changes the field of the loop and is left out.",
                 "Nobody who uses a wheelchair, a white cane or a hearing aid has tried the design. That would be the first step before a real project."],
        "h_bom": "Bill of materials", "bom": ["Code", "Item", "Pieces"], "h_sheets": "Sheets", "sheets": "The seven sheets are at the end, on A3: plan, sockets, ceiling, way out, call system and loop, wall views, distribution board. Print them at 100 % and the plans are 1:75.",
        "page": "page", "cap": "View into the room without its ceiling, drawn from the data.",
    },
    "pl": {
        "title": "Dostępne Centrum Obsługi Studenta", "sub": "Instalacje elektryczne i teletechniczne. Projekt studencki, poprawiony w grudniu 2026.", "by": "Oleh Kropyva",
        "warn": "<b>To jest projekt studencki. Nie został zbudowany. Nie jest projektem budowlanym ani wykonawczym.</b> Liczby z przepisów i norm pokazują metodę, przed użyciem trzeba je porównać z obowiązującymi dokumentami.",
        "h_what": "Co to jest",
        "what": ["W czerwcu 2026 oddałem koncepcję na przedmiot Projektowanie uniwersalne: centrum obsługi 18 x 12 m z poczekalnią, trzema stanowiskami, pokojem konsultacji, WC dostępnym i pomieszczeniem technicznym, a w nim gniazda, światło, oświetlenie awaryjne, system przyzywowy, pętlę indukcyjną i wideodomofon.",
                 "W grudniu ta sama sala została zapisana jako dane i sprawdzona programem. Projekt z czerwca spełnia {june} z {n} wymagań. Najbardziej widoczny błąd: trzy małe pomieszczenia, w tym WC dostępne, nie mają drzwi na żadnym arkuszu. Poprawiony projekt spełnia {dec} z {n}."],
        "h_res": "Wszystkie sprawdzenia", "cols": ["Wymaganie", "Granica", "Czerwiec", "Grudzień", "Źródło"],
        "src": "Źródła: <b>prawo</b> polski przepis (WT: warunki techniczne z 2002 r. ze zmianami), <b>norma</b> numer normy, <b>raport</b> to, co obiecywało moje sprawozdanie z czerwca, <b>sprawdzić</b> wartość zwyczajowa, do sprawdzenia w normie, <b>własna</b> moja własna granica. W czerwcu nie podałem strumienia opraw, więc oba projekty są policzone z oprawami z grudnia i różnią się tylko ich położeniem.",
        "h_open": "Co jest nadal otwarte",
        "open": ["Pętla jest dobra dla osoby siedzącej. Osoba stojąca słyszy ją o {stand} dB słabiej, poza 3 dB z EN 60118-4. Stanowisko dostępne jest do siedzenia, stanowisko 3 do stania nie ma pętli.",
                 "Światło jest liczone z prawem cosinusa i jedną średnią wartością dla części odbitej. Olśnienie nie jest policzone.",
                 "Moce są założone. Zwarcia, impedancja pętli zwarcia i selektywność nie są policzone. Metal w podłodze zmienia pole pętli i jest pominięty.",
                 "Nikt, kto używa wózka, białej laski albo aparatu słuchowego, nie wypróbował tego projektu. To byłby pierwszy krok przed prawdziwym projektem."],
        "h_bom": "Zestawienie materiałów", "bom": ["Kod", "Element", "Sztuk"], "h_sheets": "Arkusze", "sheets": "Na końcu jest siedem arkuszy A3: rzut, gniazda, sufit, ewakuacja, system przyzywowy i pętla, widoki ścian, rozdzielnica. Wydruk w skali 100 % daje rzuty 1:75.",
        "page": "strona", "cap": "Widok do sali bez sufitu, narysowany z danych.",
    },
}


def pretty(limit: str, lang: str) -> str:
    s = limit.replace(">=", "≥").replace("<=", "≤")
    return s.replace(".", ",").replace("all", "wszystkie").replace("-3 to 3", "od -3 do 3") if lang == "pl" else s


def source_text(source: str, lang: str) -> str:
    if lang == "pl":
        for a, b in (("law", "prawo"), ("standard", "norma"), ("report", "raport"), ("tbc", "sprawdzić"), ("own", "własna"), ("section", "rozdział"), ("table", "tabela"), ("annex", "załącznik"), ("Act on accessibility 2019", "ustawa o dostępności 2019")):
            source = source.replace(a, b)
    return source


def build(path: Path, lang: str) -> Path:
    if not shutil.which("rsvg-convert"):
        raise SystemExit("rsvg-convert is missing (package librsvg2-bin)")
    st, tx = styles(), TEXT[lang]
    june, dec = load(JUNE), load(DECEMBER)
    a, b = checks.run(june), checks.run(dec)
    num = {"june": sum(v["ok"] for v in a.values()), "dec": sum(v["ok"] for v in b.values()), "n": len(a), "stand": f"{abs(checks.loop_levels(dec)['standing']):.1f}"}
    if lang == "pl":
        num["stand"] = num["stand"].replace(".", ",")
    story = [Paragraph(tx["title"], st["h1"]), Paragraph(tx["sub"], st["p"]), Paragraph(tx["by"], st["p"])]
    hero = ROOT / "docs" / "assets" / "room.jpg"
    if hero.exists():
        story += [Image(str(hero), 170 * mm, 170 * mm * 9 / 16), Paragraph(tx["cap"], st["cap"])]
    story += [Paragraph(tx["warn"], st["p"]), Paragraph(tx["h_what"], st["h2"]), *(Paragraph(s.format(**num), st["p"]) for s in tx["what"]), PageBreak(), Paragraph(tx["h_res"], st["h2"])]
    rows = [[Paragraph(c, st["smallb"]) for c in tx["cols"]]]
    look = [("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dbeaea")), ("LINEBELOW", (0, 0), (-1, -1), 0.3, colors.HexColor("#c9cdd2")), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 1.6), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]
    group = None
    good, bad = colors.HexColor("#d9efdc"), colors.HexColor("#f6d5d2")
    for c in checks.CHECKS:
        if c.group != group:
            group = c.group
            rows.append([Paragraph(GROUPS[group][lang == "pl"], st["smallb"]), "", "", "", ""])
            look += [("SPAN", (0, len(rows) - 1), (-1, len(rows) - 1)), ("BACKGROUND", (0, len(rows) - 1), (-1, len(rows) - 1), colors.HexColor("#f2f4f5"))]
        i = len(rows)
        rows.append([Paragraph(c.en if lang == "en" else c.pl, st["small"]), Paragraph(f"{pretty(c.limit, lang)} {c.unit}", st["small"]), Paragraph(checks.shown(a[c.id]["value"], c.unit, lang), st["small"]),
                     Paragraph(checks.shown(b[c.id]["value"], c.unit, lang), st["small"]), Paragraph(source_text(c.source, lang), st["small"])])
        look += [("BACKGROUND", (2, i), (2, i), good if a[c.id]["ok"] else bad), ("BACKGROUND", (3, i), (3, i), good if b[c.id]["ok"] else bad)]
    story += [Table(rows, [68 * mm, 24 * mm, 25 * mm, 25 * mm, 36 * mm], repeatRows=1, style=TableStyle(look)), Spacer(1, 4 * mm), Paragraph(tx["src"], st["cap"]), Paragraph(tx["h_open"], st["h2"])]
    story += [Paragraph(f"{i}. " + s.format(**num), st["p"]) for i, s in enumerate(tx["open"], 1)]
    story += [Paragraph(tx["h_sheets"], st["h2"]), Paragraph(tx["sheets"], st["p"]), Paragraph(tx["h_bom"], st["h2"])]
    bom = [[Paragraph(c, st["smallb"]) for c in tx["bom"]]] + [[Paragraph(k, st["small"]), Paragraph(NAMES[k][lang == "pl"], st["small"]), Paragraph(str(v), st["small"])] for k, v in electric.bill_of_materials(dec)]
    story += [Table(bom, [20 * mm, 90 * mm, 20 * mm], repeatRows=1, hAlign="LEFT", style=TableStyle(look[:5]))]
    path.parent.mkdir(parents=True, exist_ok=True)

    def foot(canvas, doc):
        canvas.setFont("LS", 8)
        canvas.setFillColor(colors.HexColor("#6b7178"))
        canvas.drawString(16 * mm, 10 * mm, tx["title"] + ", " + ("study design, not built" if lang == "en" else "projekt studencki, niezbudowany"))
        canvas.drawRightString(194 * mm, 10 * mm, f"{tx['page']} {doc.page}")

    with tempfile.TemporaryDirectory() as tmp:
        text = Path(tmp) / "text.pdf"
        SimpleDocTemplate(str(text), pagesize=A4, leftMargin=16 * mm, rightMargin=16 * mm, topMargin=16 * mm, bottomMargin=18 * mm).build(story, onFirstPage=foot, onLaterPages=foot)
        out = PdfWriter()
        for p in PdfReader(str(text)).pages:
            out.add_page(p)
        for svg in write_all(dec, Path(tmp), lang):
            for p in PdfReader(str(convert(svg, svg.with_suffix(".pdf")))).pages:
                out.add_page(p)
        out.add_metadata({"/Title": tx["title"], "/Author": "Oleh Kropyva", "/Subject": tx["sub"]})
        out.compress_identical_objects()
        out.write(str(path))
    return path


