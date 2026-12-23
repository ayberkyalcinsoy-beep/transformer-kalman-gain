"""The final report's numbers come from the result files (Phase 8)."""

import json

import pytest

from kalman_tracking.report import Filler, ReportError, Sources, decimal_comma, format_number, lookup, tie_units
from kalman_tracking.report import pdf as pdf_module
from kalman_tracking.report.pdf import missing_files, print_pdf, with_base

MINUS = "−"


@pytest.fixture
def sources(tmp_path):
    run = tmp_path / "results" / "runs" / "2026-01-01_main"
    run.mkdir(parents=True)
    method = lambda v: {"rmse_m": {"overall": {"value": v, "low": v - 1.0, "high": v + 1.5}}}  # noqa: E731
    metrics = {"sets": {"test_a": {
        "methods": {"IMM": method(181.24), "Net, seed 1": method(166.04), "Net, seed 2": method(166.36)},
        "groups": {"Net (2 seeds)": {"members": ["Net, seed 1", "Net, seed 2"], "rmse_m": {
            "overall": {"mean": 166.2, "min": 166.04, "max": 166.36}}}},
        "verdicts": {"Net vs IMM": {"overall": {"outcome": "better", "mean_difference_m": -15.04,
                                                "mean_difference_percent": -8.3}}},
        "gap_closed": {"Net (2 seeds)": {"overall": 0.4812}},
    }}, "rq3": {"rows": [{"method": "Net", "tracks": 1000, "rmse_m": [190.0, 192.0]},
                         {"method": "Net", "tracks": 3000, "rmse_m": [180.0, 184.0]}]}}
    (run / "metrics.json").write_text(json.dumps(metrics), encoding="utf-8")
    (tmp_path / "data.yaml").write_text("counts: {segments: 3290}\n", encoding="utf-8")
    (tmp_path / "tracks.csv").write_text('track,"Net, seed 1",IMM\n0,150.5,160\n1,1500,170\n2,2e32,180\n',
                                         encoding="utf-8")
    return Sources(tmp_path, {"main": "results/runs/2026-01-01_main"})


def test_numbers_are_written_with_a_typographic_minus_and_no_negative_zero():
    assert format_number(-6.44, ".1f") == f"{MINUS}6.4"
    assert format_number(3.06, "+.1f") == "+3.1"
    assert format_number(-0.04, ".1f") == "0.0"
    assert format_number(3290, ",d") == "3,290"
    assert format_number([1.0, 2.0, 6.0], "mean:.1f") == "3.0"
    assert format_number(0.4812, "pct:.0f") == "48"
    assert format_number("2026-12-09") == "2026-12-09"
    with pytest.raises(ReportError, match="non-number"):
        format_number("abc", ".1f")
    with pytest.raises(ReportError, match="not finite"):
        format_number(float("nan"), ".1f")


def test_lookup_follows_keys_indices_and_selectors(sources):
    data = sources.load("main")
    assert lookup(data, "rq3/rows/[method=Net,tracks=3000]/rmse_m/1") == 184.0
    assert lookup(data, "sets/test_a/methods/IMM/rmse_m/overall/value") == 181.24
    with pytest.raises(ReportError, match="matches 2 items"):
        lookup(data, "rq3/rows/[method=Net]/tracks")
    with pytest.raises(ReportError, match="no key 'nope'"):
        lookup(data, "sets/nope")
    assert sources.load("data.yaml")["counts"]["segments"] == 3290
    tracks = sources.load("tracks.csv")
    assert tracks["IMM"] == [160.0, 170.0, 180.0]
    assert format_number(tracks["Net, seed 1"], "count>1000:d") == "2"
    assert format_number(tracks["IMM"], "max:.0f") == "180"
    with pytest.raises(ReportError, match="needs a number"):
        format_number(tracks["IMM"], "count>x:d")
    with pytest.raises(ReportError, match="unknown source"):
        sources.load("other_run")


