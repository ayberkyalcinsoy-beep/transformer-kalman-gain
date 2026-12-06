"""Scoring methods on track sets: the evaluation behind every results table.

The metrics are defined in docs/olcutler.md; their settings are in configs/evaluation.yaml.
"""

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

import numpy as np

from kalman_tracking.datasets import PHASE_NAMES, TrackSet
from kalman_tracking.evaluation import (
    BEFORE_TURN,
    OVERALL,
    AlignedCurve,
    Bootstrap,
    Interval,
    TrackSums,
    aligned_rmse,
    label_masks,
    nees,
    peak_error,
    recovery_time,
    single_turn_phases,
    squared_position_error,
    stepwise_rmse,
    time_per_step,
)
from kalman_tracking.experiments.config import ConfigError, require
from kalman_tracking.filters import Tracker
from kalman_tracking.types import BoolArray, FloatArray

RANDOM = "random"
FIXED_SCENARIO = "fixed_scenario"
TURN_START = "turn_start"
TURN_END = "turn_end"
RECOVERY = "fixed_scenario.recovery"  # where the recovery settings are in the config
TURN = "turn"  # the phase whose steps are binned by their turn rate
BETTER, WORSE, INDISTINGUISHABLE = "better", "worse", "indistinguishable"


@dataclass(frozen=True)
class EvaluationSettings:
    """The scoring settings of configs/evaluation.yaml, read and checked."""

    filter_measurement_model: Mapping[str, Any]
    initialization: Mapping[str, Any]
    burn_in_s: float
    fixed_scenario_set: str
    fixed_burn_in_s: float
    threshold_factor: float
    consecutive_steps: int
    reference: Mapping[str, Any]
    steps_before: int
    steps_after: int
    resamples: int
    confidence: float
    bootstrap_seed: int
    runtime_track: int
    runtime_warmup: int
    runtime_repeats: int
    locked_sets: tuple[str, ...]
    turn_rate_bins_dps: tuple[float, ...] = ()

    @classmethod
    def from_config(cls, config: Mapping[str, Any]) -> "EvaluationSettings":
        fixed = require(config, "fixed_scenario")
        recovery = require(fixed, "recovery", "fixed_scenario")
        aligned = require(config, "aligned_curves")
        bootstrap = require(config, "bootstrap")
        runtime = require(config, "runtime")
        return cls(
            filter_measurement_model=require(config, "filter_measurement_model"),
            initialization=require(config, "initialization"),
            burn_in_s=float(require(config, "burn_in_s")),
            fixed_scenario_set=str(require(fixed, "set", "fixed_scenario")),
            fixed_burn_in_s=float(require(fixed, "burn_in_s", "fixed_scenario")),
            threshold_factor=float(require(recovery, "threshold_factor", RECOVERY)),
            consecutive_steps=int(require(recovery, "consecutive_steps", RECOVERY)),
            reference=require(recovery, "reference", RECOVERY),
            steps_before=int(require(aligned, "steps_before", "aligned_curves")),
            steps_after=int(require(aligned, "steps_after", "aligned_curves")),
            resamples=int(require(bootstrap, "resamples", "bootstrap")),
            confidence=float(require(bootstrap, "confidence", "bootstrap")),
            bootstrap_seed=int(require(bootstrap, "seed", "bootstrap")),
            runtime_track=int(require(runtime, "track", "runtime")),
            runtime_warmup=int(require(runtime, "warmup", "runtime")),
            runtime_repeats=int(require(runtime, "repeats", "runtime")),
            locked_sets=tuple(config.get("locked_sets") or ()),
            turn_rate_bins_dps=_bin_edges(config.get("turn_rate_bins_dps") or ()),
        )

    def turn_rate_masks(
        self, turn_rates_dps: FloatArray, turn_steps: BoolArray
    ) -> dict[str, BoolArray]:
        """The turn steps in each bin of `turn_rate_bins_dps`, by the label "low-high".

        A step falls in a bin by the absolute rate of its turn; the bins are closed on the
        left, the last one on both sides. Empty without bins.
        """
        edges = self.turn_rate_bins_dps
        rates = np.abs(np.asarray(turn_rates_dps, dtype=float))
        masks = {}
        for index, (low, high) in enumerate(zip(edges[:-1], edges[1:], strict=False)):
            last = index == len(edges) - 2
            inside = (rates >= low) & ((rates <= high) if last else (rates < high))
            masks[f"{low:g}-{high:g}"] = np.asarray(turn_steps & inside, dtype=bool)
        return masks

    def bootstrap_for(self, n_tracks: int) -> Bootstrap:
        return Bootstrap(n_tracks, self.resamples, self.confidence, self.bootstrap_seed)


