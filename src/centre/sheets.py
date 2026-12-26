"""The sheets of December: A3, plans at 1:75, wall views at 1:50, in English and Polish."""
from __future__ import annotations

from pathlib import Path

from . import checks, electric, light
from .model import Design
from .plan import AMBER, BLUE, GREEN, PURPLE, RED, TEAL, Plan
from .svg import GREY, INK, Svg
from .views import Wall

W, H = 420, 297
SHEETS = [
    ("P-00", "base", "Plan, ways and dimensions", "Rzut, drogi i wymiary", "1:75"),
    ("P-01", "sockets", "Sockets and circuits", "Gniazda i obwody", "1:75"),
    ("P-02", "ceiling", "Ceiling plan and light on the floor", "Rzut sufitu i światło na podłodze", "1:75"),
    ("P-03", "escape", "Emergency lighting and exit signs", "Oświetlenie awaryjne i znaki ewakuacyjne", "1:75"),
    ("P-04", "help", "Call system, induction loop, door and signs", "System przyzywowy, pętla, drzwi i oznaczenia", "1:75"),
    ("P-05", "walls", "Views of the walls, heights and reach", "Widoki ścian, wysokości i zasięg", "1:50"),
    ("P-06", "board", "Distribution board, single line diagram", "Rozdzielnica, schemat jednokreskowy", ""),
]
NAMES = {
    "G": ("double socket 230 V", "gniazdo podwójne 230 V"), "GW": ("socket for charging a wheelchair", "gniazdo do ładowania wózka"), "GF": ("socket block in the furniture, 230 V and RJ45", "kaseta meblowa 230 V i RJ45"),
    "IP": ("socket IP44", "gniazdo IP44"), "GK": ("socket of the ticket machine", "gniazdo biletomatu"), "BT": ("ticket machine, touch screen", "biletomat, ekran dotykowy"), "GD": ("display with the numbers", "wyświetlacz numerów"), "RG": ("distribution board", "rozdzielnica"),
    "S": ("light scenes, buttons", "przyciski scen świetlnych"), "C": ("presence and light sensor", "czujnik obecności i światła"), "PR": ("call for help, button", "przycisk wezwania pomocy"),
    "LC": ("call for help, cord", "linka wezwania pomocy"), "RS": ("reset of the call", "kasownik wezwania"), "LA": ("light and sound of the call", "sygnał świetlny i dźwiękowy"), "CP": ("central unit of the call system", "centrala przyzywowa"),
    "VD": ("video panel outside", "panel wideo na zewnątrz"), "OD": ("button that opens the door", "przycisk otwierania drzwi"), "EZ": ("drive of the sliding door", "napęd drzwi przesuwnych"), "M": ("monitor of the video panel", "monitor wideodomofonu"),
    "ZS": ("buffered power supply", "zasilacz buforowy"), "LP": ("amplifier of the loop", "wzmacniacz pętli"),
    "L1": ("LED lamp 1.2 m, hall", "oprawa LED 1,2 m, sala"), "L2": ("LED lamp 1.2 m, work", "oprawa LED 1,2 m, praca"), "L3": ("LED lamp 0.6 m, small rooms", "oprawa LED 0,6 m, małe pomieszczenia"),
    "AW": ("emergency lamp, 3 h", "oprawa awaryjna, 3 h"), "EW": ("exit sign with light", "podświetlany znak ewakuacyjny"), "SIGN": ("sign or display", "tablica lub wyświetlacz"),
}


