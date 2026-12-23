"""Filling the placeholders of the report from the result files.

A placeholder is ``{{function arguments...}}``; arguments are split like a shell command, so
names with spaces or commas go in double quotes. The functions:

    rmse RUN SET NAME PHASE [FMT]        RMSE of a method (its value) or a group (its mean)
    range RUN SET GROUP PHASE [FMT]      smallest to largest member of a group, "a–b"
    rmse_range RUN SET NAME PHASE        a method's RMSE, or a group's mean with its range
    ci RUN SET METHOD PHASE [FMT]        95 % bootstrap interval of a method, "[a, b]"
    verdict RUN SET VERDICT PHASE        better / worse / indistinguishable
    vdiff RUN SET VERDICT PHASE [FMT]    mean paired difference of a verdict, m (signed)
    vpct RUN SET VERDICT PHASE [FMT]     the same in % of the second method's RMSE
    vcell RUN SET VERDICT PHASE          "better (−6.4 m)"
    gap RUN SET NAME PHASE [FMT]         share of the gap between the best-q Kalman filter
                                         and the upper bound that a method closes, in %
    get SOURCE PATH [FMT]                any value; FMT may start with a reducer, 'mean:.1f'
    table NAME                           a table of the report config
    code FILE FIRST LAST                 lines of a source file, for a <pre> block: from the
                                         one line holding FIRST to the next holding LAST

RUN is a run alias of the report config; SOURCE is an alias or a result file. Every filled
placeholder is kept as a Record, so that the numbers can be checked against their sources;
tables (their cells are recorded) and code are not numbers and are not recorded.
"""

import html
import re
import shlex
import textwrap
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from kalman_tracking.report.values import ReportError, Sources, format_number, lookup

PLACEHOLDER = re.compile(r"\{\{(.+?)\}\}", re.S)
_UNIT = re.compile(r"(?<=\d) (?=(?:km|m/s²|m/s|m|s|µs|°/s|°|%|g)(?![\w/²]))")
EN_DASH = "–"


def decimal_comma(value: str) -> str:
    """Turkish number style: decimal comma and a dot between thousands (1,234.5 -> 1.234,5)."""
    return value.translate({ord(","): ".", ord("."): ","})


def tie_units(text: str) -> str:
    """Join a number and its unit with a no-break space, so a line never ends between them."""
    return _UNIT.sub("\u00a0", text)


@dataclass(frozen=True)
class Record:
    """One filled placeholder: what it asked for and what it gave."""

    placeholder: str
    value: str