def _bin_edges(values: Sequence[float]) -> tuple[float, ...]:
    edges = tuple(float(value) for value in values)
    if edges and (len(edges) < 2 or any(b <= a for a, b in zip(edges, edges[1:], strict=False))):
        raise ConfigError(f"turn_rate_bins_dps must be two or more increasing edges, got {values}")
    return edges


@dataclass(frozen=True)
class MethodScores:
    """Scores of one method on one set.

    Attributes:
        rmse: pooled position RMSE and its interval, per phase (random sets) or per window
            (fixed scenario).
        runtime_s_per_step: median time per step on one track.
        nees: mean NEES per phase, for methods that report a covariance (random sets only).
        peak: largest step RMSE after the burn-in (fixed scenario only).
        peak_time_after_turn_start_s: when the peak occurs (fixed scenario only).
        recovery_s: recovery time after the end of the turn; infinite when the step RMSE does
            not recover before the end of the track (fixed scenario only).
        rmse_by_turn_rate: RMSE of the turn steps in each bin of turn rates, for the bins
            with steps (random sets with `turn_rate_bins_dps` only).
        track_rmse: RMSE of every track after the burn-in, shape (n_tracks,) (random sets
            only); the error analysis picks the worst tracks from it.
    """

    rmse: dict[str, Interval]
    runtime_s_per_step: float
    nees: dict[str, float] | None = None
    peak: Interval | None = None
    peak_time_after_turn_start_s: float | None = None
    recovery_s: Interval | None = None
    rmse_by_turn_rate: dict[str, Interval] | None = None
    track_rmse: FloatArray | None = None


@dataclass(frozen=True)
class Comparison:
    """RMSE of `first` minus RMSE of `second` in one phase, paired over the same tracks."""

    first: str
    second: str
    phase: str
    difference: Interval


@dataclass(frozen=True)
class Verdict:
    """The rule of docs/analiz_plani.md applied to paired differences, e.g. one per seed.

    Attributes:
        outcome: BETTER when the interval of every difference lies below zero, WORSE when
            every one lies above, INDISTINGUISHABLE otherwise.
        pairs: the (first, second) pairs, RMSE of the first minus the second.
        mean_difference_m: mean of the differences.
        mean_difference_percent: that mean in percent of the mean RMSE of the seconds.
    """

    outcome: str
    pairs: tuple[tuple[str, str], ...]
    mean_difference_m: float
    mean_difference_percent: float


@dataclass(frozen=True)
class GroupScores:
    """How the point values of a group of methods spread, e.g. the seeds of one learned
    filter: Interval(mean, smallest, largest) over the members. This is not a bootstrap
    interval; every member keeps its own in `SetResult.scores`.

    Attributes:
        members: the methods of the group.
        rmse: per phase or window.
        peak, recovery_s: fixed scenario only; the mean recovery is infinite when a member
            does not recover.
    """

    members: tuple[str, ...]
    rmse: dict[str, Interval]
    peak: Interval | None = None
    recovery_s: Interval | None = None


@dataclass
class SetResult:
    """Everything measured on one set.

    Attributes:
        name: name of the set.
        kind: RANDOM or FIXED_SCENARIO.
        n_tracks, n_steps, dt_s: size and sampling interval of the set.
        phases: names of the phases (random sets) or windows (fixed scenario), OVERALL first.
        scores: per method.
        comparisons: paired differences between methods.
        aligned: per method, the RMSE around the first step of the turns that start inside
            their track (TURN_START) and the last step of those that end inside it (TURN_END)
            (random sets).
        times: step times (fixed scenario).
        step_rmse: per method, the RMSE across runs at every step (fixed scenario).
        details: other figures of the set, e.g. the recovery threshold.
        groups: the spread over groups of methods, e.g. the seeds of a learned filter.
        verdicts: by name and phase, the rule of docs/analiz_plani.md over sets of pairs.
        gap_closed: by method or group and phase, the share of the gap between a baseline
            and a bound that the method closes (`score_gap_closed`).
    """

    name: str
    kind: str
    n_tracks: int
    n_steps: int
    dt_s: float
    phases: tuple[str, ...]
    scores: dict[str, MethodScores] = field(default_factory=dict)
    comparisons: list[Comparison] = field(default_factory=list)
    aligned: dict[str, dict[str, AlignedCurve]] = field(default_factory=dict)
    times: FloatArray | None = None
    step_rmse: dict[str, FloatArray] = field(default_factory=dict)
    details: dict[str, Any] = field(default_factory=dict)
    groups: dict[str, GroupScores] = field(default_factory=dict)
    verdicts: dict[str, dict[str, Verdict]] = field(default_factory=dict)
    gap_closed: dict[str, dict[str, float]] = field(default_factory=dict)


