English | [Polski](README.pl.md)

# accessible-service-centre

![First the plan of June 2026, three rooms are marked "no door", 6 of 35 checks passed. Then the corrected plan is drawn, a wheelchair goes from the entrance to the desk, the field of the induction loop lights up and the plan turns into a 3D view](docs/assets/banner.webp)

![A wheelchair comes in through the sliding door, follows the way to desk 1 and stops there, the induction loop in the floor lights up](docs/assets/room.webp)

[![CI](https://github.com/hapole0n/accessible-service-centre/actions/workflows/ci.yml/badge.svg)](https://github.com/hapole0n/accessible-service-centre/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-000080)](LICENSE)
![Python](https://img.shields.io/badge/Python-3.11%2B-008080)

**This is a study design. It was not built, and it is not a project for a building permit.**

In June 2026 I designed the electrical installations of a student service centre that everybody can use: in a wheelchair, blind, hard of hearing, short or simply tired. In December the same room was written down as data and checked by a program. The design of June passes 6 of 35 checks. The toilet for everybody has no door on any of my eight sheets. The corrected design passes 34, and the one that is left is described below.

The 3D film is calculated from the same file as the drawings, with the light of the lamps in the design. There is a capybara in the consultation room. It has an appointment.

## June and December

![Both plans side by side, eight mistakes of June have numbers](docs/assets/compare.png)

| | Design of June 2026 | December 2026 |
|---|---|---|
| 1 | The toilet, the technical room and the consultation room have no doors | Doors of 0.95, 0.90 and 0.95 m, the way inside is wide enough |
| 2 | 0.72 m between the rows of seats | 1.15 m, and 21 chairs instead of 20 |
| 3 | 0.20 m between the two rows of desks, nobody can sit there | 3.80 m behind the desk |
| 4 | The drawn way ends at desk 1, the accessible desk is number 2 | The accessible desk is the nearest one, the way ends there |
| 5 | The loop also covers the place of the next visitor, only 4 dB weaker | 31 dB weaker at the next desk |
| 6 | Read as signs on a wall, 4 of 6 exit arrows lead to the door, read as directions on the plan, 2 of 6 | 7 of 7, the data say for each sign which way it faces |
| 7 | A wall socket in the middle of the hall, 3 m from the nearest wall | Every wall socket is on a wall |
| 8 | The two places for wheelchairs overlap each other and the turning circle | Three places of 0.90 x 1.40 m with a socket for charging |

All 35 checks with their limits and sources are in [docs/checks.md](docs/checks.md). In June 11 of the values were not in the design at all, for example the height of the accessible desk.

## The drawings

[![Plan of the room with dimensions, tactile lines and places for wheelchairs](docs/assets/plan.png)](docs/sheets/P-00-base.en.svg)

[![Six views of walls with the heights of buttons, sockets, signs and desks](docs/assets/walls.png)](docs/sheets/P-05-walls.en.svg)

Everything that a person presses lies between 0.80 and 1.10 m. The cord in the toilet ends 0.10 m above the floor, so a person who has fallen reaches it.

| Sheet, A3 | SVG | | Sheet, A3 | SVG |
|---|---|---|---|---|
| Plan, ways, dimensions, 1:75 | [P-00](docs/sheets/P-00-base.en.svg) | | Call system, loop, door, signs, 1:75 | [P-04](docs/sheets/P-04-help.en.svg) |
| Sockets and circuits, 1:75 | [P-01](docs/sheets/P-01-sockets.en.svg) | | Views of the walls, 1:50 | [P-05](docs/sheets/P-05-walls.en.svg) |
| Ceiling and light, 1:75 | [P-02](docs/sheets/P-02-ceiling.en.svg) | | Distribution board | [P-06](docs/sheets/P-06-board.en.svg) |
| Emergency light and exit signs, 1:75 | [P-03](docs/sheets/P-03-escape.en.svg) | | | |

The [release](https://github.com/hapole0n/accessible-service-centre/releases/latest) has the report as PDF in English and Polish, the plan as DXF for CAD programs and the films in full size.

## Light

![The lamps of both designs go on one after another, numbers in lux at the desks, the entrance and the toilet](docs/assets/light.webp)

June gave positions of lamps and no luminous flux. Both designs are therefore calculated with the same lamps, and only the positions differ. In June there was no lamp between the entrance and the hall: 97 lx where my own table promised 200. Now it is 277 lx, and the darkest desk has 542 lx instead of 410.

The price is a higher power. The lamps of December take 738 W together, those of June would take 498 W.

## The induction loop

![Field of the loop on a plane that moves from 1.0 to 1.7 m: in June it covers two desks, in December one visitor](docs/assets/loop.webp)

A hearing aid with a coil (position T) hears the vertical part of a magnetic field. A wire in the floor makes this field, and the amplifier at the desk drives the wire with the voice of the clerk.

In June I drew the loop as a frame around two desks. Its edge runs 5 cm from the visitor. Near the wire the field changes quickly: when the visitor moves his head by 0.3 m, the level changes by up to 6.5 dB. And the person at the next desk sits inside the same loop and can listen to the conversation.

Now the wire lies around the place of the visitor, 1.80 x 1.90 m, two turns. The program adds up the field of its four sides with the law of Biot and Savart. A current of 1.5 A gives 0.4 A/m at the head of a seated person. Within 0.3 m around the head the level stays within 1.1 dB, and at the next desk it is 31 dB lower. The tests compare the formula with the closed solution for the axis of a rectangle, with a sum of 4000 short pieces of wire per side and with the field of a dipole far away.

**Not solved:** a standing person hears the loop 5.9 dB weaker, and EN 60118-4 allows 3 dB. A larger loop would be more even, but the neighbour would hear more. The desk is made for sitting, so the loop stays as it is and the check stays red.

## How it works

```mermaid
flowchart LR
    A[design/june.yaml] --> C[35 checks]
    B[design/room.yaml] --> C
    C --> R[results.json, tables]
    B --> S[7 sheets, SVG]
    B --> D[DXF]
    B --> V[3D picture]
    S --> P[report, PDF]
    C --> P
```

The room is a text file: walls, doors, desks, and every socket, lamp, button and sign with its position and height. Move a chair in the file, and the drawings, the bill of materials and the checks follow.

- **Ways:** the floor is a grid of 2 cm. The program looks for the largest disc that can roll from the entrance to a place without touching anything.
- **Exit signs:** a test stands in front of every sign, follows the arrow and has to come nearer to the door.
- **Signs:** a letter is large enough when a person with a visual acuity of 0.1 can read it from its distance.
- **Circuits:** length, current and voltage drop of nine circuits, at most 3.1 %, in the 24 V circuit of the call system.

## What went wrong and what I changed

| What | How it came out | Now |
|---|---|---|
| Eight sheets, and nobody saw that three rooms are closed | The search for a way returned 0 m | A check for every room |
| "1:75" on the sheets of June | 18 m are 304 mm on the paper, that is 1:59 | A test measures the sheet |
| Two ordinary sockets in the toilet, my own text asks for IP44 | A check compares the drawing with the text | One socket IP44 |
| The text has a call button beside the toilet bowl, the drawing does not | The same check | Button, cord and reset are in the file |
| The first way to the consultation room in December led through a gap of 0.70 m, between the ticket machine and the tactile plan | The width check passed, because there was another way round. It was visible on the sheet | A test walks along every drawn line |
| The first set of lamps in December gave 826 lx on the darkest desk | Table of the light | Weaker lamps, 542 lx |

## Run it

```bash
git clone https://github.com/hapole0n/accessible-service-centre
cd accessible-service-centre
python -m venv .venv && source .venv/bin/activate
pip install -e ".[pictures,dev]"
centre check          # the table, June against December
centre sheets         # seven sheets in two languages
centre dxf            # build/service-centre.en.dxf
centre report         # PDF, needs rsvg-convert (apt install librsvg2-bin)
pytest
```

The 3D picture: `python tools/render.py still room.png 1280`, a minute or two on two cores. On Windows activate with `.venv\Scripts\activate`.

| Folder | What |
|---|---|
| `design/` | both designs as data |
| `src/centre/` | checks, drawings, DXF, report |
| `tools/` | ray tracer for the 3D picture, films |
| `docs/sheets/` | the sheets in English and Polish |
| `coursework/` | text and sheets of June |

## Limitations

- The numbers from the building regulations and standards are quoted from the text I know. Some are usual values from guides. The table says which is which, and all of them have to be compared with the documents in force before anybody uses them.
- The light is a simple calculation: cosine law, one average value for reflections, no glare. Furniture makes no shadow on the numbers. A real project needs the files of real lamps.
- The tactile line does not lead to the ticket machine or to the consultation room: a blind person gets a number from the clerk or needs a machine with speech.
- The sliding door is the only way out. It has to stay open when the power fails and it also has to open on a fire alarm, to be checked with the fire officer.
- Loads are assumed. Short circuit, impedance of the fault loop and selectivity are not calculated.
- Steel in the floor changes the field of a loop. It is not in the calculation, only a measurement would show it.
- Nobody who uses a wheelchair, a white cane or a hearing aid has tried this design. That has to come before any real project.

## About

Coursework for Universal Design, master's degree at Lublin University of Technology, June 2026, corrected and rebuilt in December 2026. The ticket machine, the display and the tactile plan are new, they were not in the report of June.

The text and the sheets in `coursework/` are a copy of my report without the cover, my album number and the name of the lecturer. They were put into git in December 2026, their commits carry the date of the report as the author date. Everything else carries the day on which it was written.

Code and drawings: [MIT](LICENSE). Fonts in `tools/style/fonts`: SIL Open Font License. Contact: mail@kropyva.com
