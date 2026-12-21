"""Build the final report (Phase 8): fill its numbers from the run records, render the PDF.

    .venv\\Scripts\\python scripts/build_report.py                # every document of the config
    .venv\\Scripts\\python scripts/build_report.py --no-pdf       # only the filled HTML

The source HTML holds placeholders such as {{rmse final_v2 test_a "IMM, CV + CT (7 modes)"
overall}} (kalman_tracking.report.template lists them). Every one is filled from a result
file; an unknown run, set, method or path stops the build. Writes the filled page
(docs/rapor/build/, not committed), the PDF and a list of every filled number with its
placeholder (numbers.csv), which the final check compares with the run records.
"""

import argparse
import csv
import sys
from pathlib import Path

from kalman_tracking.experiments.config import ConfigError, load_yaml, require
from kalman_tracking.report import Filler, ReportError, Sources, tie_units
from kalman_tracking.report.pdf import missing_files, print_pdf, render_pdf, with_base

REPO_ROOT = Path(__file__).resolve().parents[1]


def build(name: str, document: dict, config: dict, pdf: bool, browser: str | None) -> None:
    sources = Sources(REPO_ROOT, require(config, "runs"))
    filler = Filler(sources, config.get("tables"), comma=bool(document.get("decimal_comma", False)),
                    words=document.get("verdict_words"))
    source = REPO_ROOT / require(document, "source", f"document '{name}'")
    filled = tie_units(filler.fill(source.read_text(encoding="utf-8")))
    missing = missing_files(filled, REPO_ROOT)
    if missing:
        raise ReportError(f"{name}: files not found: {', '.join(missing)}")
    page = REPO_ROOT / require(document, "html", f"document '{name}'")
    page.parent.mkdir(parents=True, exist_ok=True)
    page.write_text(with_base(filled, REPO_ROOT), encoding="utf-8")
    numbers = REPO_ROOT / require(document, "numbers", f"document '{name}'")
    with open(numbers, "w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["placeholder", "value"])
        writer.writerows((record.placeholder, record.value) for record in filler.records)
    print(f"{name}: {len(filler.records)} numbers filled; wrote {page.relative_to(REPO_ROOT)} "
          f"and {numbers.relative_to(REPO_ROOT)}")
    if pdf:
        target = REPO_ROOT / require(document, "pdf", f"document '{name}'")
        if browser:
            render_pdf(page, target, Path(browser))
            used = Path(browser)
        else:
            used = print_pdf(page, target, require(config, "browsers"))
        print(f"{name}: wrote {target.relative_to(REPO_ROOT)} ({target.stat().st_size:,} bytes; {used.name})")


def main() -> int:
    sys.stdout.reconfigure(errors="replace")
    parser = argparse.ArgumentParser(description="Build the final report.")
    parser.add_argument("--config", default="configs/report.yaml")
    parser.add_argument("--document", action="append", help="only these documents (default: all)")
    parser.add_argument("--no-pdf", action="store_true", help="write the filled HTML only")
    parser.add_argument("--browser", help="path of a Chromium browser (default: the config's list)")
    args = parser.parse_args()
    try:
        config = load_yaml(REPO_ROOT / args.config)
        documents = require(config, "documents")
        for name in args.document or list(documents):
            if name not in documents:
                raise ConfigError(f"no document '{name}' in {args.config}")
            build(name, documents[name], config, not args.no_pdf, args.browser)
    except (ConfigError, ReportError) as error:
        parser.error(str(error))
    return 0


if __name__ == "__main__":
    sys.exit(main())
