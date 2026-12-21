"""The final presentation (Phase 8): PowerPoint decks built from one slide file.

The slide file (docs/sunum/final/slides.yaml) holds the text of every slide in English and
Turkish side by side, with the same placeholders as the report, so the numbers on the slides
come from the same run records. A text is either one string (the same in every language) or a
mapping {en: ..., tr: ...}; `**...**` marks bold. Each slide has a `kind` that picks its
layout:

    title     dark opening slide: title, subtitle, author, course, motif
    divider   dark slide with one heading (e.g. the backup slides)
    figure    a picture on one side, a column of content on the other
    chart     a native PowerPoint chart (bar, grouped bar or line) and a column of content
    cards     two to four cards, each with a large value, a label and a short text
    diagram   the block diagram of the method and a row of short notes
    table     a full-width table and a few points
    closing   dark slide with labelled rows (the answers to the research questions)

A content column is a list of blocks: {lead: text}, {points: [texts]}, {callouts: [{value,
label}]}, {table: {...}} and {note: text}. Chart values are placeholders too; they are filled
without the Turkish decimal comma and read as numbers. A figure's `crop` ({left, top, right,
bottom}, in pixels) trims its picture, e.g. a run record's figure title.

`notes` are the speaker notes; paragraphs are separated by a blank line. After `build()`,
`outline` holds every slide's number, kind, title and notes for the speaker script
(kalman_tracking.report.narration).
"""

from __future__ import annotations

import io
import math
import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from lxml import etree
from PIL import Image
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION, XL_MARKER_STYLE
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.lang import MSO_LANGUAGE_ID
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

from kalman_tracking.report.template import decimal_comma
from kalman_tracking.report.values import ReportError

WIDTH, HEIGHT = 13.333, 7.5          # 16:9, inches
MARGIN = 0.6
TITLE_TOP, TITLE_HEIGHT = 0.4, 0.85
BODY_TOP = 1.45
BODY_BOTTOM = 6.85
FONT = "Calibri"

COLORS = {
    "navy": "13233A", "ink": "222831", "muted": "5F6B7A", "tint": "EEF2F6", "line": "D5DCE4",
    "white": "FFFFFF", "accent": "D9480F", "soft": "C9D6E8",
    # methods, the same on every chart
    "kf": "8C96A3", "imm": "6A4CE2", "gru": "257DE0", "transformer": "D9480F", "bound": "2F9E44",
    "transformer_light": "F4A178", "gru_light": "93BDF0",
}
LANGUAGES = {"en": MSO_LANGUAGE_ID.ENGLISH_US, "tr": MSO_LANGUAGE_ID.TURKISH}
_BOLD = re.compile(r"\*\*(.+?)\*\*")
_NUMERIC = re.compile(r"[−+-]?[\d.,]+(\s?(m|%|°/s))?")


@dataclass(frozen=True)
class SlideText:
    """What a slide says: its number, kind, title and speaker notes (one string a paragraph)."""

    number: int
    kind: str
    title: str
    notes: tuple[str, ...]


def paragraphs(text: str) -> tuple[str, ...]:
    """The paragraphs of a text (split at line breaks), each on one line."""
    return tuple(" ".join(part.split()) for part in text.split("\n") if part.strip())


def rgb(name: str) -> RGBColor:
    return RGBColor.from_string(COLORS.get(name, name))