class Sheet:
    def __init__(self, no: int, design: Design, lang: str):
        self.code, self.key, en, pl, self.scale = SHEETS[no]
        self.lang, self.d, self.title = lang, design, en if lang == "en" else pl
        self.s = Svg(W, H)
        s, t = self.s, self.t
        s.rect(8, 8, W - 16, H - 16, sw=0.5)
        s.text(14, 19, self.title, 6, True)
        s.text(W - 14, 19, self.code, 8, True, TEAL, "end")
        s.line([(8, 25), (W - 8, 25)], sw=0.25)
        x, y = 322, 262
        s.rect(x, y, W - 8 - x, 27, sw=0.3)
        rows = [(t("Student service centre", "Centrum Obsługi Studenta"), True), (t("Study design, not built. Not a permit or execution project.", "Projekt studencki, niezbudowany. Nie jest projektem wykonawczym."), False),
                (f"Oleh Kropyva, {t('December 2026', 'grudzień 2026')}", False),
                ("A3, " + (f"{t('scale', 'skala')} {self.scale}" if self.scale else t("without scale", "bez skali")) + f", {t('sheet', 'arkusz')} {no + 1}/{len(SHEETS)}", False)]
        for i, (r, b) in enumerate(rows):
            s.text(x + 3, y + 6 + 5.6 * i, r, 3 if b else 2.6, b)

    def t(self, en: str, pl: str) -> str:
        return en if self.lang == "en" else pl

    def num(self, v, digits=2) -> str:
        f = f"{v:.{digits}f}"
        return f if self.lang == "en" else f.replace(".", ",")

    def plan(self) -> Plan:
        p = Plan(self.s, self.d, 34, 52, 75, self.lang)
        p.floor()
        return p

    def legend(self, rows, x=322, y=36):
        self.s.text(x, y, self.t("Legend", "Legenda"), 3.4, True)
        for i, (code, colour, square, label) in enumerate(rows):
            yy = y + 7 + i * 7
            if code == "-":
                self.s.line([(x, yy), (x + 8, yy)], stroke=colour, sw=0.6, dash="2.2 1.1")
            elif code == "#":
                self.s.rect(x, yy - 2, 8, 4, fill=colour, stroke=None)
            elif square:
                self.s.rect(x + 1.8, yy - 2.1, 4.4, 4.2, fill="#ffffff", stroke=colour, sw=0.35)
            else:
                self.s.circle(x + 4, yy, 2.1, fill="#ffffff", stroke=colour, sw=0.35)
            if code not in "-#":
                self.s.text(x + 4, yy + 0.75, code, 2, True, colour, "middle")
            self.s.text(x + 11, yy + 0.9, label, 2.7)
        return y + 7 + len(rows) * 7

    def codes(self, *types):
        square = ("RG", "CP", "ZS", "GF", "GK", "GD", "VD", "EZ", "M", "LP", "BT")
        from .plan import COLOUR
        return [(c, COLOUR[c], c in square, NAMES[c][self.lang == "pl"]) for c in types]

    def notes(self, rows, x=322, y=150, width=48):
        self.s.text(x, y, self.t("Notes", "Uwagi"), 3.4, True)
        yy = y + 6
        for r in rows:
            for i, line in enumerate(wrap(r, width)):
                if i == 0:
                    self.s.rect(x, yy - 1.6, 1.1, 1.1, fill=TEAL, stroke=None)
                self.s.text(x + 3, yy, line, 2.7)
                yy += 4.1
            yy += 1.4

    def table(self, x, y, widths, rows, size=2.5, step=4.6, head=True):
        for i, r in enumerate(rows):
            yy = y + i * step
            if head and i == 0:
                self.s.rect(x, yy - step + 1.3, sum(widths), step, fill="#e7efef", stroke=None)
            xx = x
            for w, c in zip(widths, r, strict=True):
                self.s.text(xx + 1, yy, c, size, head and i == 0)
                xx += w
            self.s.line([(x, yy + 1.3), (x + sum(widths), yy + 1.3)], stroke="#c9cdd2", sw=0.12)


def wrap(text: str, width: int) -> list[str]:
    out, line = [], ""
    for w in text.split():
        if len(line) + len(w) + 1 > width and line:
            out.append(line)
            line = w
        else:
            line = f"{line} {w}".strip()
    return [*out, line]


