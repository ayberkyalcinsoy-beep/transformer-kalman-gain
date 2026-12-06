"""Writing evaluation results: JSON for the record, CSV tables and a Markdown summary."""

import csv
import math
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

from kalman_tracking.evaluation import Interval
from kalman_tracking.experiments.evaluate import (
    FIXED_SCENARIO,
    GroupScores,
    MethodScores,
    SetResult,
    Verdict,
)

MICROSECONDS = 1e6


def interval_dict(interval: Interval | None) -> dict[str, float] | None:
    if interval is None:
        return None
    return {"value": interval.value, "low": interval.low, "high": interval.high}


def spread_dict(spread: Interval | None) -> dict[str, float] | None:
    """A spread over the members of a group (GroupScores): mean, smallest, largest."""
    if spread is None:
        return None
    return {"mean": spread.value, "min": spread.low, "max": spread.high}


def group_dict(group: GroupScores) -> dict[str, Any]:
    return {
        "members": list(group.members),
        "rmse_m": {phase: spread_dict(value) for phase, value in group.rmse.items()},
        "peak_m": spread_dict(group.peak),
        "recovery_s": spread_dict(group.recovery_s),
    }


def scores_dict(scores: MethodScores) -> dict[str, Any]:
    return {
        "rmse_m": {phase: interval_dict(value) for phase, value in scores.rmse.items()},
        "runtime_us_per_step": scores.runtime_s_per_step * MICROSECONDS,
        "nees": scores.nees,
        "peak_m": interval_dict(scores.peak),
        "peak_time_after_turn_start_s": scores.peak_time_after_turn_start_s,
        "recovery_s": interval_dict(scores.recovery_s),
        "rmse_by_turn_rate_m": None
        if scores.rmse_by_turn_rate is None
        else {label: interval_dict(value) for label, value in scores.rmse_by_turn_rate.items()},
    }


def verdict_dict(verdict: Verdict) -> dict[str, Any]:
    return {
        "outcome": verdict.outcome,
        "pairs": [list(pair) for pair in verdict.pairs],
        "mean_difference_m": verdict.mean_difference_m,
        "mean_difference_percent": verdict.mean_difference_percent,
    }


def result_dict(result: SetResult) -> dict[str, Any]:
    """Everything in a SetResult as plain values (curves included), for metrics.json."""
    content: dict[str, Any] = {
        "kind": result.kind,
        "tracks": result.n_tracks,
        "steps": result.n_steps,
        "dt_s": result.dt_s,
        "phases": list(result.phases),
        "details": result.details,
        "methods": {name: scores_dict(scores) for name, scores in result.scores.items()},
        "comparisons": [
            {
                "first": comparison.first,
                "second": comparison.second,
                "phase": comparison.phase,
                "rmse_difference_m": interval_dict(comparison.difference),
                "significant": comparison.difference.excludes(0.0),
            }
            for comparison in result.comparisons
        ],
    }
    if result.aligned:
        content["aligned_curves"] = {
            name: {
                anchor: {
                    "offsets": curve.offsets,
                    "rmse_m": curve.rmse,
                    "turns": curve.counts,
                }
                for anchor, curve in curves.items()
            }
            for name, curves in result.aligned.items()
        }
    if result.step_rmse:
        content["step_rmse_m"] = {"times_s": result.times, **result.step_rmse}
    if result.groups:
        content["groups"] = {name: group_dict(group) for name, group in result.groups.items()}
    if result.verdicts:
        content["verdicts"] = {
            name: {phase: verdict_dict(verdict) for phase, verdict in by_phase.items()}
            for name, by_phase in result.verdicts.items()
        }
    if result.gap_closed:
        content["gap_closed"] = result.gap_closed
    return content