class Deck:
    """Builds one deck (one language) from the slide file.

    `fill_text(text)` fills the placeholders of a text in this deck's number style;
    `fill_number(text)` fills a chart value and returns it as a float.
    """

    def __init__(self, spec: Mapping[str, Any], language: str, root: Path,
                 fill_text: Callable[[str], str], fill_number: Callable[[str], float]) -> None:
        if language not in LANGUAGES:
            raise ReportError(f"unknown language '{language}' (known: {', '.join(LANGUAGES)})")
        self.spec = spec
        self.language = language
        self.root = root
        self._fill_text = fill_text
        self._fill_number = fill_number
        self.prs = Presentation()
        self.prs.slide_width = Inches(WIDTH)
        self.prs.slide_height = Inches(HEIGHT)
        self.warnings: list[str] = []
        self.outline: list[SlideText] = []
        self._renderers: dict[str, Callable[[Any, Mapping[str, Any]], None]] = {
            "title": self._title_slide, "divider": self._divider, "figure": self._figure,
            "chart": self._chart_slide, "cards": self._cards, "diagram": self._diagram,
            "table": self._table_slide, "closing": self._closing,
        }

    # -- text ----------------------------------------------------------------------------

    def text(self, value: Any) -> str:
        """The text of `value` in this deck's language, placeholders filled."""
        if value is None:
            return ""
        if isinstance(value, Mapping):
            if self.language not in value:
                raise ReportError(f"no '{self.language}' text in {dict(value)}")
            value = value[self.language]
        return self._fill_text(str(value))

    def _runs(self, paragraph, text: str, size: float, color: str, bold: bool = False,
              accent: str | None = None) -> None:
        """Add `text` to `paragraph`; **bold** parts are bold (and in `accent` if given)."""
        parts = _BOLD.split(text)
        for index, part in enumerate(parts):
            if not part:
                continue
            strong = index % 2 == 1
            run = paragraph.add_run()
            run.text = part
            font = run.font
            font.name = FONT
            font.size = Pt(size)
            font.bold = bold or strong
            font.color.rgb = rgb(accent if strong and accent else color)
            font.language_id = LANGUAGES[self.language]

    def _textbox(self, slide, x: float, y: float, w: float, h: float, paragraphs: Sequence[str],
                 size: float, color: str = "ink", bold: bool = False, align=PP_ALIGN.LEFT,
                 anchor=MSO_ANCHOR.TOP, bullets: bool = False, space_after: float = 6,
                 accent: str | None = None, name: str | None = None, line_spacing: float = 1.05):
        box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        if name:
            box.name = name
        frame = box.text_frame
        frame.word_wrap = True
        frame.auto_size = None
        frame.vertical_anchor = anchor
        frame.margin_left = frame.margin_right = Inches(0.04)
        frame.margin_top = frame.margin_bottom = Inches(0.02)
        for index, text in enumerate(paragraphs):
            paragraph = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
            paragraph.alignment = align
            paragraph.line_spacing = line_spacing
            paragraph.space_after = Pt(space_after)
            if bullets:
                _bullet(paragraph, size)
            self._runs(paragraph, text, size, color, bold, accent)
        self._check_fit(paragraphs, w, h, size, space_after, bullets, name or "text")
        return box

    def _check_fit(self, paragraphs: Sequence[str], w: float, h: float, size: float,
                   space_after: float, bullets: bool, what: str) -> None:
        needed = text_height(paragraphs, w - (0.3 if bullets else 0.08), size, space_after)
        if needed > h + 0.05:
            self.warnings.append(f"slide {len(self.prs.slides)}: {what} may overflow "
                                 f"({needed:.2f} in needed, {h:.2f} in available)")

    # -- frame ---------------------------------------------------------------------------

    def _new_slide(self, dark: bool = False):
        slide = self.prs.slides.add_slide(self.prs.slide_layouts[6])
        fill = slide.background.fill
        fill.solid()
        fill.fore_color.rgb = rgb("navy" if dark else "white")
        return slide

    def _heading(self, slide, text: str) -> None:
        """The slide title on one line: 30 pt, or smaller (down to 24 pt) if it is long."""
        width = WIDTH - 2 * MARGIN
        size = next((s for s in (30, 28, 26) if text_height([text], width - 0.08, s, 0) < 0.6), 24)
        self._textbox(slide, MARGIN, TITLE_TOP, width, TITLE_HEIGHT, [text], size, "navy",
                      bold=True, anchor=MSO_ANCHOR.MIDDLE, name="Title", space_after=0)

    def _footer(self, slide, number: int) -> None:
        footer = self.text(self.spec.get("footer"))
        if footer:
            self._textbox(slide, MARGIN, 7.02, 9.0, 0.3, [footer], 11, "muted", name="Footer",
                          space_after=0)
        self._textbox(slide, WIDTH - MARGIN - 1.0, 7.02, 1.0, 0.3, [str(number)], 11, "muted",
                      align=PP_ALIGN.RIGHT, name="Slide number", space_after=0)

    def _notes(self, slide, item: Mapping[str, Any]) -> None:
        notes = paragraphs(self.text(item.get("notes")))
        if notes:
            slide.notes_slide.notes_text_frame.text = "\n".join(notes)
        self.outline.append(SlideText(len(self.prs.slides), str(item.get("kind")),
                                      self.text(item.get("title")), notes))

    # -- building ------------------------------------------------------------------------

    def build(self) -> Presentation:
        slides = self.spec.get("slides") or []
        if not slides:
            raise ReportError("the slide file has no slides")
        for item in slides:
            kind = item.get("kind")
            if kind not in self._renderers:
                raise ReportError(f"unknown slide kind '{kind}' (known: {', '.join(self._renderers)})")
            dark = kind in ("title", "divider", "closing")
            slide = self._new_slide(dark)
            self._renderers[kind](slide, item)
            if not dark:
                self._footer(slide, len(self.prs.slides))
            self._notes(slide, item)
        core = self.prs.core_properties
        core.title = self.text(self.spec.get("title"))
        core.author = self.text(self.spec.get("author"))
        # python-pptx's default template carries its own author and comment; replace them.
        core.last_modified_by = core.author
        core.comments = ""
        core.language = {"en": "en-US", "tr": "tr-TR"}[self.language]
        return self.prs

    # -- slide kinds ---------------------------------------------------------------------

    def _title_slide(self, slide, item: Mapping[str, Any]) -> None:
        motif = self.text(item.get("motif"))
        if motif:
            self._textbox(slide, MARGIN + 0.2, 0.9, 6.0, 1.1, [motif], 40, "accent", bold=True,
                          name="Motif", space_after=0)
        self._textbox(slide, MARGIN + 0.2, 2.15, WIDTH - 2 * MARGIN - 0.4, 1.9,
                      [self.text(item["title"])], 44, "white", bold=True, name="Title",
                      anchor=MSO_ANCHOR.BOTTOM, space_after=0, line_spacing=0.95)
        self._textbox(slide, MARGIN + 0.2, 4.15, WIDTH - 2 * MARGIN - 0.4, 0.9,
                      [self.text(item.get("subtitle"))], 24, "soft", name="Subtitle", space_after=0)
        lines = [self.text(line) for line in item.get("lines", [])]
        self._textbox(slide, MARGIN + 0.2, 5.45, WIDTH - 2 * MARGIN - 0.4, 1.4, lines, 17,
                      "white", name="Author", space_after=4)

    def _divider(self, slide, item: Mapping[str, Any]) -> None:
        self._textbox(slide, MARGIN + 0.2, 2.8, WIDTH - 2 * MARGIN - 0.4, 1.2,
                      [self.text(item["title"])], 40, "white", bold=True, name="Title",
                      anchor=MSO_ANCHOR.MIDDLE, space_after=0)
        if item.get("subtitle"):
            self._textbox(slide, MARGIN + 0.2, 4.0, WIDTH - 2 * MARGIN - 0.4, 0.8,
                          [self.text(item["subtitle"])], 20, "soft", name="Subtitle")

    def _closing(self, slide, item: Mapping[str, Any]) -> None:
        self._textbox(slide, MARGIN + 0.2, 0.45, WIDTH - 2 * MARGIN, 0.9,
                      [self.text(item["title"])], 34, "white", bold=True, name="Title",
                      anchor=MSO_ANCHOR.MIDDLE, space_after=0)
        rows = item.get("rows", [])
        top, bottom = 1.55, 6.45
        gap = 0.18
        height = (bottom - top - gap * (len(rows) - 1)) / max(len(rows), 1)
        label_width = float(item.get("label_width", 1.7))
        answer_x = MARGIN + 0.3 + label_width
        for index, row in enumerate(rows):
            y = top + index * (height + gap)
            self._textbox(slide, MARGIN + 0.2, y, label_width, height, [self.text(row["label"])],
                          22, "accent", bold=True, name=f"Label {index + 1}", space_after=0)
            self._textbox(slide, answer_x, y + 0.02, WIDTH - MARGIN - 0.2 - answer_x, height,
                          [self.text(row["text"])], 18, "white", name=f"Answer {index + 1}",
                          accent="soft")
        footer = self.text(item.get("footer"))
        if footer:
            self._textbox(slide, MARGIN + 0.2, 6.75, WIDTH - 2 * MARGIN, 0.4, [footer], 13,
                          "soft", name="Footer", space_after=0)

    def _split(self, item: Mapping[str, Any]) -> tuple[tuple[float, float], tuple[float, float]]:
        """The visual's and the column's x and width, from `side` and `visual_width`."""
        visual = float(item.get("visual_width", 7.4))
        column = WIDTH - 2 * MARGIN - visual - 0.4
        if item.get("side", "left") == "left":
            return (MARGIN, visual), (MARGIN + visual + 0.4, column)
        return (WIDTH - MARGIN - visual, visual), (MARGIN, column)

    def _figure(self, slide, item: Mapping[str, Any]) -> None:
        self._heading(slide, self.text(item["title"]))
        (vx, vw), (cx, cw) = self._split(item)
        caption = self.text(item.get("caption"))
        bottom = BODY_BOTTOM - (0.55 if caption else 0)
        x, y, w, h = self._picture(slide, self.text(item["image"]), vx, BODY_TOP, vw, bottom - BODY_TOP,
                                   item.get("crop"))
        if caption:
            self._textbox(slide, vx, y + h + 0.08, vw, 0.5, [caption], 12, "muted", name="Caption")
        self._column(slide, item.get("column", []), cx, BODY_TOP, cw, BODY_BOTTOM - BODY_TOP)

    def _chart_slide(self, slide, item: Mapping[str, Any]) -> None:
        self._heading(slide, self.text(item["title"]))
        (vx, vw), (cx, cw) = self._split(item)
        caption = self.text(item.get("caption"))
        bottom = BODY_BOTTOM - (0.5 if caption else 0)
        self._chart(slide, item["chart"], vx, BODY_TOP, vw, bottom - BODY_TOP)
        if caption:
            self._textbox(slide, vx, bottom + 0.05, vw, 0.45, [caption], 12, "muted", name="Caption")
        self._column(slide, item.get("column", []), cx, BODY_TOP, cw, BODY_BOTTOM - BODY_TOP)

    def _cards(self, slide, item: Mapping[str, Any]) -> None:
        self._heading(slide, self.text(item["title"]))
        cards = item["cards"]
        note = self.text(item.get("note"))
        gap = 0.35
        width = (WIDTH - 2 * MARGIN - gap * (len(cards) - 1)) / len(cards)
        bottom = BODY_BOTTOM - (0.75 if note else 0)
        for index, card in enumerate(cards):
            x = MARGIN + index * (width + gap)
            self._panel(slide, x, BODY_TOP, width, bottom - BODY_TOP, f"Card {index + 1}")
            self._textbox(slide, x + 0.3, BODY_TOP + 0.25, width - 0.6, 0.95,
                          [self.text(card["value"])], 44, "accent", bold=True,
                          name=f"Card {index + 1} value", space_after=0)
            self._textbox(slide, x + 0.3, BODY_TOP + 1.2, width - 0.6, 0.75,
                          [self.text(card["label"])], 18, "navy", bold=True,
                          name=f"Card {index + 1} label", space_after=0)
            points = [self.text(point) for point in card.get("points", [])]
            self._textbox(slide, x + 0.3, BODY_TOP + 2.0, width - 0.6, bottom - BODY_TOP - 2.2,
                          points, 15, bullets=True, name=f"Card {index + 1} text", space_after=6)
        if note:
            self._textbox(slide, MARGIN, bottom + 0.15, WIDTH - 2 * MARGIN, 0.6, [note], 15,
                          "muted", name="Note", accent="ink")

    def _table_slide(self, slide, item: Mapping[str, Any]) -> None:
        self._heading(slide, self.text(item["title"]))
        rows = item["table"]["rows"]
        height = float(item["table"].get("row_height", 0.5)) * (len(rows) + 1)
        self._table(slide, item["table"], MARGIN, BODY_TOP, WIDTH - 2 * MARGIN, height)
        points = [self.text(point) for point in item.get("points", [])]
        if points:
            top = BODY_TOP + height + 0.35
            self._textbox(slide, MARGIN, top, WIDTH - 2 * MARGIN, BODY_BOTTOM - top, points, 16,
                          bullets=True, name="Points", accent="navy")

    def _diagram(self, slide, item: Mapping[str, Any]) -> None:
        self._heading(slide, self.text(item["title"]))
        boxes = {key: self.text(value) for key, value in item["boxes"].items()}
        y1, y2, h = 1.75, 3.6, 1.05
        positions = {                                   # x, y, w of each box
            "predict": (0.6, y1, 3.3), "innovation": (4.5, y1, 3.6), "update": (8.7, y1, 4.0),
            "features": (0.6, y2, 3.3), "network": (4.5, y2, 3.6), "correction": (8.7, y2, 1.6),
            "gain": (11.1, y2, 1.6),
        }
        filled = {"network": ("accent", "white"), "correction": ("accent", "white")}
        for key, (x, y, w) in positions.items():
            fill, ink = filled.get(key, ("tint", "navy"))
            shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y),
                                           Inches(w), Inches(h))
            shape.name = f"Box {key}"
            shape.adjustments[0] = 0.12
            shape.fill.solid()
            shape.fill.fore_color.rgb = rgb(fill)
            shape.line.fill.background()
            shape.shadow.inherit = False
            frame = shape.text_frame
            frame.word_wrap = True
            frame.margin_left = frame.margin_right = Inches(0.1)
            frame.vertical_anchor = MSO_ANCHOR.MIDDLE
            for index, line in enumerate(boxes[key].split("\n")):
                paragraph = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
                paragraph.alignment = PP_ALIGN.CENTER
                self._runs(paragraph, line, 16 if index == 0 else 13, ink, bold=index == 0)
        mid1, mid2 = y1 + h / 2, y2 + h / 2
        self._arrow(slide, 3.9, mid1, 4.5, mid1)
        self._arrow(slide, 8.1, mid1, 8.7, mid1)
        self._arrow(slide, 3.9, mid2, 4.5, mid2)
        self._arrow(slide, 8.1, mid2, 8.7, mid2)
        self._arrow(slide, 10.3, mid2, 11.1, mid2)
        self._arrow(slide, 11.9, y2, 11.9, y1 + h)          # the gain goes into the update
        self._arrow(slide, 6.3, y1 + h, 6.3, y2, dashed=True)  # filter quantities become features
        self._arrow(slide, 2.25, y1 + h, 2.25, y2, dashed=True)
        k0 = self.text(item.get("k0"))
        if k0:
            self._textbox(slide, 10.25, y2 - 0.55, 1.9, 0.45, [k0], 14, "navy", bold=True,
                          align=PP_ALIGN.CENTER, name="K0", space_after=0)
        notes = item.get("notes_row", [])
        if notes:
            gap = 0.35
            width = (WIDTH - 2 * MARGIN - gap * (len(notes) - 1)) / len(notes)
            top, height = 5.15, 1.45
            for index, note in enumerate(notes):
                x = MARGIN + index * (width + gap)
                self._panel(slide, x, top, width, height, f"Note {index + 1}")
                self._textbox(slide, x + 0.2, top + 0.15, width - 0.4, height - 0.3,
                              [self.text(note)], 15, name=f"Note {index + 1} text", accent="navy",
                              anchor=MSO_ANCHOR.MIDDLE)

    # -- building blocks -----------------------------------------------------------------

    def _panel(self, slide, x: float, y: float, w: float, h: float, name: str):
        shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y),
                                       Inches(w), Inches(h))
        shape.name = name
        shape.adjustments[0] = min(0.06, 0.25 / max(min(w, h), 0.1))
        shape.fill.solid()
        shape.fill.fore_color.rgb = rgb("tint")
        shape.line.fill.background()
        shape.shadow.inherit = False
        return shape

    def _arrow(self, slide, x1: float, y1: float, x2: float, y2: float, dashed: bool = False):
        line = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1),
                                          Inches(x2), Inches(y2))
        line.line.color.rgb = rgb("muted")
        line.line.width = Pt(2)
        if dashed:
            line.line.dash_style = MSO_LINE_DASH_STYLE.DASH
        ln = line.line._get_or_add_ln()
        tail = etree.SubElement(ln, qn("a:tailEnd"))
        tail.set("type", "triangle")
        tail.set("w", "med")
        tail.set("len", "med")
        return line

    def _picture(self, slide, path: str, x: float, y: float, w: float, h: float,
                 crop: Mapping[str, Any] | None = None):
        file = self.root / path
        if not file.is_file():
            raise ReportError(f"picture not found: {path}")
        source: Any = str(file)
        with Image.open(file) as image:
            if crop:
                unknown = set(crop) - {"left", "top", "right", "bottom"}
                if unknown:
                    raise ReportError(f"{path}: unknown crop sides {sorted(unknown)}")
                box = (int(crop.get("left", 0)), int(crop.get("top", 0)),
                       image.width - int(crop.get("right", 0)), image.height - int(crop.get("bottom", 0)))
                if box[0] >= box[2] or box[1] >= box[3]:
                    raise ReportError(f"{path}: the crop leaves nothing of the picture")
                image = image.crop(box)
                source = io.BytesIO()
                image.save(source, format="PNG")
                source.seek(0)
            ratio = image.width / image.height
        pw, ph = (w, w / ratio) if w / ratio <= h else (h * ratio, h)
        px, py = x + (w - pw) / 2, y
        picture = slide.shapes.add_picture(source, Inches(px), Inches(py), Inches(pw), Inches(ph))
        picture.name = Path(path).stem
        return px, py, pw, ph

    def _column(self, slide, blocks: Sequence[Mapping[str, Any]], x: float, y: float, w: float,
                h: float) -> None:
        """Stack the blocks of a content column from the top; points take what is left."""
        top, bottom = y, y + h
        for index, block in enumerate(blocks):
            if "lead" in block:
                text = self.text(block["lead"])
                height = text_height([text], w - 0.08, 20, 0) + 0.1
                self._textbox(slide, x, top, w, height, [text], 20, "navy", bold=True,
                              name="Lead", space_after=0)
                top += height + 0.2
            elif "callouts" in block:
                for number, callout in enumerate(block["callouts"]):
                    label = self.text(callout["label"])
                    label_height = text_height([label], w - 0.5, 15, 0)
                    height = 0.95 + label_height
                    self._panel(slide, x, top, w, height, f"Callout {number + 1}")
                    self._textbox(slide, x + 0.22, top + 0.1, w - 0.44, 0.75,
                                  [self.text(callout["value"])], 32, "accent", bold=True,
                                  name=f"Callout {number + 1} value", space_after=0)
                    self._textbox(slide, x + 0.22, top + 0.82, w - 0.44, label_height + 0.05,
                                  [label], 15, name=f"Callout {number + 1} label", space_after=0)
                    top += height + 0.2
            elif "table" in block:
                rows = block["table"]["rows"]
                height = 0.42 * (len(rows) + 1)
                self._table(slide, block["table"], x, top, w, height)
                top += height + 0.3
            elif "points" in block:
                points = [self.text(point) for point in block["points"]]
                reserve = sum(self._block_height(b, w) for b in blocks[index + 1:])
                self._textbox(slide, x, top, w, bottom - top - reserve, points,
                              float(block.get("size", 17)), bullets=True, name="Points",
                              accent="navy", space_after=8)
                top = bottom - reserve
            elif "note" in block:
                note = self.text(block["note"])
                self._textbox(slide, x, max(top, bottom - 0.6), w, 0.6, [note], 12, "muted",
                              name="Note", space_after=0)
                top = bottom
            else:
                raise ReportError(f"unknown column block {dict(block)}")
            if top > bottom + 0.05:
                self.warnings.append(f"slide {len(self.prs.slides)}: the column overflows by "
                                     f"{top - bottom:.2f} in")

    def _number_text(self, value: float, number_format: str) -> str:
        text = f"{value:,.{_decimals(number_format)}f}".replace("-", "−")
        return decimal_comma(text) if self.language == "tr" else text

    def _block_height(self, block: Mapping[str, Any], w: float) -> float:
        """The height a block after the points will take, with its gap."""
        if "lead" in block:
            return text_height([self.text(block["lead"])], w - 0.08, 20, 0) + 0.3
        if "callouts" in block:
            return sum(1.15 + text_height([self.text(c["label"])], w - 0.5, 15, 0)
                       for c in block["callouts"])
        if "table" in block:
            return 0.42 * (len(block["table"]["rows"]) + 1) + 0.3
        if "note" in block:
            return 0.6
        return 0.0

    def _table(self, slide, spec: Mapping[str, Any], x: float, y: float, w: float, h: float) -> None:
        header = [self.text(cell) for cell in spec["columns"]]
        rows = [[self.text(cell) for cell in row["cells"]] for row in spec["rows"]]
        size = float(spec.get("size", 15))
        shape = slide.shapes.add_table(len(rows) + 1, len(header), Inches(x), Inches(y),
                                       Inches(w), Inches(h))
        shape.name = "Table"
        table = shape.table
        tbl_pr = shape._element.graphic.graphicData.tbl.tblPr
        style = tbl_pr.find(qn("a:tableStyleId"))
        if style is not None:
            style.text = "{5940675A-B579-460E-94D1-54222C63F5DA}"   # "No Style, Table Grid"
        first = float(spec.get("first_width", w * 0.34))
        table.columns[0].width = Inches(first)
        for index in range(1, len(header)):
            table.columns[index].width = Inches((w - first) / (len(header) - 1))
        best = self._best_cells(spec, rows)
        numeric = {c for c in range(1, len(header))
                   if sum(bool(_NUMERIC.fullmatch(row[c])) for row in rows) * 2 > len(rows)}
        for r, values in enumerate([header] + rows):
            row_spec = spec["rows"][r - 1] if r else {}
            table.rows[r].height = Inches(h / (len(rows) + 1))
            for c, value in enumerate(values):
                cell = table.cell(r, c)
                cell.margin_left = cell.margin_right = Inches(0.08)
                cell.margin_top = cell.margin_bottom = Inches(0.03)
                cell.vertical_anchor = MSO_ANCHOR.MIDDLE
                cell.fill.solid()
                if r == 0:
                    cell.fill.fore_color.rgb = rgb("navy")
                elif row_spec.get("highlight"):
                    cell.fill.fore_color.rgb = rgb("FBE3D6")
                else:
                    cell.fill.fore_color.rgb = rgb("white" if r % 2 else "tint")
                frame = cell.text_frame
                frame.word_wrap = True
                paragraph = frame.paragraphs[0]
                paragraph.alignment = PP_ALIGN.RIGHT if c in numeric else PP_ALIGN.LEFT
                strong = (r, c) in best
                self._runs(paragraph, value, size, "white" if r == 0 else ("accent" if strong else "ink"),
                           bold=r == 0 or strong or bool(row_spec.get("bold")))

    def _best_cells(self, spec: Mapping[str, Any], rows: list[list[str]]) -> set[tuple[int, int]]:
        """With `best: row`, the lowest number of each row among the columns `best_columns`."""
        if spec.get("best") != "row":
            return set()
        columns = spec.get("best_columns") or list(range(1, len(spec["columns"])))
        cells = set()
        for r, values in enumerate(rows, start=1):
            numbers = {c: parse_number(values[c], self.language == "tr") for c in columns}
            numbers = {c: v for c, v in numbers.items() if v is not None}
            if numbers:
                low = min(numbers.values())
                cells |= {(r, c) for c, v in numbers.items() if v == low}
        return cells

    def _chart(self, slide, spec: Mapping[str, Any], x: float, y: float, w: float, h: float) -> None:
        kind = spec.get("type", "bar")
        data = CategoryChartData(number_format=spec.get("format", "0.0"))
        data.categories = [self.text(category) for category in spec["categories"]]
        series_specs = spec["series"]
        data_values = [[self._fill_number(str(value)) for value in series["values"]]
                       for series in series_specs]
        for series, values in zip(series_specs, data_values):
            data.add_series(self.text(series["name"]), values)
        chart_type = {"bar": XL_CHART_TYPE.COLUMN_CLUSTERED,
                      "line": XL_CHART_TYPE.LINE_MARKERS}[kind]
        frame = slide.shapes.add_chart(chart_type, Inches(x), Inches(y), Inches(w), Inches(h), data)
        frame.name = "Chart"
        chart = frame.chart
        chart.font.name = FONT
        chart.font.size = Pt(14)
        chart.font.color.rgb = rgb("ink")
        chart.has_title = False
        chart.has_legend = len(series_specs) > 1
        if chart.has_legend:
            chart.legend.position = XL_LEGEND_POSITION.BOTTOM
            chart.legend.include_in_layout = False
            chart.legend.font.size = Pt(14)
        plot = chart.plots[0]
        value_axis = chart.value_axis
        value_axis.has_major_gridlines = True
        value_axis.major_gridlines.format.line.color.rgb = rgb("line")
        value_axis.major_gridlines.format.line.width = Pt(0.75)
        value_axis.format.line.fill.background()
        value_axis.tick_labels.font.size = Pt(13)
        value_axis.tick_labels.number_format = "0"
        value_axis.tick_labels.number_format_is_linked = False
        value_axis.tick_labels.font.color.rgb = rgb("muted")
        if "y_min" in spec:
            value_axis.minimum_scale = float(spec["y_min"])
        if "y_max" in spec:
            value_axis.maximum_scale = float(spec["y_max"])
        axis_title = self.text(spec.get("axis_title"))
        if axis_title:
            value_axis.has_title = True
            value_axis.axis_title.text_frame.text = axis_title
            font = value_axis.axis_title.text_frame.paragraphs[0].runs[0].font
            font.size, font.bold, font.name = Pt(14), False, FONT
            font.color.rgb = rgb("muted")
        category_axis = chart.category_axis
        category_axis.tick_labels.font.size = Pt(14)
        category_axis.format.line.color.rgb = rgb("line")
        category_axis.has_major_gridlines = False
        category_title = self.text(spec.get("category_title"))
        if category_title:
            category_axis.has_title = True
            category_axis.axis_title.text_frame.text = category_title
            font = category_axis.axis_title.text_frame.paragraphs[0].runs[0].font
            font.size, font.bold, font.name = Pt(14), False, FONT
            font.color.rgb = rgb("muted")
        if kind == "bar":
            plot.gap_width = int(spec.get("gap_width", 55))
            plot.overlap = 0
            for series, series_spec, values in zip(plot.series, series_specs, data_values):
                if not spec.get("labels", True):
                    break
                for index, value in enumerate(values):     # fixed text: the deck's number style
                    label = series.points[index].data_label
                    label.position = XL_LABEL_POSITION.OUTSIDE_END
                    frame = label.text_frame
                    frame.text = self._number_text(value, spec.get("format", "0.0"))
                    font = frame.paragraphs[0].runs[0].font
                    font.size = Pt(float(spec.get("label_size", 14)))
                    font.name = FONT
                    font.color.rgb = rgb("ink")
            for series, series_spec in zip(plot.series, series_specs):
                colors = series_spec.get("colors")
                if colors:
                    for index, color in enumerate(colors):
                        point = series.points[index]
                        point.format.fill.solid()
                        point.format.fill.fore_color.rgb = rgb(color)
                else:
                    series.format.fill.solid()
                    series.format.fill.fore_color.rgb = rgb(series_spec.get("color", "accent"))
        else:
            for series, series_spec in zip(plot.series, series_specs):
                color = rgb(series_spec.get("color", "accent"))
                series.smooth = False
                series.format.line.color.rgb = color
                series.format.line.width = Pt(float(series_spec.get("width", 2.5)))
                if series_spec.get("dashed"):
                    series.format.line.dash_style = MSO_LINE_DASH_STYLE.DASH
                series.marker.style = XL_MARKER_STYLE.NONE if series_spec.get("dashed") else XL_MARKER_STYLE.CIRCLE
                series.marker.size = 8
                series.marker.format.fill.solid()
                series.marker.format.fill.fore_color.rgb = color
                series.marker.format.line.color.rgb = rgb("white")