def base(d, lang):
    q = Sheet(0, d, lang)
    p = q.plan()
    p.tactile()
    p.routes()
    p.walls()
    p.furniture(people=True)
    p.circles()
    p.signs()
    p.rooms()
    p.dimensions()
    q.legend([("-", TEAL, 0, q.t("way without a step, at least 0.90 m wide", "droga bez progu, szerokość min. 0,90 m")), ("#", "#e8cf73", 0, q.t("tactile line and warning field", "ścieżka dotykowa i pole uwagi")),
              ("#", "#f3dfbf", 0, q.t("accessible desk, top at 0.76 m", "stanowisko dostępne, blat 0,76 m")), ("#", "#00205b", 0, q.t("sign or display", "tablica lub wyświetlacz")), ("#", BLUE, 0, q.t("side of the ticket machine with the screen", "strona biletomatu z ekranem"))])
    r = checks.run(d)
    q.notes([q.t("All dimensions in metres. The three small rooms are where they were in June.", "Wymiary w metrach. Trzy małe pomieszczenia są tam, gdzie w czerwcu."),
             q.t("21 chairs and 3 places for wheelchairs of 0.90 x 1.40 m, each with a socket for charging.", "21 krzeseł i 3 miejsca na wózki 0,90 x 1,40 m, każde z gniazdem do ładowania."),
             q.t("Desk 3 has a top at 1.05 m for people who prefer to stand.", "Stanowisko 3 ma blat na 1,05 m dla osób, które wolą stać.")], y=86)
    rows = [[q.t("Checked by the program", "Sprawdzone programem"), q.t("Limit", "Granica"), q.t("Value", "Wartość"), ""]]
    for c in checks.CHECKS[:11]:
        rows.append([c.en if lang == "en" else c.pl, c.limit if lang == "en" else c.limit.replace(".", ","), checks.shown(r[c.id]["value"], c.unit, lang), q.t("ok", "ok") if r[c.id]["ok"] else q.t("open", "otwarte")])
    q.table(34, 238, [118, 20, 22, 14], rows, 2.4, 4.2)
    return q


def sockets(d, lang):
    q = Sheet(1, d, lang)
    p = q.plan()
    p.walls()
    p.furniture("#9aa0a7")
    p.rooms()
    p.devices("G", "GW", "GF", "IP", "GK", "GD", "RG")
    q.legend(q.codes("G", "GW", "GF", "IP", "GK", "GD", "RG"))
    q.notes([q.t("The number beside a symbol is the height above the floor in metres.", "Liczba przy symbolu to wysokość nad podłogą w metrach."),
             q.t("Every wall socket hangs on a wall. In June one stood in the middle of the hall, 3 m from the nearest wall.", "Każde gniazdo ścienne jest na ścianie. W czerwcu jedno stało na środku sali, 3 m od najbliższej ściany."),
             q.t("Loads are assumed. Short circuit, loop impedance and selectivity are not calculated.", "Moce są założone. Zwarcia, impedancja pętli zwarcia i selektywność nie są policzone.")], y=100)
    rows = [["", q.t("Circuit", "Obwód"), "RCBO 30 mA", "mm²", q.t("Points", "Punkty"), "V", "W", "A", q.t("Length m", "Długość m"), q.t("Drop %", "Spadek %")]]
    rows += [[r["id"], r["name"][lang == "pl"], r["breaker"], q.num(r["mm2"], 1), str(r["points"]), str(r["volt"]), f"{r['power_w']:g}", q.num(r["current_a"], 1), q.num(r["length_m"], 1), q.num(r["drop_percent"])] for r in electric.circuit_table(d)]
    q.table(34, 238, [10, 88, 24, 14, 16, 12, 16, 14, 22, 20], rows, 2.5, 4.6)
    return q


LUX_COLOURS = [(0, "#39406b"), (100, "#6a5a8e"), (200, "#c9826b"), (300, "#eeb45f"), (400, "#f8d37c"), (500, "#fdeab0"), (600, "#fffbe6")]


def lux_colour(v: float) -> str:
    return [c for lim, c in LUX_COLOURS if v >= lim][-1]


def light_layer(p: Plan, d: Design, step: float = 0.2):
    x, y, e = light.map_of(d, 0.0, step)
    p.s.raw('<g shape-rendering="crispEdges">')
    for i, yy in enumerate(y):
        j = 0
        while j < len(x):
            c, k = lux_colour(e[i, j]), j
            while k < len(x) and lux_colour(e[i, k]) == c:
                k += 1
            p.s.rect(p.x(x[j] - step / 2), p.y(yy + step / 2), (k - j) * step * p.k + 0.05, step * p.k + 0.05, fill=c, stroke=None)
            j = k
    p.s.raw("</g>")


