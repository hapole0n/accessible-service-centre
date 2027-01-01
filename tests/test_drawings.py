import re
import xml.etree.ElementTree as ET

import ezdxf
import pytest

from centre import dxf
from centre.model import DECEMBER, ROOT, load
from centre.sheets import SHEETS, write_all


@pytest.mark.parametrize("lang", ["en", "pl"])
def test_sheets_in_the_repository_are_up_to_date(tmp_path, lang):
    for p in write_all(load(DECEMBER), tmp_path, lang):
        ET.parse(p)
        assert p.read_text(encoding="utf-8") == (ROOT / "docs/sheets" / p.name).read_text(encoding="utf-8"), p.name


def test_plan_is_really_1_to_75(tmp_path):
    svg = write_all(load(DECEMBER), tmp_path, "en")[0].read_text(encoding="utf-8")
    assert 'width="420mm" height="297mm" viewBox="0 0 420 297"' in svg
    floor = re.search(r'<rect x="34" y="52" width="([\d.]+)" height="([\d.]+)" fill="#fbfaf7"', svg)
    assert [float(v) * 75 / 1000 for v in floor.groups()] == [18, 12]


def test_all_text_stays_on_the_paper(tmp_path):
    from PIL import ImageFont

    font = ImageFont.truetype(str(ROOT / "tools/style/fonts/LiberationSans-Regular.ttf"), 100)
    for lang in ("en", "pl"):
        for p in write_all(load(DECEMBER), tmp_path, lang):
            for x, size, attrs, text in re.findall(r'<text x="([\d.]+)" y="[\d.]+" font-size="([\d.]+)"([^>]*)>([^<]+)</text>', p.read_text(encoding="utf-8")):
                w = font.getlength(text) / 100 * float(size) * (1.06 if "bold" in attrs else 1)
                left = float(x) - (w if '"end"' in attrs else w / 2 if '"middle"' in attrs else 0)
                assert left > 8 and left + w < 412, (p.name, text)


def test_dxf_opens_and_has_the_room(tmp_path):
    doc = ezdxf.readfile(dxf.write(load(DECEMBER), tmp_path / "a.dxf"))
    assert not doc.audit().errors
    msp = doc.modelspace()
    corners = [p for e in msp.query('LWPOLYLINE[layer=="A-WALL"]') for p in e.get_points("xy")]
    assert (min(x for x, _ in corners), max(y for _, y in corners)) == pytest.approx((-0.3, 12.3))
    assert len(msp.query('CIRCLE[layer=="T-CALL"]')) == 8
    assert doc.header["$INSUNITS"] == 6
    assert len(SHEETS) == 7


def test_walls_have_gaps_exactly_at_the_doors():
    d = load(DECEMBER)
    pieces = dxf.wall_pieces(d)
    for q in d.doors:
        for along, open_ in ((q["from"] - 0.05, False), ((q["from"] + q["to"]) / 2, True), (q["to"] + 0.05, False)):
            at = q["at"] - (0.1 if q["room"] == "hall" else 0)
            x, y = (along, at) if q["wall"] == "h" else (at, along)
            assert any(r.contains(x, y) for r in pieces) is not open_, (q["id"], along)


def test_wall_view_shows_only_its_own_side():
    """The switch of the consultation room hangs inside, view E is drawn from the entrance."""
    from centre.svg import Svg
    from centre.views import Wall

    d = load(DECEMBER)
    seen = {}
    for look in ("right", "left"):
        s = Svg(200, 100)
        Wall(s, d, 10, 10, "v", 13.0, 0.0, 4.0, look, "en").draw("E")
        seen[look] = ">S<" in s.source()
    assert seen == {"right": False, "left": True}
