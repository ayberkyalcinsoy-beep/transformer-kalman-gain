"""Where the numbers of the report come from, and how they are written."""

import csv
import json
import math
import re
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import yaml

MINUS = "−"  # the typographic minus sign
_SELECTOR = re.compile(r"^\[(.+)\]$")
_REDUCERS = ("mean", "min", "max", "pct", "abs", "count>")


class ReportError(ValueError):
    """Raised when a placeholder names a source, a path or a value that does not exist."""


class Sources:
    """The result files a report reads. A source is either the alias of a run (its
    metrics.json) or a JSON, YAML or CSV file given relative to the repository root. A CSV
    table is read by columns: {header: [values]}, numbers as floats."""

    def __init__(self, root: Path, runs: Mapping[str, str]) -> None:
        self.root = Path(root)
        self.runs = dict(runs)
        self._cache: dict[str, Any] = {}

    def path(self, source: str) -> Path:
        if source in self.runs:
            return self.root / self.runs[source] / "metrics.json"
        if source.endswith((".json", ".yaml", ".yml", ".csv")):
            return self.root / source
        raise ReportError(f"unknown source '{source}': neither a run alias nor a .json/.yaml/.csv file")

    def load(self, source: str) -> Any:
        if source not in self._cache:
            path = self.path(source)
            if not path.is_file():
                raise ReportError(f"source '{source}': {path} does not exist")
            with open(path, encoding="utf-8", newline="") as stream:
                if path.suffix == ".json":
                    self._cache[source] = json.load(stream)
                elif path.suffix == ".csv":
                    self._cache[source] = _columns(csv.DictReader(stream))
                else:
                    self._cache[source] = yaml.safe_load(stream)
        return self._cache[source]

    def set_record(self, run: str, set_name: str) -> Mapping[str, Any]:
        """The record of one set in an evaluation run."""
        sets = self.load(run).get("sets", {})
        if set_name not in sets:
            raise ReportError(f"run '{run}' has no set '{set_name}' (it has {', '.join(sets)})")
        return sets[set_name]


def _number(text: str) -> float | str:
    try:
        return float(text)
    except ValueError:
        return text


def _columns(reader: csv.DictReader) -> dict[str, list[float | str]]:
    columns: dict[str, list[float | str]] = {name: [] for name in reader.fieldnames or []}
    for row in reader:
        for name in columns:
            columns[name].append(_number(row[name]))
    return columns


def _split_path(path: str) -> list[str]:
    """Split at '/' except inside a [selector], whose values may hold any character."""
    parts, depth, current = [], 0, ""
    for char in path:
        if char == "[":
            depth += 1
        elif char == "]":
            depth -= 1
        if char == "/" and depth == 0:
            parts.append(current)
            current = ""
        else:
            current += char
    parts.append(current)
    return [part for part in parts if part != ""]


def lookup(data: Any, path: str, where: str = "") -> Any:
    """Follow a '/'-separated path: mapping keys, list indices, or a selector
    ``[key=value,key=value]`` that picks the one list item whose fields match."""
    current = data
    for part in _split_path(path):
        selector = _SELECTOR.match(part)
        if selector:
            if not isinstance(current, Sequence) or isinstance(current, str):
                raise ReportError(f"{where}{path}: '{part}' selects from a list, found {type(current).__name__}")
            wanted = dict(item.split("=", 1) for item in selector.group(1).split(","))
            found = [item for item in current if isinstance(item, Mapping)
                     and all(str(item.get(key)) == value for key, value in wanted.items())]
            if len(found) != 1:
                raise ReportError(f"{where}{path}: '{part}' matches {len(found)} items, not one")
            current = found[0]
        elif isinstance(current, Mapping):
            if part not in current:
                raise ReportError(f"{where}{path}: no key '{part}'")
            current = current[part]
        elif isinstance(current, Sequence) and not isinstance(current, str) and part.lstrip("-").isdigit():
            index = int(part)
            if not -len(current) <= index < len(current):
                raise ReportError(f"{where}{path}: index {index} is out of range")
            current = current[index]
        else:
            raise ReportError(f"{where}{path}: cannot follow '{part}' into a {type(current).__name__}")
    return current


def reduce(value: Any, reducer: str) -> Any:
    """Apply a reducer: mean, min or max of a list, the count of its items above a
    threshold ('count>1000'), pct (times 100) or abs."""
    if reducer.startswith("count>"):
        try:
            threshold = float(reducer[len("count>"):])
        except ValueError as error:
            raise ReportError(f"'{reducer}' needs a number after 'count>'") from error
        if not isinstance(value, Sequence) or isinstance(value, str):
            raise ReportError(f"'{reducer}' needs a list, got {value!r}")
        return sum(1 for item in value if float(item) > threshold)
    if reducer not in _REDUCERS:
        raise ReportError(f"unknown reducer '{reducer}' (known: {', '.join(_REDUCERS)})")
    if reducer in ("mean", "min", "max"):
        if not isinstance(value, Sequence) or isinstance(value, str) or not value:
            raise ReportError(f"'{reducer}' needs a non-empty list, got {value!r}")
        numbers = [float(item) for item in value]
        return {"mean": sum(numbers) / len(numbers), "min": min(numbers), "max": max(numbers)}[reducer]
    if reducer == "pct":
        return 100.0 * float(value)
    return abs(float(value))


def format_number(value: Any, spec: str = "") -> str:
    """Write a value with a Python format spec (an optional 'reducer:' first, e.g.
    'mean:.1f'); a minus sign is the typographic one. Non-numbers are written as they are."""
    if ":" in spec:
        reducer, spec = spec.split(":", 1)
        value = reduce(value, reducer)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        if spec:
            raise ReportError(f"format '{spec}' given for a non-number {value!r}")
        return str(value)
    if isinstance(value, float) and not math.isfinite(value):
        raise ReportError(f"the value {value!r} is not finite")
    try:
        text = format(value, spec)
    except ValueError as error:
        raise ReportError(f"format '{spec}' does not fit {value!r}: {error}") from error
    if text.lstrip("+-").strip("0.,%") == "" and text.startswith("-"):
        text = text[1:]  # no "-0.0"
    return text.replace("-", MINUS)