class Filler:
    """Fills placeholders from `sources`; `tables` holds the table specs of the config. With
    `comma`, filled numbers are written in the Turkish style (decimal comma); `words` translates
    the verdicts (better, worse, indistinguishable) for a document in another language."""

    def __init__(self, sources: Sources, tables: Mapping[str, Any] | None = None,
                 comma: bool = False, words: Mapping[str, str] | None = None) -> None:
        self.sources = sources
        self.tables = dict(tables or {})
        self.comma = comma
        self.words = dict(words or {})
        self.records: list[Record] = []
        self._functions: dict[str, Callable[..., str]] = {
            "rmse": self.rmse, "range": self.range, "rmse_range": self.rmse_range,
            "ci": self.ci, "verdict": self.verdict, "vdiff": self.vdiff, "vpct": self.vpct,
            "vcell": self.vcell, "gap": self.gap, "get": self.get, "table": self.table,
            "code": self.code,
        }

    # -- filling -------------------------------------------------------------------------

    def fill(self, text: str, escape: bool = True) -> str:
        """Replace every placeholder; values are HTML-escaped unless `escape` is false (tables
        are HTML already)."""
        def replace(match: re.Match[str]) -> str:
            source = " ".join(match.group(1).split())
            try:
                words = shlex.split(source)
            except ValueError as error:
                raise ReportError(f"{{{{{source}}}}}: {error}") from error
            if not words or words[0] not in self._functions:
                raise ReportError(f"{{{{{source}}}}}: unknown function "
                                  f"(known: {', '.join(self._functions)})")
            try:
                value = self._functions[words[0]](*words[1:])
            except TypeError as error:
                raise ReportError(f"{{{{{source}}}}}: wrong arguments ({error})") from error
            except ReportError as error:
                raise ReportError(f"{{{{{source}}}}}: {error}") from error
            if words[0] in ("table", "code"):
                return value
            if self.comma:
                value = decimal_comma(value)
            self.records.append(Record(source, value))
            return html.escape(value, quote=False) if escape else value

        filled = PLACEHOLDER.sub(replace, text)
        if "{{" in filled or "}}" in filled:
            raise ReportError("an unclosed placeholder is left in the text")
        return filled

    # -- the functions -------------------------------------------------------------------

    def _rmse_entry(self, run: str, set_name: str, name: str, phase: str) -> tuple[float, float, float, bool]:
        record = self.sources.set_record(run, set_name)
        if name in record.get("methods", {}):
            value = lookup(record["methods"][name], f"rmse_m/{phase}/value", f"{name}: ")
            return float(value), float(value), float(value), False
        if name in (record.get("groups") or {}):
            entry = lookup(record["groups"][name], f"rmse_m/{phase}", f"{name}: ")
            return float(entry["mean"]), float(entry["min"]), float(entry["max"]), True
        raise ReportError(f"run '{run}', set '{set_name}': no method or group '{name}'")

    def rmse(self, run: str, set_name: str, name: str, phase: str, spec: str = ".1f") -> str:
        return format_number(self._rmse_entry(run, set_name, name, phase)[0], spec)

    def range(self, run: str, set_name: str, name: str, phase: str, spec: str = ".1f") -> str:
        _, low, high, is_group = self._rmse_entry(run, set_name, name, phase)
        if not is_group:
            raise ReportError(f"'{name}' is a method, not a group; it has no range")
        return f"{format_number(low, spec)}{EN_DASH}{format_number(high, spec)}"

    def rmse_range(self, run: str, set_name: str, name: str, phase: str, spec: str = ".1f") -> str:
        mean, low, high, is_group = self._rmse_entry(run, set_name, name, phase)
        text = format_number(mean, spec)
        if is_group:
            text += f" [{format_number(low, spec)}{EN_DASH}{format_number(high, spec)}]"
        return text

    def ci(self, run: str, set_name: str, method: str, phase: str, spec: str = ".1f") -> str:
        record = self.sources.set_record(run, set_name)
        if method not in record.get("methods", {}):
            raise ReportError(f"run '{run}', set '{set_name}': no method '{method}'")
        entry = lookup(record["methods"][method], f"rmse_m/{phase}", f"{method}: ")
        return f"[{format_number(float(entry['low']), spec)}, {format_number(float(entry['high']), spec)}]"

    def _verdict(self, run: str, set_name: str, name: str, phase: str) -> Mapping[str, Any]:
        verdicts = self.sources.set_record(run, set_name).get("verdicts") or {}
        if name not in verdicts:
            raise ReportError(f"run '{run}', set '{set_name}': no verdict '{name}'")
        return lookup(verdicts[name], phase, f"{name}: ")

    def verdict(self, run: str, set_name: str, name: str, phase: str) -> str:
        outcome = str(self._verdict(run, set_name, name, phase)["outcome"])
        return self.words.get(outcome, outcome)

    def vdiff(self, run: str, set_name: str, name: str, phase: str, spec: str = "+.1f") -> str:
        return format_number(float(self._verdict(run, set_name, name, phase)["mean_difference_m"]), spec)

    def vpct(self, run: str, set_name: str, name: str, phase: str, spec: str = "+.1f") -> str:
        entry = self._verdict(run, set_name, name, phase)
        return format_number(float(entry["mean_difference_percent"]), spec)

    def vcell(self, run: str, set_name: str, name: str, phase: str) -> str:
        entry = self._verdict(run, set_name, name, phase)
        outcome = self.words.get(str(entry["outcome"]), str(entry["outcome"]))
        return f"{outcome} ({format_number(float(entry['mean_difference_m']), '+.1f')} m)"

    def gap(self, run: str, set_name: str, name: str, phase: str, spec: str = ".0f") -> str:
        gaps = self.sources.set_record(run, set_name).get("gap_closed") or {}
        if name not in gaps:
            raise ReportError(f"run '{run}', set '{set_name}': no gap closed for '{name}'")
        return format_number(100.0 * float(lookup(gaps[name], phase, f"{name}: ")), spec)

    def get(self, source: str, path: str, spec: str = "") -> str:
        return format_number(lookup(self.sources.load(source), path, f"{source}: "), spec)

    # -- code ----------------------------------------------------------------------------

    def code(self, path: str, first: str, last: str) -> str:
        """An excerpt of a file of the repository, as it is: from the one line that holds
        `first` to the next line that holds `last`, both included, dedented and HTML-escaped.
        The anchors are text, not line numbers, so an excerpt that no longer fits the code
        stops the build instead of showing other lines."""
        root = self.sources.root.resolve()
        file = (root / path).resolve()
        if not file.is_relative_to(root) or not file.is_file():
            raise ReportError(f"no file '{path}' in the repository")
        lines = file.read_text(encoding="utf-8").splitlines()
        starts = [index for index, line in enumerate(lines) if first in line]
        if len(starts) != 1:
            raise ReportError(f"'{first}' is on {len(starts)} lines of {path}; it must be on one")
        ends = [index for index in range(starts[0], len(lines)) if last in lines[index]]
        if not ends:
            raise ReportError(f"no line holds '{last}' from '{first}' on in {path}")
        excerpt = "\n".join(line.rstrip() for line in lines[starts[0] : ends[0] + 1])
        return html.escape(textwrap.dedent(excerpt), quote=False)

    # -- tables --------------------------------------------------------------------------

    def table(self, name: str) -> str:
        """An HTML table from a spec. A row is a method, a group, a verdict (its `name`) or a
        section heading. A cell's `run`, `set` and `phase` come from the table, overridden
        by the column and then by the row. Its `value`, one of the functions above (default
        rmse), comes from the table, then the row, then the column, and last from the row's
        `values`, which maps column headers to a function for that cell. A row's `text` maps
        column headers to a fixed label instead, such as "diverges"; a column's `format` is
        the number format of its cells."""
        if name not in self.tables:
            raise ReportError(f"no table '{name}' in the report config")
        spec = self.tables[name]
        columns = spec.get("columns") or []
        if not columns:
            raise ReportError(f"table '{name}' has no columns")
        head = "".join(f"<th>{html.escape(str(column['header']))}</th>" for column in columns)
        lines = [f'<table class="results" id="table-{html.escape(name)}">',
                 f"<thead><tr><th>{html.escape(str(spec.get('label_header', '')))}</th>{head}</tr></thead>",
                 "<tbody>"]
        for row in spec.get("rows") or []:
            if "section" in row:
                lines.append(f'<tr class="section"><td colspan="{len(columns) + 1}">'
                             f"{html.escape(str(row['section']))}</td></tr>")
                continue
            label = str(row.get("label", row.get("name")))
            texts, values = row.get("text") or {}, row.get("values") or {}
            headers = {str(column.get("header", "")) for column in columns}
            unknown = (set(texts) | set(values)) - headers
            if unknown:
                raise ReportError(f"table '{name}', row '{label}': no column {sorted(unknown)}")
            cells = []
            for column in columns:
                header = str(column.get("header", ""))
                if header in texts:  # a fixed label such as "diverges" or "—"
                    cells.append(f'<td class="text">{html.escape(str(texts[header]))}</td>')
                    continue
                merged = {k: v for k, v in spec.items() if k in ("run", "set", "phase", "value")}
                if "value" in row:
                    merged["value"] = row["value"]
                merged.update({k: v for k, v in column.items() if k != "header"})
                merged.update({k: v for k, v in row.items() if k in ("run", "set", "phase", "name")})
                if header in values:
                    merged["value"] = values[header]
                cells.append(self._cell(name, merged, header))
            css = ' class="highlight"' if row.get("highlight") else ""
            lines.append(f"<tr{css}><td>{html.escape(label)}</td>{''.join(cells)}</tr>")
        lines.append("</tbody></table>")
        return "\n".join(lines)

    def _cell(self, table: str, spec: Mapping[str, Any], header: str) -> str:
        if spec.get("blank"):
            return "<td></td>"
        function = str(spec.get("value", "rmse"))
        if function in ("get", "table") or function not in self._functions:
            raise ReportError(f"table '{table}', column '{header}': unknown value '{function}'")
        missing = [key for key in ("run", "set", "name", "phase") if key not in spec]
        if missing:
            raise ReportError(f"table '{table}', column '{header}': missing {', '.join(missing)}")
        arguments = [str(spec["run"]), str(spec["set"]), str(spec["name"]), str(spec["phase"])]
        if "format" in spec:
            arguments.append(str(spec["format"]))
        value = self._functions[function](*arguments)
        self.records.append(Record(f"table {table}: {function} " + " ".join(shlex.quote(a) for a in arguments),
                                   value))
        return f"<td>{html.escape(value, quote=False)}</td>"