def check_groups(groups: Mapping[str, Sequence[str]], methods: Sequence[str]) -> None:
    """Every group names at least one method, and only methods of the experiment."""
    for name, members in groups.items():
        unknown = [member for member in members if member not in methods]
        if not members or unknown:
            raise ConfigError(
                f"group '{name}' must list methods of the experiment; unknown: "
                f"{', '.join(unknown) or 'none'}, members: {len(members)}"
            )


def _spread(values: Sequence[float]) -> Interval:
    return Interval(float(np.mean(values)), float(np.min(values)), float(np.max(values)))


def score_groups(result: SetResult, groups: Mapping[str, Sequence[str]]) -> None:
    """Add to `result.groups` the mean, smallest and largest score of every group."""
    for name, members in groups.items():
        scores = [result.scores[member] for member in members]
        peak = recovery = None
        if result.kind == FIXED_SCENARIO:
            peak = _spread([s.peak.value for s in scores if s.peak is not None])
            recovery = _spread([s.recovery_s.value for s in scores if s.recovery_s is not None])
        result.groups[name] = GroupScores(
            members=tuple(members),
            rmse={
                phase: _spread([s.rmse[phase].value for s in scores]) for phase in result.phases
            },
            peak=peak,
            recovery_s=recovery,
        )


def verdict_pairs(verdicts: Mapping[str, Sequence[Sequence[str]]]) -> list[tuple[str, str]]:
    """Every pair the verdicts need, in order and once; the pairs must be compared too."""
    pairs: list[tuple[str, str]] = []
    for name, members in verdicts.items():
        if not members:
            raise ConfigError(f"verdict '{name}' needs at least one pair of methods")
        for pair in members:
            if len(pair) != 2:
                raise ConfigError(f"verdict '{name}': a pair names two methods, got {pair!r}")
            if (str(pair[0]), str(pair[1])) not in pairs:
                pairs.append((str(pair[0]), str(pair[1])))
    return pairs


def score_verdicts(result: SetResult, verdicts: Mapping[str, Sequence[Sequence[str]]]) -> None:
    """Add to `result.verdicts` the rule of docs/analiz_plani.md for every set of pairs, from
    the paired differences in `result.comparisons`."""
    found = {(c.first, c.second, c.phase): c.difference for c in result.comparisons}
    for name, members in verdicts.items():
        pairs = tuple((str(first), str(second)) for first, second in members)
        result.verdicts[name] = {}
        for phase in result.phases:
            differences = [found[(first, second, phase)] for first, second in pairs]
            if all(difference.high < 0.0 for difference in differences):
                outcome = BETTER
            elif all(difference.low > 0.0 for difference in differences):
                outcome = WORSE
            else:
                outcome = INDISTINGUISHABLE
            mean = float(np.mean([difference.value for difference in differences]))
            seconds = float(np.mean([result.scores[second].rmse[phase].value
                                     for _, second in pairs]))
            result.verdicts[name][phase] = Verdict(outcome, pairs, mean, 100.0 * mean / seconds)


def score_gap_closed(result: SetResult, baseline: str, bound: str) -> None:
    """Add to `result.gap_closed` the share of the gap between `baseline` and `bound` that
    every method and group closes, per phase (docs/analiz_plani.md):

        (RMSE of the baseline - RMSE of the method) / (RMSE of the baseline - RMSE of the bound)

    1 reaches the bound, 0 is no better than the baseline, a negative share is worse. A
    group counts with the mean RMSE of its members.
    """
    values = {name: {phase: interval.value for phase, interval in scores.rmse.items()}
              for name, scores in result.scores.items()}
    values.update({name: {phase: spread.value for phase, spread in group.rmse.items()}
                   for name, group in result.groups.items()})
    for name, rmse in values.items():
        result.gap_closed[name] = {
            phase: (values[baseline][phase] - rmse[phase])
            / (values[baseline][phase] - values[bound][phase])
            for phase in result.phases
        }


def sampling_interval(track_set: TrackSet) -> float:
    """The sampling interval T of a set, from its step times (step k is at (k + 1) T)."""
    times = np.asarray(track_set.times, dtype=float)
    dt_s = float(times[0])
    if not np.allclose(np.diff(times), dt_s) or dt_s <= 0.0:
        raise ValueError(f"set '{track_set.name}' is not sampled at a constant interval")
    return dt_s


