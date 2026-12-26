[English](README.md) | Polski

# accessible-service-centre

![Najpierw rzut z czerwca 2026, trzy pomieszczenia mają napis "no door", czyli brak drzwi. Potem rysuje się poprawiony rzut, wózek jedzie od wejścia do stanowiska, zapala się pole pętli indukcyjnej, a rzut zmienia się w widok 3D](docs/assets/banner.webp)

![Osoba na wózku wjeżdża przez drzwi przesuwne, jedzie do stanowiska 1 i tam się zatrzymuje, w podłodze zapala się pętla indukcyjna](docs/assets/room.webp)

[![CI](https://github.com/hapole0n/accessible-service-centre/actions/workflows/ci.yml/badge.svg)](https://github.com/hapole0n/accessible-service-centre/actions/workflows/ci.yml)
[![Licencja: MIT](https://img.shields.io/badge/licencja-MIT-000080)](LICENSE)
![Python](https://img.shields.io/badge/Python-3.11%2B-008080)

**To jest projekt studencki. Nie został zbudowany i nie jest projektem budowlanym.**

W czerwcu 2026 zaprojektowałem instalacje elektryczne centrum obsługi studenta, z którego może korzystać każdy: osoba na wózku, niewidoma, słabosłysząca, niska albo po prostu zmęczona. W grudniu ta sama sala została zapisana jako dane i sprawdzona programem. Projekt z czerwca spełnia 6 z 35 wymagań. WC dostępne nie ma drzwi na żadnym z moich ośmiu arkuszy. Poprawiony projekt spełnia 34, a to jedno, którego nie spełnia, opisuję niżej.

Film 3D jest policzony z tego samego pliku co rysunki, ze światłem opraw z projektu. W pokoju konsultacji siedzi kapibara. Ma umówioną wizytę.

## Czerwiec i grudzień

![Oba rzuty obok siebie, osiem błędów z czerwca ma numery](docs/assets/compare.png)

| | Projekt z czerwca 2026 | Grudzień 2026 |
|---|---|---|
| 1 | WC, pomieszczenie techniczne i pokój konsultacji nie mają drzwi | Drzwi 0,95, 0,90 i 0,95 m, droga do środka jest dość szeroka |
| 2 | 0,72 m między rzędami siedzeń | 1,15 m, a krzeseł jest 21 zamiast 20 |
| 3 | 0,20 m między dwoma rzędami biurek, nikt tam nie usiądzie | 3,80 m za stanowiskiem |
| 4 | Narysowana trasa kończy się przy stanowisku 1, a dostępne jest stanowisko 2 | Stanowisko dostępne jest najbliższe i tam kończy się trasa |
| 5 | Pętla obejmuje też miejsce następnej osoby, sygnał jest tam słabszy tylko o 4 dB | Przy sąsiednim stanowisku sygnał jest słabszy o 31 dB |
| 6 | Strzałki czytane jak znaki na ścianie: 4 z 6 prowadzą do drzwi, czytane jak kierunki na rzucie: 2 z 6 | 7 z 7, przy każdym znaku jest zapisane, w którą stronę jest zwrócony |
| 7 | Gniazdo ścienne na środku sali, 3 m od najbliższej ściany | Każde gniazdo ścienne jest na ścianie |
| 8 | Dwa miejsca dla wózków zachodzą na siebie i na pole manewrowe | Trzy miejsca 0,90 x 1,40 m z gniazdem do ładowania |

Wszystkie 35 sprawdzeń z granicami i źródłami jest w [docs/checks.pl.md](docs/checks.pl.md). W czerwcu 11 wartości w ogóle nie było w projekcie, na przykład wysokości blatu stanowiska dostępnego.

## Rysunki

[![Rzut sali z wymiarami, ścieżkami dotykowymi i miejscami dla wózków](docs/assets/plan.png)](docs/sheets/P-00-base.pl.svg)

[![Sześć widoków ścian z wysokościami przycisków, gniazd, znaków i stanowisk](docs/assets/walls.png)](docs/sheets/P-05-walls.pl.svg)

Wszystko, co się naciska, leży między 0,80 a 1,10 m. Linka w WC kończy się 0,10 m nad podłogą, żeby sięgnęła do niej osoba, która upadła.

| Arkusz, A3 | SVG | | Arkusz, A3 | SVG |
|---|---|---|---|---|
| Rzut, drogi, wymiary, 1:75 | [P-00](docs/sheets/P-00-base.pl.svg) | | System przyzywowy, pętla, drzwi, oznaczenia, 1:75 | [P-04](docs/sheets/P-04-help.pl.svg) |
| Gniazda i obwody, 1:75 | [P-01](docs/sheets/P-01-sockets.pl.svg) | | Widoki ścian, 1:50 | [P-05](docs/sheets/P-05-walls.pl.svg) |
| Sufit i światło, 1:75 | [P-02](docs/sheets/P-02-ceiling.pl.svg) | | Rozdzielnica | [P-06](docs/sheets/P-06-board.pl.svg) |
| Oświetlenie awaryjne i znaki, 1:75 | [P-03](docs/sheets/P-03-escape.pl.svg) | | | |

W [wydaniu](https://github.com/hapole0n/accessible-service-centre/releases/latest) jest raport w PDF po polsku i angielsku, rzut w DXF do programów CAD i filmy w pełnym rozmiarze.

## Światło

![Oprawy obu projektów zapalają się po kolei, liczby w luksach przy stanowiskach, wejściu i w WC](docs/assets/light.webp)

W czerwcu podałem położenie opraw, ale nie ich strumień świetlny. Dlatego oba projekty są policzone z tymi samymi oprawami i różnią się tylko ich położeniem. W czerwcu między wejściem a salą nie było żadnej oprawy: wychodzi 97 lx, a moja własna tabela obiecywała 200. Teraz jest tam 277 lx, a najciemniejsze stanowisko ma 542 lx zamiast 410.

Ceną jest większa moc. Oprawy z grudnia biorą razem 738 W, te z czerwca brałyby 498 W.

## Pętla indukcyjna

![Pole pętli na płaszczyźnie, która przesuwa się od 1,0 do 1,7 m: w czerwcu obejmuje dwa stanowiska, w grudniu jedną osobę](docs/assets/loop.webp)

Aparat słuchowy z cewką (pozycja T) odbiera pionową część pola magnetycznego. Pole wytwarza przewód w podłodze, a wzmacniacz przy stanowisku zasila ten przewód głosem pracownika.

W czerwcu narysowałem pętlę jako ramkę wokół dwóch stanowisk. Jej krawędź przechodzi 5 cm od osoby, która rozmawia. Blisko przewodu pole zmienia się szybko: wystarczy przesunąć głowę o 0,3 m, żeby poziom zmienił się nawet o 6,5 dB. Osoba przy następnym stanowisku siedzi w tej samej pętli i może słuchać cudzej rozmowy.

Teraz przewód leży wokół miejsca tej osoby, ma 1,80 x 1,90 m i dwa zwoje. Program sumuje pole czterech boków z prawa Biota i Savarta. Prąd 1,5 A daje 0,4 A/m przy głowie osoby siedzącej. W promieniu 0,3 m wokół głowy poziom zmienia się najwyżej o 1,1 dB, a przy sąsiednim stanowisku jest niższy o 31 dB. Testy porównują wzór z gotowym rozwiązaniem dla osi prostokąta, z sumą 4000 krótkich odcinków przewodu na każdy bok i z polem dipola w dużej odległości.

**Nierozwiązane:** osoba stojąca słyszy pętlę o 5,9 dB słabiej, a EN 60118-4 dopuszcza 3 dB. Większa pętla byłaby równiejsza, ale sąsiad słyszałby więcej. To stanowisko jest do siedzenia, więc pętla zostaje bez zmian, a wynik w tabeli jest czerwony.

## Jak to działa

```mermaid
flowchart LR
    A[design/june.yaml] --> C[35 sprawdzeń]
    B[design/room.yaml] --> C
    C --> R[results.json, tabele]
    B --> S[7 arkuszy SVG]
    B --> D[DXF]
    B --> V[obraz 3D]
    S --> P[raport PDF]
    C --> P
```

Sala jest plikiem tekstowym: ściany, drzwi, stanowiska oraz każde gniazdo, oprawa, przycisk i znak z położeniem i wysokością. Po przesunięciu krzesła w pliku zmieniają się rysunki, zestawienie materiałów i wyniki sprawdzeń.

- **Drogi:** podłoga to siatka co 2 cm. Program szuka największego koła, które przejedzie od wejścia do danego miejsca i niczego nie dotknie.
- **Znaki ewakuacyjne:** test staje przed każdym znakiem, idzie za strzałką i musi zbliżyć się do drzwi.
- **Oznaczenia:** litera jest dość duża, jeśli z jej odległości przeczyta ją osoba o ostrości wzroku 0,1.
- **Obwody:** długość, prąd i spadek napięcia dziewięciu obwodów, najwyżej 3,1 %, w obwodzie 24 V systemu przyzywowego.

## Co poszło nie tak i co zmieniłem

| Co | Jak wyszło na jaw | Teraz |
|---|---|---|
| Osiem arkuszy i nikt nie zauważył, że trzy pomieszczenia są zamknięte | Szukanie drogi zwróciło 0 m | Sprawdzenie dla każdego pomieszczenia |
| Napis "1:75" na arkuszach z czerwca | 18 m ma na papierze 304 mm, czyli skala to 1:59 | Test mierzy arkusz |
| Dwa zwykłe gniazda w WC, choć mój własny tekst wymaga IP44 | Sprawdzenie porównuje rysunek z tekstem | Jedno gniazdo IP44 |
| W tekście jest przycisk wezwania przy misce, na rysunku go nie ma | To samo sprawdzenie | Przycisk, linka i kasownik są w pliku |
| Pierwsza droga do pokoju konsultacji w grudniu prowadziła przez przejście 0,70 m między biletomatem a planem dotykowym | Sprawdzenie szerokości przeszło, bo istniała inna droga. Było to widać na arkuszu | Test przechodzi po każdej narysowanej linii |
| Pierwszy zestaw opraw w grudniu dał 826 lx na najciemniejszym stanowisku | Tabela światła | Słabsze oprawy, 542 lx |

## Uruchomienie

```bash
git clone https://github.com/hapole0n/accessible-service-centre
cd accessible-service-centre
python -m venv .venv && source .venv/bin/activate
pip install -e ".[pictures,dev]"
centre check --lang pl   # tabela, czerwiec i grudzień
centre sheets            # siedem arkuszy w dwóch językach
centre dxf               # build/service-centre.pl.dxf
centre report            # PDF, potrzebny rsvg-convert (apt install librsvg2-bin)
pytest
```

Obraz 3D: `python tools/render.py still room.png 1280`, minuta albo dwie na dwóch rdzeniach. W Windows środowisko włącza `.venv\Scripts\activate`.

| Folder | Co |
|---|---|
| `design/` | oba projekty jako dane |
| `src/centre/` | sprawdzenia, rysunki, DXF, raport |
| `tools/` | śledzenie promieni do obrazu 3D, filmy |
| `docs/sheets/` | arkusze po polsku i angielsku |
| `coursework/` | tekst i arkusze z czerwca |

## Ograniczenia

- Liczby z przepisów i norm podaję z tekstu, który znam. Część to zwyczajowe wartości z poradników. Tabela mówi, które są które, a przed użyciem wszystkie trzeba porównać z obowiązującymi dokumentami.
- Światło jest policzone prosto: prawo cosinusa, jedna średnia wartość dla odbić, bez olśnienia. Meble nie rzucają cienia w tych liczbach. Prawdziwy projekt potrzebuje plików konkretnych opraw.
- Ścieżka dotykowa nie prowadzi do biletomatu ani do pokoju konsultacji: osoba niewidoma dostaje numer od pracownika albo potrzebuje biletomatu z głosem.
- Drzwi przesuwne to jedyne wyjście. Muszą zostać otwarte przy braku zasilania i otworzyć się także na sygnał pożaru, do uzgodnienia z rzeczoznawcą ppoż.
- Moce są założone. Zwarcia, impedancja pętli zwarcia i selektywność nie są policzone.
- Stal w podłodze zmienia pole pętli. Nie ma jej w obliczeniach, pokazałby ją dopiero pomiar.
- Nikt, kto używa wózka, białej laski albo aparatu słuchowego, nie wypróbował tego projektu. To musi się stać przed każdym prawdziwym projektem.

## O projekcie

Praca na przedmiot Projektowanie uniwersalne, studia magisterskie na Politechnice Lubelskiej, czerwiec 2026, poprawiona i zbudowana od nowa w grudniu 2026. Biletomat, wyświetlacz i plan dotykowy są nowe, nie było ich w raporcie z czerwca.

Tekst i arkusze w `coursework/` to kopia mojego raportu bez okładki, numeru albumu i nazwiska prowadzącego. Trafiły do gita w grudniu 2026, a ich commity mają datę raportu jako datę autora. Cała reszta ma datę dnia, w którym powstała.

Kod i rysunki: [MIT](LICENSE). Fonty w `tools/style/fonts`: SIL Open Font License. Kontakt: mail@kropyva.com
