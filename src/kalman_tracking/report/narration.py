"""The speaker script of the final presentation: one page per slide, with the slide's picture
and what to say, made from the speaker notes of the slide file.

The notes are filled by the deck (kalman_tracking.report.slides.Deck.outline), so the script
says the same numbers as the slides. The time of a slide is estimated from its words and a
speaking pace; the slides after the first divider are backup slides and do not count towards
the time of the talk. The page is printed to PDF like the report (kalman_tracking.report.pdf).
"""

from __future__ import annotations

import html
import math
from collections.abc import Mapping, Sequence

from kalman_tracking.report.slides import SlideText
from kalman_tracking.report.values import ReportError

LABELS = ("heading", "subtitle", "main", "backup", "slide", "time", "minutes", "seconds")

CSS = """
@page { size: A4; margin: 15mm 17mm 14mm 17mm;
        @bottom-right { content: counter(page); font-size: 9pt; color: #5F6B7A; } }
html { font-family: Calibri, "Segoe UI", Arial, sans-serif; font-size: 11.5pt; color: #222831; }
body { margin: 0; }
h1 { font-size: 24pt; color: #13233A; margin: 0 0 4pt 0; }
h2 { font-size: 15pt; color: #13233A; margin: 2pt 0 8pt 0; line-height: 1.2; }
.subtitle { font-size: 14pt; color: #D9480F; margin: 0 0 14pt 0; }
.lines { color: #5F6B7A; margin: 0 0 16pt 0; line-height: 1.4; }
.total { font-size: 12pt; margin: 0 0 12pt 0; }
table.toc { border-collapse: collapse; width: 100%; font-size: 10.5pt; }
table.toc td { padding: 3pt 6pt; border-bottom: 0.5pt solid #D5DCE4; vertical-align: top; }
table.toc td.n, table.toc td.t { white-space: nowrap; color: #5F6B7A; }
table.toc td.t { text-align: right; }
table.toc tr.section td { color: #D9480F; font-weight: bold; padding-top: 10pt; border-bottom: none; }
section.page { break-before: page; }
.head { display: flex; justify-content: space-between; font-size: 10pt; color: #5F6B7A; }
.head .n { color: #D9480F; font-weight: bold; }
img.shot { width: 100%; border: 0.75pt solid #D5DCE4; margin: 0 0 10pt 0; }
.script p { margin: 0 0 7pt 0; line-height: 1.45; text-align: left; }
"""


def word_count(notes: Sequence[str]) -> int:
    return sum(len(paragraph.split()) for paragraph in notes)


def speaking_seconds(notes: Sequence[str], words_per_minute: float) -> int:
    """The time to say the notes at the given pace, rounded up to 5 s (0 without notes)."""
    if words_per_minute <= 0:
        raise ReportError("the speaking pace must be positive")
    words = word_count(notes)
    return 0 if words == 0 else 5 * math.ceil(words * 60.0 / words_per_minute / 5)


def clock(seconds: int, labels: Mapping[str, str]) -> str:
    """'40 s', '1 min 5 s' or '9 min' in the document's words."""
    minutes, rest = divmod(int(seconds), 60)
    parts = ([f"{minutes} {labels['minutes']}"] if minutes else []) + \
        ([f"{rest} {labels['seconds']}"] if rest or not minutes else [])
    return " ".join(parts)


def main_slides(slides: Sequence[SlideText]) -> list[SlideText]:
    """The slides of the talk: those before the first divider (the backups come after it)."""
    talk = []
    for slide in slides:
        if slide.kind == "divider":
            break
        talk.append(slide)
    return talk


def narration_html(slides: Sequence[SlideText], labels: Mapping[str, str], words_per_minute: float,
                   language: str, title: str, lines: Sequence[str] = (),
                   images: Mapping[int, str] | None = None) -> str:
    """The speaker script as one HTML page: a cover with the slide list and the time of the
    talk, then one page per slide. `images` maps slide numbers to picture paths (written as
    they are into src); slides without one get no picture."""
    missing = [key for key in LABELS if key not in labels]
    if missing:
        raise ReportError(f"the speaker script needs the labels {', '.join(missing)}")
    if not slides:
        raise ReportError("the speaker script has no slides")
    images = images or {}
    talk = {slide.number for slide in main_slides(slides)}
    seconds = {slide.number: speaking_seconds(slide.notes, words_per_minute) for slide in slides}
    total = sum(seconds[number] for number in talk)
    esc = lambda text: html.escape(text, quote=False)  # noqa: E731
    pace = labels["time"].replace("{time}", clock(total, labels)).replace("{wpm}", f"{words_per_minute:g}")

    rows = [f'<tr class="section"><td colspan="3">{esc(labels["main"])}</td></tr>']
    for slide in slides:
        if slide.number not in talk and slide.kind == "divider":
            rows.append(f'<tr class="section"><td colspan="3">{esc(labels["backup"])}</td></tr>')
            continue
        rows.append(f'<tr><td class="n">{slide.number}</td><td>{esc(slide.title)}</td>'
                    f'<td class="t">{esc(clock(seconds[slide.number], labels)) if seconds[slide.number] else ""}</td></tr>')
    cover = [f"<h1>{esc(title)}</h1>",
             f'<p class="subtitle">{esc(labels["heading"])}: {esc(labels["subtitle"])}</p>',
             '<p class="lines">' + "<br>".join(esc(line) for line in lines if line) + "</p>",
             f'<p class="total"><b>{esc(labels["main"])}:</b> {esc(pace)}</p>',
             '<table class="toc">', *rows, "</table>"]

    pages = []
    for slide in slides:
        kind = labels["main"] if slide.number in talk else labels["backup"]
        head = (f'<div class="head"><span><span class="n">{esc(labels["slide"])} {slide.number}</span>'
                f" · {esc(kind)}</span><span>{esc(clock(seconds[slide.number], labels)) if seconds[slide.number] else ''}</span></div>")
        picture = (f'<img class="shot" src="{html.escape(images[slide.number])}" alt="">'
                   if slide.number in images else "")
        script = "".join(f"<p>{esc(paragraph)}</p>" for paragraph in slide.notes)
        pages.append(f'<section class="page">{head}<h2>{esc(slide.title)}</h2>{picture}'
                     f'<div class="script">{script}</div></section>')

    return "\n".join([
        "<!DOCTYPE html>", f'<html lang="{html.escape(language)}">', "<head>", '<meta charset="utf-8">',
        f"<title>{esc(title)}: {esc(labels['heading'])}</title>", f"<style>{CSS}</style>", "</head>",
        "<body>", *cover, *pages, "</body>", "</html>", ""])