def ceiling(d, lang):
    q = Sheet(2, d, lang)
    p = q.plan()
    light_layer(p, d, 0.05)
    p.walls()
    p.furniture("#8a8f96")
    p.lamps("L1", "L2", "L3")
    p.devices("S", "C", heights=False)
    q.legend([("L1", AMBER, 1, NAMES["L1"][lang == "pl"]), ("L2", AMBER, 1, NAMES["L2"][lang == "pl"]), ("L3", AMBER, 1, NAMES["L3"][lang == "pl"]), *q.codes("S", "C")])
    q.s.text(322, 84, q.t("Light on the floor, lx", "Światło na podłodze, lx"), 3, True)
    for i, (v, c) in enumerate(LUX_COLOURS):
        q.s.rect(322 + i * 11, 88, 11, 5, fill=c, stroke=None)
        q.s.text(322 + i * 11, 97, str(v), 2.4)
    data = d.raw["luminaire_data"]
    q.notes([q.t("Scenes over DALI: desks, waiting area, entrance and small rooms are separate groups.", "Sceny przez DALI: stanowiska, poczekalnia, wejście i małe pomieszczenia to osobne grupy."),
             q.t("Every lamp is calculated as a flat surface with the cosine law, maintenance factor 0.8, reflection 0.7, 0.5, 0.2.", "Każda oprawa jest liczona jako płaska powierzchnia z prawem cosinusa, współczynnik utrzymania 0,8, odbicia 0,7, 0,5, 0,2."),
             q.t("Glare (UGR) is not calculated, it needs the data of a real lamp.", "Olśnienie (UGR) nie jest policzone, potrzebne są dane prawdziwej oprawy."),
             q.t(f"Assumed flux: L1 {data['L1']['flux']} lm, L2 and L3 {data['L2']['flux']} lm.", f"Założony strumień: L1 {data['L1']['flux']} lm, L2 i L3 {data['L2']['flux']} lm.")], y=108)
    r = checks.run(d)
    rows = [[q.t("Average light", "Średnie natężenie"), q.t("Limit", "Granica"), q.t("Value", "Wartość"), ""]]
    for c in checks.CHECKS:
        if c.group == "light":
            rows.append([c.en if lang == "en" else c.pl, c.limit if lang == "en" else c.limit.replace(".", ","), checks.shown(r[c.id]["value"], c.unit, lang), "ok" if r[c.id]["ok"] else q.t("open", "otwarte")])
    q.table(34, 238, [100, 22, 24, 16], rows)
    return q


def escape(d, lang):
    q = Sheet(3, d, lang)
    p = q.plan()
    p.escape()
    p.walls()
    p.furniture("#b2b7bd")
    p.lamps("AW")
    p.exit_signs()
    p.rooms()
    q.legend([("AW", GREEN, 0, NAMES["AW"][lang == "pl"]), ("#", "#0b8a43", 0, q.t("exit sign, the arrow shows where to walk", "znak, strzałka pokazuje, dokąd iść")), ("-", GREEN, 0, q.t("way out", "droga wyjścia"))])
    q.notes([q.t("The data say for each sign which way it faces. A test stands in front of each sign, follows its arrow and has to come nearer to the door.", "Przy każdym znaku jest zapisane, w którą stronę jest zwrócony. Test staje przed każdym znakiem, idzie za strzałką i musi zbliżyć się do drzwi."),
             q.t("The sliding door opens by itself and stays open when the power fails. To be checked with the fire officer.", "Drzwi przesuwne otwierają się same i zostają otwarte przy braku zasilania. Do uzgodnienia z rzeczoznawcą ppoż."),
             q.t("Signs with light: a sign of 0.20 m can be read from 40 m (factor 200 of EN 1838).", "Znaki podświetlane: znak 0,20 m czytelny z 40 m (współczynnik 200 z EN 1838).")], y=66)
    r = checks.run(d)
    rows = [[q.t("Emergency light", "Światło awaryjne"), q.t("Limit", "Granica"), q.t("Value", "Wartość"), ""]]
    for c in checks.CHECKS:
        if c.group == "escape":
            rows.append([c.en if lang == "en" else c.pl, c.limit if lang == "en" else c.limit.replace("all", "wszystkie").replace(".", ","), checks.shown(r[c.id]["value"], c.unit, lang), "ok" if r[c.id]["ok"] else q.t("open", "otwarte")])
    q.table(34, 238, [100, 22, 24, 16], rows)
    return q


