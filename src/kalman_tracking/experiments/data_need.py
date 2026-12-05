"""RQ3, how much training data the learned filters need (PLAN.md, Faz 5; docs/analiz_plani.md).

An experiment config with an `rq3` section scores the seeds of every learned filter trained
on every number of tracks, groups them by method and size, and reports per size: the RMSE
(mean, smallest and largest over the seeds), the memorization and the training time from the
training records, and the verdict of the seeds against a reference method.
"""

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from kalman_tracking.experiments.config import ConfigError, require
from kalman_tracking.experiments.evaluate import BETTER, OVERALL, TURN, SetResult

Spread = tuple[float, float, float]  # mean, smallest, largest
TRAINING_KEYS = ("memorization_m", "best_epoch", "training_minutes")
PHASES = ((OVERALL, "overall"), (TURN, "in the turns"))


@dataclass(frozen=True)
class DataNeedPlan:
    """The `rq3` section of an experiment config.

    Attributes:
        methods: by learned method, by number of training tracks, the group of its seeds.
        references: methods drawn as horizontal lines, e.g. the IMM and the upper bound.
        against: the method every seed is compared with (the verdict of each size).
        answer_set: the set of the answer: the fewest tracks whose seeds all beat `against`.
    """

    methods: Mapping[str, Mapping[int, str]]
    references: tuple[str, ...]
    against: str
    answer_set: str

    @classmethod
    def from_config(
        cls,
        config: Mapping[str, Any],
        methods: Sequence[str],
        groups: Mapping[str, Sequence[str]],
        sets: Sequence[str],
    ) -> "DataNeedPlan":
        where = "rq3"
        plan = cls(
            methods={
                str(label): {int(tracks): str(group) for tracks, group in by_size.items()}
                for label, by_size in require(config, "methods", where).items()
            },
            references=tuple(config.get("references") or ()),
            against=str(require(config, "against", where)),
            answer_set=str(require(config, "answer_set", where)),
        )
        unknown = [group for group in plan.groups() if group not in groups]
        if unknown:
            raise ConfigError(
                f"rq3 names group(s) the config does not define: {', '.join(unknown)}"
            )
        missing = [name for name in (*plan.references, plan.against) if name not in methods]
        if missing:
            raise ConfigError(f"rq3 names unknown method(s): {', '.join(missing)}")
        if plan.answer_set not in sets:
            raise ConfigError(f"rq3: answer_set '{plan.answer_set}' is not a set of the run")
        return plan

    def groups(self) -> list[str]:
        return [group for by_size in self.methods.values() for group in by_size.values()]

    def verdict_name(self, group: str) -> str:
        return f"{group} vs {self.against}"

    def verdicts(self, groups: Mapping[str, Sequence[str]]) -> dict[str, list[list[str]]]:
        """One verdict per group: each of its members against `against`."""
        return {
            self.verdict_name(group): [[member, self.against] for member in groups[group]]
            for group in self.groups()
        }


def training_record(checkpoint: str | Path, runs_dir: str | Path) -> dict[str, float]:
    """The memorization, best epoch and training time of the training that wrote a
    checkpoint: its run record has the name of the checkpoint's folder."""
    record = Path(runs_dir) / Path(checkpoint).parent.name / "metrics.json"
    if not record.exists():
        raise FileNotFoundError(f"{record} is missing: the training record of {checkpoint}")
    metrics = json.loads(record.read_text(encoding="utf-8"))
    return {
        "memorization_m": float(metrics["generalization"]["memorization_m"]),
        "best_epoch": float(metrics["best_epoch"]),
        "training_minutes": float(metrics["training_seconds"]) / 60.0,
    }


def training_records(
    plan: DataNeedPlan,
    groups: Mapping[str, Sequence[str]],
    methods: Mapping[str, Any],
    runs_dir: str | Path,
) -> dict[str, dict[str, float]]:
    """The training record of every seed the plan names, by method."""
    records = {}
    for group in plan.groups():
        for member in groups[group]:
            spec = methods[member]
            if not isinstance(spec, Mapping) or "checkpoint" not in spec:
                raise ConfigError(f"rq3: method '{member}' has no checkpoint")
            records[member] = training_record(spec["checkpoint"], runs_dir)
    return records


def spread(values: Sequence[float]) -> Spread:
    return float(np.mean(values)), float(np.min(values)), float(np.max(values))


