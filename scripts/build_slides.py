"""Build the final presentation (Phase 8): one PowerPoint deck per language.

    .venv\\Scripts\\python scripts/build_slides.py                 # every deck of the config
    .venv\\Scripts\\python scripts/build_slides.py --deck tr       # only the Turkish one

The slides (docs/sunum/final/slides.yaml) hold their text in English and Turkish and the same
placeholders as the report; they are filled from the run records named in the `runs` of
configs/report.yaml. The Turkish deck writes numbers with a decimal comma. Each deck also
writes the list of its filled numbers with their placeholders, for the final check.
"""

import argparse
import csv
import sys
from pathlib import Path

from kalman_tracking.experiments.config import ConfigError, load_yaml, require
from kalman_tracking.report import Filler, ReportError, Sources, tie_units
from kalman_tracking.report.slides import Deck

REPO_ROOT = Path(__file__).resolve().parents[1]


def build(language: str, deck: dict, slides: dict, config: dict) -> None:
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


def main() -> int:
    sys.stdout.reconfigure(errors="replace")
    parser = argparse.ArgumentParser(description="Build the final presentation.")
    parser.add_argument("--config", default="configs/report.yaml")
    parser.add_argument("--deck", action="append", help="only these languages (default: all)")
    args = parser.parse_args()
    try:
        config = load_yaml(REPO_ROOT / args.config)
        section = require(config, "slides")
        slides = load_yaml(REPO_ROOT / require(section, "source", "slides"))
        decks = require(section, "decks", "slides")
        for language in args.deck or list(decks):
            if language not in decks:
                raise ConfigError(f"no deck '{language}' in {args.config}")
            build(language, decks[language], slides, config)
    except (ConfigError, ReportError) as error:
        parser.error(str(error))
    return 0


if __name__ == "__main__":
    sys.exit(main())