def help_sheet(d, lang):
    q = Sheet(4, d, lang)
    p = q.plan()
    p.tactile()
    p.loop()
    p.walls()
    p.furniture("#9aa0a7")
    p.signs()
    p.rooms()
    p.devices("PR", "LC", "RS", "LA", "CP", "VD", "OD", "EZ", "M", "ZS", "LP", "BT")
    end = q.legend([*q.codes("PR", "LC", "RS", "LA", "CP", "VD", "OD", "EZ", "M", "ZS", "LP", "BT"), ("-", TEAL, 0, q.t("wire of the loop, in the floor", "przewód pętli, w podłodze"))])
    v = checks.loop_levels(d)
    q.notes([q.t("The cord in the toilet ends 0.10 m above the floor: a person who has fallen reaches it.", "Linka w WC kończy się 0,10 m nad podłogą: sięgnie do niej osoba, która upadła."),
             q.t("The call is shown above the door of the toilet and on the wall beside the desks, with light and sound.", "Wezwanie widać nad drzwiami WC i na ścianie obok stanowisk, światło i dźwięk."),
             q.t(f"Loop: 2 turns, {v['current']:.1f} A give 0.4 A/m at a head 1.20 m above the floor.", f"Pętla: 2 zwoje, {v['current']:.1f} A daje 0,4 A/m przy głowie 1,20 m nad podłogą.".replace("1.5 A", "1,5 A")),
             q.t("The call system runs on the buffered 24 V supply ZS, the drive of the door has its own battery.", "System przyzywowy ma zasilacz buforowy ZS 24 V, napęd drzwi ma własny akumulator."),
             q.t("The screen of the ticket machine faces the way, a circle of 1.50 m is free in front of it.", "Ekran biletomatu jest zwrócony w stronę drogi, przed nim jest wolne pole 1,50 m.")], y=end + 8)
    rows = [[q.t("Sign", "Tablica"), q.t("Letter mm", "Litera mm"), q.t("Read from m", "Odległość m"), q.t("Eyesight needed", "Potrzebna ostrość"), q.t("Contrast", "Kontrast")]]
    from . import signs
    for z in d.raw["signs"]:
        label = {"display": ("display with the numbers", "wyświetlacz numerów"), "desk A": ("number of desk 1", "numer stanowiska 1"), "desk B": ("number of desk 2", "numer stanowiska 2"), "desk C": ("number of desk 3", "numer stanowiska 3"),
                 "toilet": ("toilet, raised letters", "WC, litery wypukłe"), "consultation": ("consultation, raised letters", "konsultacje, litery wypukłe"), "tactile plan": ("tactile plan of the room", "dotykowy plan sali")}[z["id"]][lang == "pl"]
        rows.append([label, str(z["letter_mm"]), q.num(z["read_from"], 1), q.num(signs.acuity_needed(z["letter_mm"], z["read_from"])), q.num(signs.contrast(z["fg"], z["bg"]), 1) + " : 1"])
    q.table(34, 238, [70, 24, 28, 38, 26], rows)
    return q