def write_csv(path: str | Path, header: Sequence[str], rows: Iterable[Sequence[Any]]) -> Path:
    """Write a CSV table; None and non-finite numbers become empty cells."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(header)
        for row in rows:
            writer.writerow(["" if _missing(value) else value for value in row])
    return path


def _missing(value: Any) -> bool:
    return value is None or (isinstance(value, float) and not math.isfinite(value))


def write_set_tables(result: SetResult, directory: str | Path) -> list[Path]:
    """CSV tables of one set: scores (long format), comparisons, curves and, on a random set,
    the RMSE of every track (to 0.01 m).

    Empty cells mark values that do not exist, e.g. a recovery that never happens.
    """
    directory = Path(directory)
    score_rows = []
    for name, scores in result.scores.items():
        for phase, interval in scores.rmse.items():
            score_rows.append([name, "rmse_m", phase, interval.value, interval.low, interval.high])
        score_rows.append(
            [name, "runtime_us_per_step", "", scores.runtime_s_per_step * MICROSECONDS, "", ""]
        )
        for phase, value in (scores.nees or {}).items():
            score_rows.append([name, "nees", phase, value, "", ""])
        for label, interval in (scores.rmse_by_turn_rate or {}).items():
            score_rows.append([name, "rmse_by_turn_rate_m", label, interval.value, interval.low,
                               interval.high])
        if scores.peak is not None:
            peak = scores.peak
            score_rows.append([name, "peak_m", "", peak.value, peak.low, peak.high])
            score_rows.append(
                [name, "peak_time_after_turn_start_s", "", scores.peak_time_after_turn_start_s,
                 "", ""]
            )
        if scores.recovery_s is not None:
            recovery = scores.recovery_s
            score_rows.append(
                [name, "recovery_s", "", recovery.value, recovery.low, recovery.high]
            )
    written = [
        write_csv(
            directory / f"{result.name}_scores.csv",
            ["method", "metric", "phase", "value", "ci_low", "ci_high"],
            score_rows,
        )
    ]
    if result.comparisons:
        written.append(
            write_csv(
                directory / f"{result.name}_comparisons.csv",
                ["first", "second", "phase", "rmse_difference_m", "ci_low", "ci_high",
                 "significant"],
                (
                    [c.first, c.second, c.phase, c.difference.value, c.difference.low,
                     c.difference.high, c.difference.excludes(0.0)]
                    for c in result.comparisons
                ),
            )
        )
    if result.aligned:
        written.append(
            write_csv(
                directory / f"{result.name}_aligned_curves.csv",
                ["method", "anchor", "offset_steps", "time_s", "rmse_m", "turns"],
                (
                    [name, anchor, int(offset), float(offset * result.dt_s), float(value),
                     int(count)]
                    for name, curves in result.aligned.items()
                    for anchor, curve in curves.items()
                    for offset, value, count in zip(
                        curve.offsets, curve.rmse, curve.counts, strict=True
                    )
                ),
            )
        )
    if result.groups:
        group_rows = []
        for name, group in result.groups.items():
            members = "; ".join(group.members)
            metrics = [("rmse_m", phase, spread) for phase, spread in group.rmse.items()]
            metrics += [
                (metric, "", spread)
                for metric, spread in (("peak_m", group.peak), ("recovery_s", group.recovery_s))
                if spread is not None
            ]
            group_rows += [
                [name, metric, phase, spread.value, spread.low, spread.high, members]
                for metric, phase, spread in metrics
            ]
        written.append(
            write_csv(
                directory / f"{result.name}_groups.csv",
                ["group", "metric", "phase", "mean", "min", "max", "members"],
                group_rows,
            )
        )
    if result.verdicts:
        written.append(
            write_csv(
                directory / f"{result.name}_verdicts.csv",
                ["verdict", "phase", "outcome", "mean_difference_m", "mean_difference_percent",
                 "pairs"],
                (
                    [name, phase, v.outcome, v.mean_difference_m, v.mean_difference_percent,
                     "; ".join(f"{first} - {second}" for first, second in v.pairs)]
                    for name, by_phase in result.verdicts.items()
                    for phase, v in by_phase.items()
                ),
            )
        )
    if result.gap_closed:
        written.append(
            write_csv(
                directory / f"{result.name}_gap_closed.csv",
                ["method", "phase", "gap_closed"],
                (
                    [name, phase, share]
                    for name, by_phase in result.gap_closed.items()
                    for phase, share in by_phase.items()
                ),
            )
        )
    tracks = {name: scores.track_rmse for name, scores in result.scores.items()
              if scores.track_rmse is not None}
    if tracks:
        written.append(
            write_csv(
                directory / f"{result.name}_tracks.csv",
                ["track", *tracks],
                ([track, *(round(float(values[track]), 2) for values in tracks.values())]
                 for track in range(result.n_tracks)),
            )
        )
    if result.step_rmse and result.times is not None:
        names = list(result.step_rmse)
        written.append(
            write_csv(
                directory / f"{result.name}_step_rmse.csv",
                ["time_s", *names],
                (
                    [float(time), *(float(result.step_rmse[name][step]) for name in names)]
                    for step, time in enumerate(result.times)
                ),
            )
        )
    return written


def _rmse_cell(interval: Interval) -> str:
    return f"{interval.value:.0f} [{interval.low:.0f}, {interval.high:.0f}]"


def _spread_cell(spread: Interval) -> str:
    return f"{spread.value:.1f} [{spread.low:.1f}, {spread.high:.1f}]"


def _seconds_cell(interval: Interval) -> str:
    if not math.isfinite(interval.value):
        return "not recovered"
    high = "∞" if not math.isfinite(interval.high) else f"{interval.high:.0f}"
    return f"{interval.value:.0f} [{interval.low:.0f}, {high}]"


def set_summary(result: SetResult) -> str:
    """Markdown tables of one set."""
    phases = list(result.phases)
    lines = [
        f"## {result.name}",
        "",
        f"{result.n_tracks} tracks of {result.n_steps} steps, T = {result.dt_s:g} s. "
        "Position RMSE in metres with the 95 % bootstrap interval.",
        "",
    ]
    header = ["Method", *phases, "µs/step"]
    fixed = result.kind == FIXED_SCENARIO
    if fixed:
        header += ["Peak (m)", "Peak time (s)", "Recovery (s)"]
    lines += ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    for name, scores in result.scores.items():
        cells = [name, *(_rmse_cell(scores.rmse[phase]) for phase in phases)]
        cells.append(f"{scores.runtime_s_per_step * MICROSECONDS:.0f}")
        if fixed:
            assert scores.peak is not None and scores.recovery_s is not None
            cells += [
                _rmse_cell(scores.peak),
                f"{scores.peak_time_after_turn_start_s:.0f}",
                _seconds_cell(scores.recovery_s),
            ]
        lines.append("| " + " | ".join(cells) + " |")
    if fixed:
        details = result.details
        lines += [
            "",
            f"Turn from {details['turn_start_s']:g} s to {details['turn_end_s']:g} s; peak time "
            "is counted from the start of the turn, recovery from its end. Recovery threshold "
            f"{details['recovery_threshold_m']:.1f} m = {details['threshold_factor']:g} x "
            f"{details['reference_rmse_before_turn_m']:.1f} m (RMSE of the reference filter "
            f"before the turn), {details['consecutive_steps']} steps in a row.",
        ]
    if result.groups:
        lines += [
            "",
            "Groups of methods, e.g. the seeds of a learned filter: mean [smallest, largest] "
            "over the members.",
            "",
        ]
        header = ["Group", "Members", *phases]
        if fixed:
            header += ["Peak (m)", "Recovery (s)"]
        lines += ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
        for name, group in result.groups.items():
            cells = [name, str(len(group.members))]
            cells += [_spread_cell(group.rmse[phase]) for phase in phases]
            if fixed:
                assert group.peak is not None and group.recovery_s is not None
                cells += [_spread_cell(group.peak), _seconds_cell(group.recovery_s)]
            lines.append("| " + " | ".join(cells) + " |")
    with_nees = {name: scores.nees for name, scores in result.scores.items() if scores.nees}
    if with_nees:
        lines += ["", "Mean NEES (4 for a consistent filter):", ""]
        lines += ["| Method | " + " | ".join(phases) + " |", "|" + "---|" * (len(phases) + 1)]
        for name, values in with_nees.items():
            lines.append(
                f"| {name} | " + " | ".join(f"{values[phase]:.2f}" for phase in phases) + " |"
            )
    if result.comparisons:
        lines += ["", "Paired differences, RMSE of the first minus the second (m):", ""]
        lines += ["| First | Second | " + " | ".join(phases) + " |",
                  "|" + "---|" * (len(phases) + 2)]
        by_pair: dict[tuple[str, str], dict[str, Interval]] = {}
        for comparison in result.comparisons:
            by_pair.setdefault((comparison.first, comparison.second), {})[comparison.phase] = (
                comparison.difference
            )
        for (first, second), differences in by_pair.items():
            cells = []
            for phase in phases:
                difference = differences[phase]
                mark = "" if difference.excludes(0.0) else " (n.s.)"
                cells.append(
                    f"{difference.value:+.0f} [{difference.low:+.0f}, {difference.high:+.0f}]{mark}"
                )
            lines.append(f"| {first} | {second} | " + " | ".join(cells) + " |")
        lines += ["", "n.s.: the interval contains 0, the difference is not significant."]
    lines += _verdict_lines(result) + _gap_lines(result) + _turn_rate_lines(result)
    return "\n".join(lines) + "\n"


def _verdict_lines(result: SetResult) -> list[str]:
    if not result.verdicts:
        return []
    phases = list(result.phases)
    lines = [
        "",
        "Verdicts (docs/analiz_plani.md): better when the interval of every pair lies below "
        "0, worse when every one lies above, indistinguishable otherwise; with the mean "
        "difference in m and in % of the RMSE of the second.",
        "",
        "| Verdict | Pairs | " + " | ".join(phases) + " |",
        "|" + "---|" * (len(phases) + 2),
    ]
    for name, by_phase in result.verdicts.items():
        cells = [
            f"{v.outcome} ({v.mean_difference_m:+.1f} m, {v.mean_difference_percent:+.1f} %)"
            for v in (by_phase[phase] for phase in phases)
        ]
        lines.append(f"| {name} | {len(by_phase[phases[0]].pairs)} | " + " | ".join(cells) + " |")
    return lines


def _gap_lines(result: SetResult) -> list[str]:
    if not result.gap_closed:
        return []
    phases = list(result.phases)
    lines = [
        "",
        "Gap closed (docs/analiz_plani.md): the share of the gap between the baseline and the "
        "bound that a method closes, in %; a group counts with the mean RMSE of its members.",
        "",
        "| Method | " + " | ".join(phases) + " |",
        "|" + "---|" * (len(phases) + 1),
    ]
    for name, by_phase in result.gap_closed.items():
        lines.append(f"| {name} | " + " | ".join(f"{100 * by_phase[p]:.0f}" for p in phases)
                     + " |")
    return lines


def _turn_rate_lines(result: SetResult) -> list[str]:
    steps = result.details.get("turn_rate_bins_steps")
    if not steps:
        return []
    labels = [label for label, count in steps.items() if count > 0]
    lines = [
        "",
        "RMSE of the turn steps by the turn rate (deg/s), in m with the 95 % interval:",
        "",
        "| Method | " + " | ".join(labels) + " |",
        "|" + "---|" * (len(labels) + 1),
        "| steps | " + " | ".join(str(steps[label]) for label in labels) + " |",
    ]
    for name, scores in result.scores.items():
        bins = scores.rmse_by_turn_rate or {}
        lines.append(f"| {name} | " + " | ".join(_rmse_cell(bins[label]) for label in labels)
                     + " |")
    return lines


def summary_markdown(title: str, results: Sequence[SetResult], notes: Mapping[str, str]) -> str:
    """The summary.md of a run: a title, notes such as the commit, then one section per set."""
    lines = [f"# {title}", ""]
    lines += [f"- {key}: {value}" for key, value in notes.items()]
    lines.append("")
    return "\n".join(lines) + "\n" + "\n".join(set_summary(result) for result in results)
