"""The slide builder of the final presentation (Phase 8)."""

import pytest
from PIL import Image

from kalman_tracking.report import ReportError
from kalman_tracking.report.slides import Deck, parse_number

SPEC = {
    "title": {"en": "A deck", "tr": "Bir sunum"},
    "author": "Someone",
    "footer": "footer",
    "slides": [
        {"kind": "title", "title": {"en": "Title", "tr": "Başlık"}, "subtitle": "sub",
         "lines": ["a line"], "notes": {"en": "Hello.", "tr": "Merhaba."}},
        {"kind": "chart", "title": "Chart",
         "chart": {"type": "bar", "categories": ["a", "b"],
                   "series": [{"name": "s", "values": ["{{x}}", "1234.5"], "colors": ["kf", "gru"]}]},
         "column": [{"points": ["one **two**"]}, {"callouts": [{"value": "{{x}} m", "label": "l"}]}]},
        {"kind": "table", "title": "Table",
         "table": {"best": "row", "columns": ["", "A", "B"],
                   "rows": [{"cells": ["r", "{{x}}", "2.5"]}]}},
        {"kind": "figure", "title": "Figure", "image": "picture.png", "column": [{"lead": "lead"}]},
    ],
}


def fill(text: str) -> str:
    return text.replace("{{x}}", "1.5")


def deck(tmp_path, language: str) -> Deck:
    Image.new("RGB", (40, 20), "white").save(tmp_path / "picture.png")
    return Deck(SPEC, language, tmp_path, fill, lambda text: float(fill(text)))


def texts(slide) -> list[str]:
    return [shape.text_frame.text for shape in slide.shapes if shape.has_text_frame]


def test_a_deck_has_its_slides_text_and_notes(tmp_path):
    presentation = deck(tmp_path, "tr").build()
    slides = list(presentation.slides)
    assert len(slides) == 4
    assert "Başlık" in texts(slides[0])
    assert slides[0].notes_slide.notes_text_frame.text == "Merhaba."
    assert "1.5 m" in texts(slides[1])                      # filled by the deck's fill function
    core = presentation.core_properties
    assert (core.language, core.author, core.last_modified_by, core.comments) == ("tr-TR", "Someone", "Someone", "")


def test_chart_labels_follow_the_language(tmp_path):
    for language, expected in (("en", ["1.5", "1,234.5"]), ("tr", ["1,5", "1.234,5"])):
        chart = next(s for s in deck(tmp_path, language).build().slides[1].shapes if s.has_chart).chart
        labels = [point.data_label.text_frame.text for point in chart.plots[0].series[0].points]
        assert labels == expected


def test_the_lowest_number_of_a_row_is_marked(tmp_path):
    table = next(s for s in deck(tmp_path, "en").build().slides[2].shapes if s.has_table).table
    assert table.cell(1, 1).text_frame.paragraphs[0].runs[0].font.bold
    assert not table.cell(1, 2).text_frame.paragraphs[0].runs[0].font.bold


def test_a_missing_language_or_kind_stops_the_build(tmp_path):
    with pytest.raises(ReportError, match="no 'tr' text"):
        Deck({"slides": [{"kind": "divider", "title": {"en": "x"}}]}, "tr", tmp_path, fill, float).build()
    with pytest.raises(ReportError, match="unknown slide kind"):
        Deck({"slides": [{"kind": "poster"}]}, "en", tmp_path, fill, float).build()


def test_numbers_in_cells_are_read_in_either_style():
    assert parse_number("1,226.1 m") == 1226.1
    assert parse_number("1.226,1 m", decimal_comma=True) == 1226.1
    assert parse_number("−15,1", decimal_comma=True) == -15.1
    assert parse_number("diverges") is None