def walls(d, lang):
    q = Sheet(5, d, lang)
    s, t = q.s, q.t
    Wall(s, d, 18, 36, "h", 3.0, 0.0, 7.0, "down", lang).draw(t("A. From the waiting area: toilet and technical room", "A. Z poczekalni: WC i pomieszczenie techniczne"), (("standing", 4.35), ("seated", 1.0)))
    Wall(s, d, 172, 36, "h", 0.0, 7.0, 13.0, "down", lang).draw(t("B. Entrance from inside", "B. Wejście od środka"), (("seated", 11.3), ("standing", 12.2)))
    Wall(s, d, 306, 36, "h", 0.0, 0.0, 4.0, "down", lang).draw(t("C. Toilet, wall with the bowl", "C. WC, ściana z miską"), (("seated", 2.4),))
    w = Wall(s, d, 18, 118, "h", 6.8, 10.8, 17.8, "up", lang)
    w.draw(t("D. Service desks from the front", "D. Stanowiska od przodu"))
    for desk in d.desks:
        w.desk(desk)
    w.seated(12.1)
    w.standing(16.65)
    for z in d.raw["signs"]:
        if z["id"].startswith("desk"):
            w.box(z["x"] - z["w"] / 2, z["x"] + z["w"] / 2, z["h"] - z["d"] / 2, z["h"] + z["d"] / 2, fill=z["bg"], stroke=None)
            s.text(w.u(z["x"]), w.z(z["h"]) + 2, z["text"][0], 5.6, True, z["fg"], "middle")
            s.line([(w.u(z["x"]), w.z(z["h"] + z["d"] / 2)), (w.u(z["x"]), w.z(3.0))], stroke=GREY, sw=0.2)
    Wall(s, d, 172, 118, "v", 13.0, 0.0, 4.0, "right", lang).draw(t("E. Consultation room from the entrance", "E. Pokój konsultacji od wejścia"), (("standing", 3.65),))
    Wall(s, d, 266, 118, "h", 3.0, 0.0, 4.0, "up", lang).draw(t("F. Toilet, door from inside", "F. WC, drzwi od środka"), (("seated", 1.3),))
    s.rect(18, 192, 10, 4.5, fill="#cfeceb", stroke=None)
    s.text(31, 195.6, t("band from 0.80 to 1.10 m: everything that is pressed lies in it", "pas od 0,80 do 1,10 m: leży w nim wszystko, co się naciska"), 2.8)
    s.line([(18, 201), (28, 201)], stroke=TEAL, sw=0.3, dash="1 0.7")
    s.text(31, 202, t("upper reach of a person in a wheelchair, drawn from the shoulder with an arm of 0.55 to 0.75 m, sketch", "górny zasięg osoby na wózku, narysowany od ramienia, ręka 0,55 do 0,75 m, szkic"), 2.8)
    q.table(18, 214, [18, 78, 30, 36], [[t("Code", "Kod"), t("Device", "Urządzenie"), t("Height m", "Wysokość m"), t("Pressed by hand", "Naciskane")]]
            + [[c, NAMES[c][lang == "pl"], hs, t("yes", "tak") if ctl else t("no", "nie")] for c, hs, ctl in heights(d, lang)[:15]], 2.5, 4.6)
    q.table(184, 214, [18, 78, 30, 0.1], [[t("Code", "Kod"), t("Device", "Urządzenie"), t("Height m", "Wysokość m"), ""]] + [[c, NAMES[c][lang == "pl"], hs, ""] for c, hs, ctl in heights(d, lang)[15:]], 2.5, 4.6)
    return q


def heights(d: Design, lang: str) -> list[tuple[str, str, bool]]:
    got: dict[str, list] = {}
    for v in d.devices:
        got.setdefault(v.type, []).append(v)
    out = []
    for c, vs in got.items():
        hs = sorted({h for v in vs for h in (v.h if isinstance(v.h, tuple) else (v.h,))})
        s = f"{hs[0]:.2f}" if len(hs) == 1 else f"{hs[0]:.2f} - {hs[-1]:.2f}"
        out.append((c, s if lang == "en" else s.replace(".", ","), any(v.control for v in vs)))
    return sorted(out, key=lambda r: (not r[2], r[0]))


