"""Rendering the filled HTML to PDF with a Chromium browser (Edge or Chrome) in headless
mode. No package is needed: the browser prints the page as it would to a PDF printer; the
page size, margins and page numbers come from the CSS (@page)."""

import re
import subprocess
import tempfile
from collections.abc import Sequence
from pathlib import Path

from kalman_tracking.report.values import ReportError

_SOURCES = re.compile(r"""\b(?:src|href)\s*=\s*["']([^"'#:]+)["']""")


def missing_files(text: str, root: Path) -> list[str]:
    """The relative src/href paths of the page that do not exist under `root` (the page
    gets <base href> at the root, so paths are written from the repository root)."""
    return sorted({path for path in _SOURCES.findall(text) if not (root / path).exists()})


def with_base(text: str, root: Path) -> str:
    """Point relative paths at the repository root."""
    base = f'<base href="{root.resolve().as_uri()}/">'
    if "<head>" not in text:
        raise ReportError("the page has no <head>")
    return text.replace("<head>", "<head>\n" + base, 1)


def render_pdf(page: Path, pdf: Path, browser: Path, timeout_s: float = 180.0) -> None:
    """Print `page` to `pdf`. Fails if the browser fails or writes nothing."""
    pdf.parent.mkdir(parents=True, exist_ok=True)
    if pdf.exists():
        pdf.unlink()
    with tempfile.TemporaryDirectory() as profile:
        command = [
            str(browser), "--headless=new", "--disable-gpu", "--no-first-run",
            "--no-default-browser-check", "--disable-extensions", "--no-pdf-header-footer",
            "--allow-file-access-from-files", f"--user-data-dir={profile}",
            "--virtual-time-budget=10000", f"--print-to-pdf={pdf.resolve()}",
            page.resolve().as_uri(),
        ]
        result = subprocess.run(command, capture_output=True, text=True, timeout=timeout_s)
    if not pdf.is_file() or pdf.stat().st_size == 0:
        raise ReportError(f"the browser wrote no PDF (exit {result.returncode}): {result.stderr[-2000:]}")


def print_pdf(page: Path, pdf: Path, browsers: Sequence[str]) -> Path:
    """Print `page` with the first browser of the list that exists and writes the PDF, and
    return that browser. A browser can fail for a while, e.g. Edge while an update waits to
    be installed; the next one in the list is tried then."""
    errors = []
    for candidate in browsers:
        path = Path(candidate)
        if not path.is_file():
            continue
        try:
            render_pdf(page, pdf, path)
            return path
        except ReportError as error:
            errors.append(f"{path.name}: {error}")
    if not errors:
        raise ReportError("no browser found; looked for: " + ", ".join(browsers))
    raise ReportError("no browser printed the PDF: " + "; ".join(errors))
