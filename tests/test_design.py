import json

import pytest

from centre import checks, cli, electric
from centre.model import DECEMBER, JUNE, ROOT, load


def test_results_file_is_up_to_date():
    assert json.loads((ROOT / "results.json").read_text(encoding="utf-8")) == json.loads(json.dumps(cli.results()))


@pytest.mark.parametrize(("lang", "name"), [("en", "checks.md"), ("pl", "checks.pl.md")])
def test_table_is_up_to_date(lang, name):
    assert (ROOT / "docs" / name).read_text(encoding="utf-8") == cli.table(lang)


def test_only_the_known_point_is_open():
    r = checks.run(load(DECEMBER))
    assert {k for k, v in r.items() if not v["ok"]} == cli.KNOWN_OPEN


def test_june_is_read_as_it_was_drawn():
    d = load(JUNE)
    text = (ROOT / "coursework" / "report.md").read_text(encoding="utf-8")
    assert "0,90-1,20 m" in text and "około 18,0 m x 12,0 m" in text and "RCBO B16/30 mA" in text
    assert len(d.seats) == 20 and len(d.desks) == 3 and [q["id"] for q in d.doors] == ["entrance"]


def test_positions_of_june_against_the_sheets():
    """Every lamp of june.yaml has its label at the same place on sheet E-02 (18 m are 861.8 points there)."""
    import re

    svg = (ROOT / "coursework/drawings/E-02-lighting.svg").read_text(encoding="utf-8")
    k = (904.3 - 42.5) / 18
    labels = [(t, (float(x) - 42.5) / k, (678.4 - float(y)) / k) for x, y, t in re.findall(r'<text x="([\d.]+)" y="([\d.]+)"[^>]*>(L\d)</text>', svg) if float(x) < 904]
    lamps = load(JUNE).lamps("L1", "L2", "L3")
    assert len(labels) == len(lamps) == 20
    for t, x, y in lamps:
        assert any(t == a and abs(x - b) < 0.2 and abs(y - c) < 0.2 for a, b, c in labels), (t, x, y)


def test_every_circuit_of_a_device_exists_and_carries_its_load():
    d = load(DECEMBER)
    ids = {c["id"] for c in d.raw["circuits"]}
    assert {q.circuit for q in d.devices if q.circuit} <= ids | {"DALI"}
    for r in electric.circuit_table(d):
        assert r["current_a"] < int(r["breaker"][1:])


def test_voltage_drop_by_hand():
    """230 V, 1550 W, 22.6 m of 3 x 2.5 mm2 copper."""
    r = next(r for r in electric.circuit_table(load(DECEMBER)) if r["id"] == "F4")
    assert r["drop_percent"] == pytest.approx(100 * 2 * r["power_w"] * r["length_m"] / (56 * 2.5 * 230**2), abs=0.01)


def test_call_system_is_calculated_with_24_volt():
    """40 W at 24 V over 18.7 m of 1.5 mm2: 1.67 A and 3.09 %."""
    r = next(r for r in electric.circuit_table(load(DECEMBER)) if r["id"] == "F7")
    assert (r["volt"], r["power_w"], r["length_m"]) == (24, 40, 18.7)
    assert r["current_a"] == pytest.approx(40 / 24, abs=0.005)
    assert r["drop_percent"] == pytest.approx(100 * 2 * 40 * 18.7 / (56 * 1.5 * 24**2), abs=0.02)


def test_no_private_number_in_the_repository():
    import re

    for p in ROOT.rglob("*"):
        if p.suffix in {".md", ".svg", ".yaml", ".json"} and ".git" not in p.parts:
            assert not re.search(r"album \d", p.read_text(encoding="utf-8")), p