def data_need_rows(
    results: Sequence[SetResult],
    plan: DataNeedPlan,
    groups: Mapping[str, Sequence[str]],
    records: Mapping[str, Mapping[str, float]],
) -> list[dict[str, Any]]:
    """One row per learned method, number of tracks and set: the RMSE (overall and in the
    turns) over the seeds, the training records and the verdict against `plan.against`."""
    rows = []
    for label, by_size in plan.methods.items():
        for tracks, group in sorted(by_size.items()):
            members = list(groups[group])
            training = {key: spread([records[member][key] for member in members])
                        for key in TRAINING_KEYS}
            for result in results:
                verdict = result.verdicts[plan.verdict_name(group)]
                rows.append({
                    "method": label,
                    "tracks": tracks,
                    "set": result.name,
                    "rmse_m": {phase: spread([result.scores[m].rmse[phase].value
                                              for m in members])
                               for phase, _ in PHASES},
                    **training,
                    "verdict": {phase: verdict[phase].outcome for phase, _ in PHASES},
                })
    return rows


def fewest_tracks(rows: Sequence[Mapping[str, Any]], set_name: str,
                  phase: str = OVERALL) -> dict[str, int | None]:
    """By method, the fewest training tracks whose seeds are all better than the reference
    on a set (docs/analiz_plani.md, RQ3); None when no size is."""
    found: dict[str, int | None] = {}
    for row in rows:
        found.setdefault(row["method"], None)
        if row["set"] == set_name and row["verdict"][phase] == BETTER:
            best = found[row["method"]]
            found[row["method"]] = row["tracks"] if best is None else min(best, row["tracks"])
    return found


def rmse_panels(
    rows: Sequence[Mapping[str, Any]], results: Sequence[SetResult], references: Sequence[str]
) -> tuple[dict[str, dict[str, dict[int, Spread]]], dict[str, dict[str, float]]]:
    """The panels of the RMSE figure, one per set and phase: by method, by number of
    tracks, the RMSE over the seeds; and by panel, the RMSE of every reference."""
    panels: dict[str, dict[str, dict[int, Spread]]] = {}
    lines: dict[str, dict[str, float]] = {}
    for result in results:
        for phase, words in PHASES:
            title = f"{result.name}, {words}"
            panels[title] = {}
            for row in rows:
                if row["set"] == result.name:
                    panels[title].setdefault(row["method"], {})[row["tracks"]] = \
                        row["rmse_m"][phase]
            lines[title] = {name: result.scores[name].rmse[phase].value for name in references}
    return panels, lines


def memorization_panel(rows: Sequence[Mapping[str, Any]]) -> dict[str, dict[int, Spread]]:
    """By method, by number of tracks, the memorization over the seeds."""
    panel: dict[str, dict[int, Spread]] = {}
    for row in rows:
        panel.setdefault(row["method"], {})[row["tracks"]] = row["memorization_m"]
    return panel


def data_need_markdown(rows: Sequence[Mapping[str, Any]], plan: DataNeedPlan,
                       answer: Mapping[str, int | None]) -> str:
    """The RQ3 section of a run summary."""
    lines = [
        "",
        "## RQ3: training tracks",
        "",
        "RMSE in m, mean [smallest, largest] over the seeds; memorization and training time "
        f"from the training records; verdict of the seeds against {plan.against}.",
        "",
        "| Method | Tracks | Set | overall | turn | Verdict (overall / turn) | Memorization (m) "
        "| Training (min) |",
        "|---|---|---|---|---|---|---|---|",
    ]

    def cell(values: Spread, digits: int = 1) -> str:
        mean, low, high = values
        return f"{mean:.{digits}f} [{low:.{digits}f}, {high:.{digits}f}]"

    for row in rows:
        lines.append(
            f"| {row['method']} | {row['tracks']:,} | {row['set']} | "
            f"{cell(row['rmse_m'][OVERALL])} | {cell(row['rmse_m'][TURN])} | "
            f"{row['verdict'][OVERALL]} / {row['verdict'][TURN]} | "
            f"{cell(row['memorization_m'])} | {cell(row['training_minutes'], 0)} |"
        )
    lines += ["", f"Fewest training tracks whose seeds all beat {plan.against} on "
              f"{plan.answer_set} (overall RMSE):", ""]
    lines += [f"- {method}: {'none' if tracks is None else f'{tracks:,}'}"
              for method, tracks in answer.items()]
    return "\n".join(lines) + "\n"
