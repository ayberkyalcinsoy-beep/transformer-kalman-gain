"""Build the final presentation (Phase 8): one PowerPoint deck per language, and for each deck
a speaker script (PDF) with the picture of every slide and what to say on it.

    .venv\\Scripts\\python scripts/build_slides.py                 # every deck of the config
    .venv\\Scripts\\python scripts/build_slides.py --deck tr       # only the Turkish one
    .venv\\Scripts\\python scripts/build_slides.py --no-narration  # the decks only

The slides (docs/sunum/final/slides.yaml) hold their text in English and Turkish and the same
placeholders as the report; they are filled from the run records named in the `runs` of
configs/report.yaml. The Turkish deck writes numbers with a decimal comma. Each deck also
writes the list of its filled numbers with their placeholders, for the final check.

The speaker script is made from the speaker notes. Its slide pictures are exported by
PowerPoint (scripts/export_slide_images.ps1, Windows); without PowerPoint, --no-images builds
the script without them. The PDF is printed by the same browser as the report.
"""

import argparse
import csv
import subprocess
import sys
from pathlib import Path

from kalman_tracking.experiments.config import ConfigError, load_yaml, require
from kalman_tracking.report import Filler, ReportError, Sources, tie_units
from kalman_tracking.report.narration import narration_html
from kalman_tracking.report.pdf import missing_files, print_pdf, render_pdf, with_base
from kalman_tracking.report.slides import Deck

REPO_ROOT = Path(__file__).resolve().parents[1]


def export_images(pptx: Path, folder: Path, count: int) -> dict[int, str]:
    """Export the slides of a deck as PNG through PowerPoint; their paths from the repo root."""
    script = REPO_ROOT / "scripts" / "export_slide_images.ps1"
    command = ["powershell", "-NoProfile", "-NonInteractive", "-File", str(script),
               "-Pptx", str(pptx), "-OutDir", str(folder)]
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=600)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise ReportError(f"exporting the slide pictures failed ({error}); use --no-images") from error
    pictures = sorted(folder.glob("slide*.png"))
    if result.returncode != 0 or len(pictures) != count:
        raise ReportError(f"PowerPoint exported {len(pictures)} of {count} slide pictures "
                          f"(exit {result.returncode}): {result.stderr[-1500:]} -- use --no-images")
    return {int(path.stem[len("slide"):]): path.relative_to(REPO_ROOT).as_posix() for path in pictures}


def build_narration(language: str, spec: dict, builder: Deck, slides: dict, pptx: Path,
                    config: dict, images: bool, browser: str | None) -> None:
    labels = slides.get("narration") or {}
    texts = {key: builder.text(value) for key, value in labels.items()}
    try:
        pace = float(texts.pop("words_per_minute"))
    except (KeyError, ValueError) as error:
        raise ReportError("the slide file's narration needs a number 'words_per_minute'") from error
    pictures = {}
    if images:
        pictures = export_images(pptx, REPO_ROOT / require(spec, "images", f"narration '{language}'"),
                                 len(builder.outline))
    title_slide = next((item for item in slides["slides"] if item.get("kind") == "title"), {})
    lines = [builder.text(line) for line in title_slide.get("lines", [])]
    page = narration_html(builder.outline, texts, pace, language, builder.text(slides.get("title")),
                          lines, pictures)
    missing = missing_files(page, REPO_ROOT)
    if missing:
        raise ReportError(f"narration '{language}': files not found: {', '.join(missing)}")
    target = REPO_ROOT / require(spec, "html", f"narration '{language}'")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(with_base(page, REPO_ROOT), encoding="utf-8")
    pdf = REPO_ROOT / require(spec, "pdf", f"narration '{language}'")
    if browser:
        render_pdf(target, pdf, Path(browser))
        used = Path(browser)
    else:
        used = print_pdf(target, pdf, require(config, "browsers"))
    print(f"{language}: wrote the speaker script {pdf.relative_to(REPO_ROOT)} "
          f"({pdf.stat().st_size:,} bytes{', no pictures' if not images else ''}; {used.name})")


def build(language: str, deck: dict, slides: dict, config: dict, narration: bool = True,
          images: bool = True, browser: str | None = None) -> None:
    sources = Sources(REPO_ROOT, require(config, "runs"))
    text_filler = Filler(sources, config.get("tables"), comma=bool(deck.get("decimal_comma", False)))
    number_filler = Filler(sources, config.get("tables"))

    def fill_text(text: str) -> str:
        return tie_units(text_filler.fill(text, escape=False))

    def fill_number(text: str) -> float:
        value = number_filler.fill(text, escape=False)
        try:
            return float(value.replace(",", "").replace("−", "-"))
        except ValueError as error:
            raise ReportError(f"a chart value is not a number: {text} gave {value!r}") from error

    builder = Deck(slides, language, REPO_ROOT, fill_text, fill_number)
    presentation = builder.build()
    target = REPO_ROOT / require(deck, "pptx", f"deck '{language}'")
    target.parent.mkdir(parents=True, exist_ok=True)
    presentation.save(target)
    numbers = REPO_ROOT / require(deck, "numbers", f"deck '{language}'")
    records = text_filler.records + number_filler.records
    with open(numbers, "w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["placeholder", "value"])
        writer.writerows((record.placeholder, record.value) for record in records)
    print(f"{language}: {len(presentation.slides)} slides, {len(records)} numbers filled; "
          f"wrote {target.relative_to(REPO_ROOT)} and {numbers.relative_to(REPO_ROOT)}")
    for warning in builder.warnings:
        print(f"{language}: warning: {warning}")
    if narration and deck.get("narration"):
        build_narration(language, deck["narration"], builder, slides, target, config, images, browser)


def main() -> int:
    sys.stdout.reconfigure(errors="replace")
    parser = argparse.ArgumentParser(description="Build the final presentation.")
    parser.add_argument("--config", default="configs/report.yaml")
    parser.add_argument("--deck", action="append", help="only these languages (default: all)")
    parser.add_argument("--no-narration", action="store_true", help="build the decks only")
    parser.add_argument("--no-images", action="store_true",
                        help="speaker script without slide pictures (no PowerPoint needed)")
    parser.add_argument("--browser", help="path of a Chromium browser (default: the config's list)")
    args = parser.parse_args()
    try:
        config = load_yaml(REPO_ROOT / args.config)
        section = require(config, "slides")
        slides = load_yaml(REPO_ROOT / require(section, "source", "slides"))
        decks = require(section, "decks", "slides")
        for language in args.deck or list(decks):
            if language not in decks:
                raise ConfigError(f"no deck '{language}' in {args.config}")
            build(language, decks[language], slides, config, not args.no_narration,
                  not args.no_images, args.browser)
    except (ConfigError, ReportError) as error:
        parser.error(str(error))
    return 0


if __name__ == "__main__":
    sys.exit(main())
