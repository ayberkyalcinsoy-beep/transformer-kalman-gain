"""What the figures of an evaluation run show: the methods, or the seeds of a learned filter
as one line (the mean over the seeds, with the band from the smallest to the largest).

A figure carries at most 8 colours (`method_colors`). An experiment with the seeds of two
learned filters and the classical filters has more methods than that, so the members of a
group are drawn as their group (docs/analiz_plani.md, "Şekil düzeni").
"""

import dataclasses
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np

from kalman_tracking.evaluation import AlignedCurve
from kalman_tracking.experiments.config import ConfigError
from kalman_tracking.experiments.evaluate import RANDOM, SetResult
from kalman_tracking.types import FloatArray

Band = tuple[FloatArray, FloatArray]
Spread = tuple[float, float, float]  # mean, smallest, largest
STEP = "step"  # the key of the band of a step RMSE curve


@dataclass(frozen=True)
class FigurePlan:
    """The `figures` section of an experiment config.

    Attributes:
        hidden: methods, or groups of seeds, left out of the figures of random sets (they
            stay in the tables), e.g. a filter whose error is far above the others.
        turn_rate_sets: sets whose turn RMSE by turn rate share one figure (RQ2).
        conditions: by axis label, the sets of a figure of the RMSE against a condition and
            the value of the condition in each, e.g. the measurement noise (RQ2).
        methods: whether the figures that draw every method are made; a run with more
            methods and groups than a figure has colours (e.g. RQ3) turns them off.
    """

    hidden: tuple[str, ...] = ()
    turn_rate_sets: tuple[str, ...] = ()
    conditions: Mapping[str, Mapping[str, float]] = dataclasses.field(default_factory=dict)
    methods: bool = True

    @classmethod
    def from_config(cls, config: Mapping[str, Any] | None, methods: Sequence[str],
                    sets: Sequence[str],
                    groups: Mapping[str, Sequence[str]] | None = None) -> "FigurePlan":
        config = config or {}
        plan = cls(
            hidden=tuple(config.get("hidden") or ()),
            turn_rate_sets=tuple(config.get("turn_rate_sets") or ()),
            conditions={
                str(label): {str(name): float(value) for name, value in values.items()}
                for label, values in (config.get("conditions") or {}).items()
            },
            methods=bool(config.get("methods", True)),
        )
        if not plan.methods and (plan.turn_rate_sets or plan.conditions):
            raise ConfigError("figures: turn_rate_sets and conditions draw every method; "
                              "they need methods: true")
        unknown = [name for name in plan.hidden if name not in methods
                   and name not in (groups or {})]
        if unknown:
            raise ConfigError(f"figures: hidden names unknown method(s): {', '.join(unknown)}")
        named = [*plan.turn_rate_sets, *(n for values in plan.conditions.values() for n in values)]
        missing = [name for name in named if name not in sets]
        if missing:
            raise ConfigError(f"figures name set(s) the run does not score: {', '.join(missing)}")
        return plan


def series_names(methods: Sequence[str], groups: Mapping[str, Sequence[str]]) -> list[str]:
    """The lines of the figures: the methods that belong to no group, then the groups."""
    members = {member for names in groups.values() for member in names}
    return [name for name in methods if name not in members] + list(groups)


def figure_view(
    result: SetResult, groups: Mapping[str, Sequence[str]], hidden: Sequence[str] = ()
) -> tuple[SetResult, dict[str, dict[str, Band]]]:
    """The result as the figures show it, and the bands of the groups.

    Every group replaces its members by one curve, the mean of their RMSE curves, with a
    band from the smallest to the largest member. The `hidden` methods and groups are left
    out of the figures of random sets. Returns the result with its curves replaced, and by group the
    bands: by anchor for the turn-aligned curves, under STEP for the step RMSE.
    """
    names = series_names(list(result.scores), groups)
    hide = set(hidden) if result.kind == RANDOM else set()
    shown = [name for name in names if name not in hide]
    aligned: dict[str, dict[str, AlignedCurve]] = {}
    steps: dict[str, FloatArray] = {}
    bands: dict[str, dict[str, Band]] = {}
    for name in shown:
        if name not in groups:
            if result.aligned:
                aligned[name] = result.aligned[name]
            if result.step_rmse:
                steps[name] = result.step_rmse[name]
            continue
        members = list(groups[name])
        bands[name] = {}
        if result.aligned:
            aligned[name] = {}
            for anchor, first in result.aligned[members[0]].items():
                stack = np.stack([result.aligned[member][anchor].rmse for member in members])
                aligned[name][anchor] = AlignedCurve(first.offsets, stack.mean(axis=0),
                                                     first.counts)
                bands[name][anchor] = (stack.min(axis=0), stack.max(axis=0))
        if result.step_rmse:
            stack = np.stack([result.step_rmse[member] for member in members])
            steps[name] = stack.mean(axis=0)
            bands[name][STEP] = (stack.min(axis=0), stack.max(axis=0))
    return dataclasses.replace(result, aligned=aligned, step_rmse=steps), bands


def spread_of(result: SetResult, name: str, phase: str) -> Spread:
    """The RMSE of a method (its value three times) or a group (mean, smallest, largest)."""
    if name in result.groups:
        spread = result.groups[name].rmse[phase]
        return spread.value, spread.low, spread.high
    value = result.scores[name].rmse[phase].value
    return value, value, value


def turn_rate_spreads(
    result: SetResult, name: str, groups: Mapping[str, Sequence[str]]
) -> dict[str, Spread]:
    """The turn RMSE of a method or group in every bin of turn rates that has steps."""
    members = list(groups.get(name, [name]))
    by_member = [result.scores[member].rmse_by_turn_rate or {} for member in members]
    spreads = {}
    for label in by_member[0]:
        values = [bins[label].value for bins in by_member]
        spreads[label] = (float(np.mean(values)), float(np.min(values)), float(np.max(values)))
    return spreads