def board(d, lang):
    q = Sheet(6, d, lang)
    s, t = q.s, q.t
    rows = electric.circuit_table(d)
    y0, x0, step = 70, 40, 34
    s.text(x0 - 20, y0 - 30, t("supply 3 x 400 / 230 V, TN-S, from the building", "zasilanie 3 x 400 / 230 V, TN-S, z budynku"), 3, True)
    s.line([(x0 - 12, y0 - 26), (x0 - 12, y0)], sw=0.6)
    s.rect(x0 - 19, y0 - 20, 14, 12, fill="#ffffff", sw=0.45)
    s.text(x0 - 12, y0 - 14.6, "Q0", 3, True, anchor="middle")
    s.text(x0 - 12, y0 - 10.4, "63 A", 2.6, anchor="middle")
    s.line([(x0 - 20, y0), (x0 + step * (len(rows) + 0.2), y0)], sw=1.1)
    s.text(x0 + step * (len(rows) + 0.2), y0 - 2, "L1 L2 L3 N PE", 2.8, True, anchor="end")
    s.line([(x0 + 6, y0), (x0 + 6, y0 - 10)], sw=0.4)
    s.rect(x0 - 1, y0 - 22, 14, 12, fill="#ffffff", sw=0.45)
    s.text(x0 + 6, y0 - 16.6, "SPD", 3, True, anchor="middle")
    s.text(x0 + 6, y0 - 12.4, "T2", 2.6, anchor="middle")
    for i, r in enumerate(rows):
        x = x0 + step * i
        c = {"F1": AMBER, "F2": AMBER, "F3": GREEN, "F7": RED, "F9": PURPLE}.get(r["id"], BLUE)
        s.line([(x, y0), (x, y0 + 14)], sw=0.45)
        s.circle(x, y0, 0.9, fill=INK, stroke=None)
        s.rect(x - 12, y0 + 14, 24, 20, fill="#ffffff", stroke=c, sw=0.6)
        s.text(x, y0 + 21, r["id"], 4, True, c, "middle")
        s.text(x, y0 + 26, f"RCBO {r['breaker']}", 2.7, anchor="middle")
        s.text(x, y0 + 30.4, "30 mA, L" + str(i % 3 + 1), 2.7, anchor="middle")
        s.line([(x, y0 + 34), (x, y0 + 78)], sw=0.45)
        s.text(x + 2, y0 + 44, f"3 x {q.num(r['mm2'], 1)} mm²", 2.6)
        s.text(x + 2, y0 + 49, f"{q.num(r['length_m'], 1)} m", 2.6)
        s.text(x + 2, y0 + 54, f"{r['power_w']:g} W, {r['volt']} V", 2.6)
        s.text(x + 2, y0 + 59, f"{q.num(r['current_a'], 1)} A", 2.6)
        s.text(x + 2, y0 + 64, f"{q.num(r['drop_percent'])} %", 2.6, True, c)
        s.line([(x - 2, y0 + 75), (x, y0 + 78), (x + 2, y0 + 75)], sw=0.45)
        for j, line in enumerate(wrap(r["name"][lang == "pl"], 19)):
            s.text(x, y0 + 84 + 4 * j, line, 2.7, anchor="middle")
    q.notes([t("Same board as in June, with two circuits more: the ticket machine with the display, and the door with the video panel.", "Ta sama rozdzielnica co w czerwcu, dwa obwody więcej: biletomat z wyświetlaczem oraz drzwi z panelem wideo."),
             t("The phases are only distributed in turn. A power balance with real devices has to follow.", "Fazy są tylko rozdzielone po kolei. Potrzebny jest bilans mocy z prawdziwymi urządzeniami."),
             t("Voltage drop with the whole load at the far end of the longest cable, copper 56 m/(ohm mm²).", "Spadek napięcia z całym obciążeniem na końcu najdłuższego przewodu, miedź 56 m/(om mm²)."),
             t("F7: RCBO B10 on the 230 V side of the supply ZS, length, current and drop on the 24 V side.", "F7: RCBO B10 po stronie 230 V zasilacza ZS, długość, prąd i spadek po stronie 24 V."),
             t("Not calculated: short circuit, impedance of the fault loop, selectivity, grouping of cables.", "Nie policzone: zwarcia, impedancja pętli zwarcia, selektywność, układanie przewodów w wiązkach.")], x=24, y=190, width=95)
    total = sum(r["power_w"] for r in rows)
    s.text(24, 245, t(f"Sum of the assumed loads: {total:g} W", f"Suma założonych mocy: {total:g} W"), 3, True)
    return q


MAKERS = [base, sockets, ceiling, escape, help_sheet, walls, board]


def write_all(design: Design, out: Path, lang: str) -> list[Path]:
    paths = []
    for (code, key, *_), make in zip(SHEETS, MAKERS, strict=True):
        paths.append(make(design, lang).s.save(out / f"{code}-{key}.{lang}.svg"))
    return paths