def time_tracker(tracker: Tracker, track_set: TrackSet, settings: EvaluationSettings) -> float:
    """Median time per step of the tracker on one track of the set (docs/olcutler.md)."""
    track = settings.runtime_track
    one_track = np.ascontiguousarray(track_set.measurements[track : track + 1])
    alone = tracker.for_tracks(slice(track, track + 1))
    return time_per_step(
        lambda: alone.track(one_track),
        track_set.n_steps,
        settings.runtime_warmup,
        settings.runtime_repeats,
    )


def _check_pairs(
    pairs: Sequence[Sequence[str]], methods: Mapping[str, Any]
) -> list[tuple[str, str]]:
    checked = []
    for pair in pairs:
        if len(pair) != 2:
            raise ConfigError(f"a comparison names two methods, got {pair!r}")
        first, second = str(pair[0]), str(pair[1])
        unknown = [name for name in (first, second) if name not in methods]
        if unknown:
            raise ConfigError(f"comparison names unknown method(s): {', '.join(unknown)}")
        checked.append((first, second))
    return checked


def _scored_phases(masks: Mapping[str, BoolArray]) -> dict[str, BoolArray]:
    """The masks that select at least one step."""
    return {phase: mask for phase, mask in masks.items() if np.any(mask)}


def _compare(
    pairs: Sequence[tuple[str, str]],
    sums: Mapping[str, Mapping[str, TrackSums]],
    phases: Sequence[str],
    bootstrap: Bootstrap,
) -> list[Comparison]:
    return [
        Comparison(
            first, second, phase, bootstrap.rmse_difference(sums[first][phase], sums[second][phase])
        )
        for first, second in pairs
        for phase in phases
    ]


def _binned_rmse(
    squared: FloatArray, masks: Mapping[str, BoolArray], bootstrap: Bootstrap
) -> dict[str, Interval] | None:
    """RMSE of the steps of every mask, e.g. the bins of turn rates. A bin with few steps
    gets no interval (NaN ends) when some resamples draw none of its steps."""
    if not masks:
        return None
    with np.errstate(invalid="ignore", divide="ignore"):
        return {
            label: bootstrap.rmse(TrackSums.from_errors(squared, mask))
            for label, mask in masks.items()
        }


def score_random_set(
    track_set: TrackSet,
    trackers: Mapping[str, Tracker],
    settings: EvaluationSettings,
    pairs: Sequence[Sequence[str]] = (),
) -> SetResult:
    """Phase RMSE with intervals, run time, NEES and turn-aligned curves on a random set."""
    pairs = _check_pairs(pairs, trackers)
    scored = track_set.times > settings.burn_in_s
    masks = _scored_phases(label_masks(track_set.phases, PHASE_NAMES, scored))
    bootstrap = settings.bootstrap_for(track_set.n_tracks)
    offsets = np.arange(-settings.steps_before, settings.steps_after + 1)
    turns = track_set.turns
    complete = turns.complete
    started = turns.start_s > 0.0  # in data v2 a track may start in a turn, whose start it lacks
    result = SetResult(
        name=track_set.name,
        kind=RANDOM,
        n_tracks=track_set.n_tracks,
        n_steps=track_set.n_steps,
        dt_s=sampling_interval(track_set),
        phases=tuple(masks),
        details={
            "burn_in_s": settings.burn_in_s,
            "turns": len(turns),
            "complete_turns": int(np.count_nonzero(complete)),
            "turns_started_in_the_track": int(np.count_nonzero(started)),
        },
    )
    no_turn = np.zeros(track_set.turn_rates_dps.shape, dtype=bool)
    by_rate = settings.turn_rate_masks(track_set.turn_rates_dps, masks.get(TURN, no_turn))
    if by_rate:
        result.details["turn_rate_bins_steps"] = {
            label: int(np.count_nonzero(mask)) for label, mask in by_rate.items()
        }
    by_rate = _scored_phases(by_rate)
    sums: dict[str, dict[str, TrackSums]] = {}
    for name, tracker in trackers.items():
        covariances = None
        if tracker.reports_covariance:
            estimates, covariances = tracker.track_gaussian(track_set.measurements)
        else:
            estimates = tracker.track(track_set.measurements)
        squared = squared_position_error(estimates, track_set.states)
        sums[name] = {phase: TrackSums.from_errors(squared, mask) for phase, mask in masks.items()}
        consistency = None
        if covariances is not None:
            consistency = {
                phase: float(nees(estimates, covariances, track_set.states, mask).mean())
                for phase, mask in masks.items()
            }
        result.scores[name] = MethodScores(
            rmse={phase: bootstrap.rmse(phase_sums) for phase, phase_sums in sums[name].items()},
            runtime_s_per_step=time_tracker(tracker, track_set, settings),
            nees=consistency,
            rmse_by_turn_rate=_binned_rmse(squared, by_rate, bootstrap),
            track_rmse=np.sqrt(sums[name][OVERALL].squared_error / sums[name][OVERALL].count),
        )
        result.aligned[name] = {
            TURN_START: aligned_rmse(
                squared, turns.track[started], turns.first_step[started], offsets, scored
            ),
            TURN_END: aligned_rmse(
                squared, turns.track[complete], turns.last_step[complete], offsets, scored
            ),
        }
    result.comparisons = _compare(pairs, sums, result.phases, bootstrap)
    return result


