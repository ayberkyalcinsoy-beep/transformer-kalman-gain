"""The speaker script of the final presentation (kalman_tracking.report.narration)."""

import pytest

from kalman_tracking.report import ReportError
from kalman_tracking.report.narration import clock, main_slides, narration_html, speaking_seconds
from kalman_tracking.report.slides import SlideText

LABELS = {"heading": "Script", "subtitle": "what to say", "main": "Talk", "backup": "Backup",
          "slide": "Slide", "time": "about {time} at {wpm} words a minute", "minutes": "min",
          "seconds": "s"}


def words(n: int) -> tuple[str, ...]:
    return (" ".join(["word"] * n),)


SLIDES = [
    SlideText(1, "title", "Opening", words(130)),
    SlideText(2, "chart", "Result <b>", ("First & second.", "Next paragraph.")),
    SlideText(3, "divider", "Backup slides", words(4)),
    SlideText(4, "figure", "Detail", words(130)),
]


def test_the_time_of_a_slide_is_rounded_up_to_five_seconds():
    assert speaking_seconds(words(130), 130) == 60
    assert speaking_seconds(words(131), 130) == 65
    assert speaking_seconds(("a b", "c"), 60) == 5
    assert speaking_seconds((), 130) == 0
    with pytest.raises(ReportError, match="pace"):
        speaking_seconds(words(10), 0)


def test_times_are_written_in_minutes_and_seconds():
    assert clock(40, LABELS) == "40 s"
    assert clock(65, LABELS) == "1 min 5 s"
    assert clock(540, LABELS) == "9 min"
    assert clock(0, LABELS) == "0 s"


def test_the_talk_ends_at_the_first_divider():
    assert [slide.number for slide in main_slides(SLIDES)] == [1, 2]
    assert len(main_slides(SLIDES[:2])) == 2


def test_the_script_has_a_cover_and_a_page_per_slide():
    page = narration_html(SLIDES, LABELS, 130, "en", "A talk", ["Someone"], {1: "pictures/slide01.png"})
    assert page.count('<section class="page">') == 4
    assert "<h1>A talk</h1>" in page and "Someone" in page
    # only the slides before the divider count: 60 s + 5 s
    assert "about 1 min 5 s at 130 words a minute" in page
    assert '<img class="shot" src="pictures/slide01.png"' in page
    assert page.count("<img") == 1
    assert "<p>First &amp; second.</p><p>Next paragraph.</p>" in page
    assert "Result &lt;b&gt;" in page and "Result <b>" not in page
    assert '<td colspan="3">Backup</td>' in page
    assert '<html lang="en">' in page


def test_the_script_needs_its_labels_and_slides():
    labels = {key: value for key, value in LABELS.items() if key != "seconds"}
    with pytest.raises(ReportError, match="seconds"):
        narration_html(SLIDES, labels, 130, "en", "A talk")
    with pytest.raises(ReportError, match="no slides"):
        narration_html([], LABELS, 130, "en", "A talk")