def test_placeholders_are_filled_from_methods_groups_and_verdicts(sources):
    filler = Filler(sources)
    text = filler.fill(
        '<p>{{rmse main test_a IMM overall}}, {{rmse main test_a "Net (2 seeds)" overall}} '
        '[{{range main test_a "Net (2 seeds)" overall}}], {{ci main test_a IMM overall}}; '
        '{{vcell main test_a "Net vs IMM" overall}} ({{vpct main test_a "Net vs IMM" overall}} %), '
        'gap {{gap main test_a "Net (2 seeds)" overall}} %, '
        '{{get main "rq3/rows/[method=Net,tracks=1000]/rmse_m" mean:.1f}}, '
        '{{get data.yaml counts/segments ,d}} segments, {{rmse_range main test_a "Net (2 seeds)" overall}}</p>')
    assert text == (
        f"<p>181.2, 166.2 [166.0–166.4], [180.2, 182.7]; better ({MINUS}15.0 m) ({MINUS}8.3 %), "
        f"gap 48 %, 191.0, 3,290 segments, 166.2 [166.0–166.4]</p>")
    assert len(filler.records) == 10
    assert filler.records[0].placeholder == "rmse main test_a IMM overall"
    assert filler.records[0].value == "181.2"


@pytest.mark.parametrize("placeholder,message", [
    ("{{rmse main test_a Unknown overall}}", "no method or group 'Unknown'"),
    ("{{rmse main test_b IMM overall}}", "no set 'test_b'"),
    ("{{rmse main test_a IMM turn}}", "no key 'turn'"),
    ("{{range main test_a IMM overall}}", "is a method, not a group"),
    ("{{verdict main test_a Other overall}}", "no verdict 'Other'"),
    ("{{sum main}}", "unknown function"),
    ("{{rmse main test_a}}", "wrong arguments"),
    ("{{table nope}}", "no table 'nope'"),
    ('{{rmse main test_a "IMM overall}}', "No closing quotation"),
])
def test_a_placeholder_that_names_nothing_stops_the_build(sources, placeholder, message):
    with pytest.raises(ReportError, match=message):
        Filler(sources).fill(placeholder)


def test_tables_take_their_cells_from_the_table_the_column_and_the_row(sources):
    tables = {"main": {
        "run": "main", "set": "test_a", "label_header": "Method",
        "columns": [{"header": "Overall", "phase": "overall"},
                    {"header": "Interval", "phase": "overall", "value": "ci"}],
        "rows": [{"section": "Classical"}, {"label": "IMM (7 modes)", "name": "IMM"},
                 {"section": "Learned"},
                 {"name": "Net (2 seeds)", "values": {"Overall": "rmse_range"},
                  "text": {"Interval": "\u2014"}, "highlight": True}],
    }}
    filler = Filler(sources, tables)
    table = filler.fill("{{table main}}")
    assert "<th>Method</th><th>Overall</th><th>Interval</th>" in table
    assert '<tr class="section"><td colspan="3">Classical</td></tr>' in table
    # the table's default value (rmse), the column's (ci), a row's per-column value and text
    assert "<tr><td>IMM (7 modes)</td><td>181.2</td><td>[180.2, 182.7]</td></tr>" in table
    assert ('<tr class="highlight"><td>Net (2 seeds)</td><td>166.2 [166.0\u2013166.4]</td>'
            '<td class="text">\u2014</td></tr>') in table
    assert len(filler.records) == 3
    # a row's value beats the table's but not the column's
    tables["main"]["rows"][1] = {"label": "IMM (7 modes)", "name": "IMM", "value": "verdict"}
    with pytest.raises(ReportError, match="no verdict 'IMM'"):
        Filler(sources, tables).fill("{{table main}}")
    only_interval = {"main": {**tables["main"], "columns": tables["main"]["columns"][1:],
                              "rows": tables["main"]["rows"][:2]}}
    assert "<td>[180.2, 182.7]</td>" in Filler(sources, only_interval).fill("{{table main}}")
    tables["main"]["rows"][1] = {"name": "Net (2 seeds)", "phase": "turn"}
    with pytest.raises(ReportError, match="no key 'turn'"):
        Filler(sources, tables).fill("{{table main}}")
    tables["main"]["rows"][1] = {"name": "IMM", "value": "sum"}
    with pytest.raises(ReportError, match="unknown value 'sum'"):
        Filler(sources, tables).fill("{{table main}}")
    tables["main"]["rows"][1] = {"name": "Nope", "text": {"Overall": "diverges", "Interval": "\u2014"}}
    table = Filler(sources, tables).fill("{{table main}}")
    assert '<tr><td>Nope</td><td class="text">diverges</td><td class="text">\u2014</td></tr>' in table
    for bad in ({"text": {"Turn": "x"}}, {"values": {"Turn": "ci"}}):
        tables["main"]["rows"][1] = {"name": "IMM", **bad}
        with pytest.raises(ReportError, match="no column \\['Turn'\\]"):
            Filler(sources, tables).fill("{{table main}}")