def single_turn(track_set: TrackSet) -> tuple[float, float]:
    """Start and end of the one turn that every run of a fixed scenario flies."""
    turns = track_set.turns
    if len(turns) != track_set.n_tracks or not np.array_equal(
        turns.track, np.arange(track_set.n_tracks)
    ):
        raise ValueError(f"set '{track_set.name}' must have exactly one turn per run")
    start, end = float(turns.start_s[0]), float(turns.end_s[0])
    if not (np.all(turns.start_s == start) and np.all(turns.end_s == end)):
        raise ValueError(f"the runs of set '{track_set.name}' do not share one turn")
    return start, end


def score_fixed_scenario(
    track_set: TrackSet,
    trackers: Mapping[str, Tracker],
    reference: Tracker,
    settings: EvaluationSettings,
    pairs: Sequence[Sequence[str]] = (),
) -> SetResult:
    """Window RMSE, step RMSE curve, peak error and recovery time on the fixed scenario.

    The recovery threshold is the same for every method: `settings.threshold_factor` times
    the RMSE of the `reference` tracker before the turn.
    """
    pairs = _check_pairs(pairs, trackers)
    times = np.asarray(track_set.times, dtype=float)
    turn_start, turn_end = single_turn(track_set)
    burn_in = settings.fixed_burn_in_s
    scored = times > burn_in
    windows = single_turn_phases(times, turn_start, turn_end, burn_in)
    masks = _scored_phases({OVERALL: scored, **windows})
    bootstrap = settings.bootstrap_for(track_set.n_tracks)

    reference_errors = squared_position_error(
        reference.track(track_set.measurements), track_set.states
    )
    reference_before = TrackSums.from_errors(reference_errors, windows[BEFORE_TURN]).rmse
    threshold = settings.threshold_factor * reference_before

    def peak_of(curve: FloatArray) -> float:
        return float(np.max(curve[scored]))

    def recovery_of(curve: FloatArray) -> float:
        found = recovery_time(curve, times, turn_end, threshold, settings.consecutive_steps)
        return math.inf if found is None else found

    result = SetResult(
        name=track_set.name,
        kind=FIXED_SCENARIO,
        n_tracks=track_set.n_tracks,
        n_steps=track_set.n_steps,
        dt_s=sampling_interval(track_set),
        phases=tuple(masks),
        times=times,
        details={
            "burn_in_s": burn_in,
            "turn_start_s": turn_start,
            "turn_end_s": turn_end,
            "recovery_threshold_m": threshold,
            "reference_rmse_before_turn_m": reference_before,
            "threshold_factor": settings.threshold_factor,
            "consecutive_steps": settings.consecutive_steps,
        },
    )
    sums: dict[str, dict[str, TrackSums]] = {}
    for name, tracker in trackers.items():
        squared = squared_position_error(tracker.track(track_set.measurements), track_set.states)
        sums[name] = {phase: TrackSums.from_errors(squared, mask) for phase, mask in masks.items()}
        step = stepwise_rmse(squared)
        peak = peak_error(step, times, scored)
        result.scores[name] = MethodScores(
            rmse={phase: bootstrap.rmse(phase_sums) for phase, phase_sums in sums[name].items()},
            runtime_s_per_step=time_tracker(tracker, track_set, settings),
            peak=bootstrap.interval(*bootstrap.statistic(squared, peak_of)),
            peak_time_after_turn_start_s=peak.time_s - turn_start,
            recovery_s=bootstrap.interval(*bootstrap.statistic(squared, recovery_of)),
        )
        result.step_rmse[name] = step
    result.comparisons = _compare(pairs, sums, result.phases, bootstrap)
    return result