def _decimals(number_format: str) -> int:
    return len(number_format.split(".", 1)[1]) if "." in number_format else 0


def _bullet(paragraph, size: float) -> None:
    """Give a paragraph a round bullet with a hanging indent."""
    p_pr = paragraph._p.get_or_add_pPr()
    indent = int(Emu(Inches(0.26 * size / 16)))
    p_pr.set("marL", str(indent))
    p_pr.set("indent", str(-indent))
    for tag in ("a:buNone", "a:buAutoNum", "a:buChar", "a:buFont", "a:buClr"):
        for old in p_pr.findall(qn(tag)):
            p_pr.remove(old)
    color = etree.SubElement(p_pr, qn("a:buClr"))
    etree.SubElement(color, qn("a:srgbClr")).set("val", COLORS["accent"])
    etree.SubElement(p_pr, qn("a:buFont")).set("typeface", "Arial")
    etree.SubElement(p_pr, qn("a:buChar")).set("char", "•")


def text_height(paragraphs: Sequence[str], width: float, size: float, space_after: float) -> float:
    """A rough height (inches) of the paragraphs in Calibri; used to warn about overflow."""
    per_line = max(int(width * 72 / (size * 0.47)), 1)
    lines = sum(max(math.ceil(len(_BOLD.sub(r"\1", text)) / per_line), 1) for text in paragraphs)
    return lines * size * 1.2 / 72 + max(len(paragraphs) - 1, 0) * space_after / 72


def parse_number(text: str, decimal_comma: bool = False) -> float | None:
    """The first number in a table cell ("1,226.0 m", or "1.226,0 m" with `decimal_comma`)."""
    match = re.search(r"[−-]?\d[\d.,]*", text)
    if not match:
        return None
    value = match.group(0).replace("−", "-").rstrip(".,")
    value = value.replace(".", "").replace(",", ".") if decimal_comma else value.replace(",", "")
    try:
        return float(value)
    except ValueError:
        return None