def test_code_excerpts_are_cut_from_the_source_as_they_are(sources):
    module = sources.root / "src" / "module.py"
    module.parent.mkdir()
    module.write_text("class A:\n    def f(self, a, b):   \n        if a < b:\n"
                      "            return a & b\n        return b\n\n    def g(self):\n        return 1\n",
                      encoding="utf-8")
    filler = Filler(sources)
    page = filler.fill('<pre>{{code src/module.py "def f" "return b"}}</pre>')
    assert page == ("<pre>def f(self, a, b):\n    if a &lt; b:\n        return a &amp; b\n"
                    "    return b</pre>")
    assert filler.records == []  # code is not a number
    assert filler.fill('{{code src/module.py "def g" "def g"}}') == "def g(self):"


@pytest.mark.parametrize("placeholder, message", [
    ('{{code src/module.py "return" "b"}}', "'return' is on 3 lines"),
    ('{{code src/module.py "def g" "def f"}}', "no line holds 'def f' from 'def g' on"),
    ('{{code src/other.py "def f" "return b"}}', "no file 'src/other.py'"),
    ('{{code ../outside.py "def f" "return b"}}', "no file '../outside.py'"),
])
def test_a_code_excerpt_that_does_not_fit_the_source_stops_the_build(sources, placeholder, message):
    (sources.root / "src").mkdir()
    (sources.root / "src" / "module.py").write_text(
        "def f(a, b):\n    return a\n    return b\n\ndef g():\n    return 1\n", encoding="utf-8")
    with pytest.raises(ReportError, match=message):
        Filler(sources).fill(placeholder)


def test_the_page_points_at_the_repository_and_its_files_must_exist(tmp_path):
    (tmp_path / "fig.png").write_bytes(b"png")
    page = '<html><head><link href="style.css"></head><img src="fig.png"><a href="#s1">x</a></html>'
    assert missing_files(page, tmp_path) == ["style.css"]
    based = with_base(page, tmp_path)
    assert based.startswith(f'<html><head>\n<base href="{tmp_path.resolve().as_uri()}/">')
    with pytest.raises(ReportError, match="no <head>"):
        with_base("<p>x</p>", tmp_path)


def test_a_number_and_its_unit_stay_on_one_line():
    nb = "\u00a0"
    assert tie_units("181.2 m, 3 °/s, 48 %, 2 g, 64 s, 5 km, 110 m/s, 11.6 m/s²") == (
        f"181.2{nb}m, 3{nb}°/s, 48{nb}%, 2{nb}g, 64{nb}s, 5{nb}km, 110{nb}m/s, 11.6{nb}m/s²")
    assert tie_units("3 modes, 2 steps, 12 numbers, 1 more") == "3 modes, 2 steps, 12 numbers, 1 more"


def test_turkish_documents_get_a_decimal_comma():
    assert [decimal_comma(v) for v in ("7,059", "166.1", "−15.1", "1,234.5")] == ["7.059", "166,1", "−15,1", "1.234,5"]


def test_the_next_browser_prints_when_one_fails(tmp_path, monkeypatch):
    first, second = tmp_path / "first.exe", tmp_path / "second.exe"
    first.write_text("x")
    second.write_text("x")
    target = tmp_path / "out.pdf"

    def render(page, pdf, browser):
        if browser == first:
            raise ReportError("the browser wrote no PDF")
        pdf.write_bytes(b"%PDF")

    monkeypatch.setattr(pdf_module, "render_pdf", render)
    used = print_pdf(tmp_path / "page.html", target, [str(tmp_path / "missing.exe"), str(first), str(second)])
    assert used == second and target.read_bytes() == b"%PDF"
    with pytest.raises(ReportError, match="no browser printed the PDF: first.exe"):
        print_pdf(tmp_path / "page.html", target, [str(first)])
    with pytest.raises(ReportError, match="no browser found"):
        print_pdf(tmp_path / "page.html", target, [str(tmp_path / "missing.exe")])
