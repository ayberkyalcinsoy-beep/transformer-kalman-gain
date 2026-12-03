"""Run records: every experiment run writes its own folder and one line in the results log.

A run folder results/runs/<date>_<name>/ holds the configuration that was used, the metrics
with the git commit of the code, the tables and the figures (PLAN.md, "Deney düzeni").
"""

import json
from collections.abc import Mapping
from datetime import date
from pathlib import Path
from typing import Any

import numpy as np
import yaml

LOG_HEADER = """# Results log

One line per experiment run: what was tried and what came out. The run folder holds the
configuration, the metrics with the git commit of the code, the tables and the figures.

| Date | Run | What was tried | Result |
|---|---|---|---|
"""


def new_run_directory(results_dir: str | Path, name: str, day: date) -> Path:
    """Create results_dir/<day>_<name>/, or <day>_<name>_2/, ... if it already exists."""
    if not name or any(character in name for character in '/\\:*?"<>| '):
        raise ValueError(f"a run name must be a plain word, got {name!r}")
    results_dir = Path(results_dir)
    base = f"{day.isoformat()}_{name}"
    candidate = results_dir / base
    number = 2
    while candidate.exists():
        candidate = results_dir / f"{base}_{number}"
        number += 1
    candidate.mkdir(parents=True)
    return candidate


def to_jsonable(value: Any) -> Any:
    """Plain Python values for JSON: arrays become lists and infinite or NaN floats None."""
    if isinstance(value, Mapping):
        return {str(key): to_jsonable(item) for key, item in value.items()}
    if isinstance(value, list | tuple):
        return [to_jsonable(item) for item in value]
    if isinstance(value, np.ndarray):
        return to_jsonable(value.tolist())
    if isinstance(value, np.generic):
        return to_jsonable(value.item())
    if isinstance(value, float) and not np.isfinite(value):
        return None
    return value


def write_json(path: str | Path, content: Mapping[str, Any]) -> Path:
    """Write `content` as indented JSON; non-finite numbers are written as null."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as stream:
        json.dump(to_jsonable(content), stream, indent=2, allow_nan=False)
        stream.write("\n")
    return path


def write_yaml(path: str | Path, content: Mapping[str, Any]) -> Path:
    """Write `content` as YAML, keeping the order of the keys."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as stream:
        yaml.safe_dump(
            to_jsonable(content), stream, sort_keys=False, allow_unicode=True, width=100
        )
    return path


def commit_note(origin: Mapping[str, Any]) -> str:
    """The git commit of a run (from `provenance`), marked if the code had uncommitted changes."""
    dirty = " (uncommitted changes)" if origin["git_dirty"] else ""
    return f"{origin['git_commit']}{dirty}"


def append_log(
    log_path: str | Path, day: date, run: str, what: str, result: str
) -> Path:
    """Add one line to the results log, creating the log with its header if needed."""
    log_path = Path(log_path)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    if not log_path.exists():
        log_path.write_text(LOG_HEADER, encoding="utf-8", newline="\n")
    cells = [day.isoformat(), run, what, result]
    line = "| " + " | ".join(cell.replace("|", "/").replace("\n", " ") for cell in cells) + " |\n"
    with open(log_path, "a", encoding="utf-8", newline="\n") as stream:
        stream.write(line)
    return log_path
