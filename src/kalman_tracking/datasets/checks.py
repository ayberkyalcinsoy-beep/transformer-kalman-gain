"""Quality checks of a synthetic track set (PLAN.md, Faz 1: "Kalite kontrolleri" and
"Simülatörün doğrulanması").

Every check returns a CheckResult that carries the measured values behind its verdict, so
the numbers in the data card come straight from these functions.
"""

import math
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

import numpy as np

from kalman_tracking.datasets.labels import POST_TURN, STRAIGHT, TURN, label_phases
from kalman_tracking.datasets.storage import track_set_arrays
from kalman_tracking.datasets.synthetic import TrackSet
from kalman_tracking.datasets.timing import CLOCKS, Legs, bin_edges, hazard
from kalman_tracking.evaluation import rmse, squared_position_error
from kalman_tracking.filters import GaussianState, KalmanFilter
from kalman_tracking.models import MeasurementModel, MotionModel
from kalman_tracking.simulation import Radar
from kalman_tracking.simulation.maneuvers import STANDARD_GRAVITY_MPS2
from kalman_tracking.simulation.reference import integrate_midpoint
from kalman_tracking.simulation.stochastic import simulate_linear_gaussian
from kalman_tracking.state import POSITION


@dataclass(frozen=True)
class CheckResult:
    name: str
    passed: bool
    details: dict[str, Any] = field(default_factory=dict)


def check_trajectory_reference(track_set: TrackSet, tolerance_m: float = 0.01) -> CheckResult:
    """Closed-form positions against the independent midpoint integration, for every track."""
    times = np.concatenate([[0.0], track_set.times])
    worst, worst_track = 0.0, -1
    for track in range(track_set.n_tracks):
        reference = integrate_midpoint(
            track_set.segments.of_track(track),
            float(track_set.speeds_mps[track]),
            times,
            track_set.initial_states[track, :2],
            float(track_set.initial_headings_deg[track]),
        )
        stored = np.vstack([track_set.initial_states[track, :2], track_set.states[track, :, :2]])
        gap = float(np.max(np.linalg.norm(reference - stored, axis=1)))
        if gap > worst:
            worst, worst_track = gap, track
    return CheckResult(
        "trajectory_reference",
        worst < tolerance_m,
        {"max_gap_m": worst, "worst_track": worst_track, "tolerance_m": tolerance_m,
         "tracks": track_set.n_tracks},
    )


def check_geometry(track_set: TrackSet) -> CheckResult:
    """Constant speed; every turn is a circle of radius speed / rate around a fixed centre;
    heading change = rate x time; a positive rate turns left."""
    speed = np.linalg.norm(track_set.states[..., 2:], axis=-1)
    speed_error = float(np.max(np.abs(speed / track_set.speeds_mps[:, None] - 1.0)))
    turns = track_set.turns
    heading_error = centre_spread = 0.0
    wrong_direction = checked = 0
    for row in range(len(turns)):
        track = int(turns.track[row])
        first, last = int(turns.first_step[row]), int(turns.last_step[row])
        if last <= first:
            continue
        rate = math.radians(float(turns.turn_rate_dps[row]))
        position = track_set.states[track, first : last + 1, :2]
        velocity = track_set.states[track, first : last + 1, 2:]
        elapsed = track_set.times[first : last + 1] - track_set.times[first]
        heading = np.unwrap(np.arctan2(velocity[:, 1], velocity[:, 0]))
        turned = heading - heading[0] - rate * elapsed
        heading_error = max(heading_error, float(np.max(np.abs(turned))))
        centres = position + np.stack([-velocity[:, 1], velocity[:, 0]], axis=-1) / rate
        spread = np.linalg.norm(centres - centres[0], axis=1)
        centre_spread = max(centre_spread, float(np.max(spread)))
        cross = velocity[:-1, 0] * velocity[1:, 1] - velocity[:-1, 1] * velocity[1:, 0]
        wrong_direction += int(np.count_nonzero(np.sign(cross) != np.sign(rate)))
        checked += 1
    details = {
        "max_speed_error_relative": speed_error,
        "max_heading_error_rad": heading_error,
        "max_turn_centre_spread_m": centre_spread,
        "steps_turning_the_wrong_way": wrong_direction,
        "turns_checked": checked,
    }
    passed = (
        speed_error < 1e-12
        and heading_error < 1e-9
        and centre_spread < 1e-6
        and wrong_direction == 0
    )
    return CheckResult("geometry", passed, details)


def check_generator_limits(track_set: TrackSet, generator: Mapping[str, Any]) -> CheckResult:
    """Every track respects the ranges of its random-maneuver generator: speed, start, total
    duration, alternating legs, turn rates and the lateral-acceleration limit.

    With the leg ranges of data v1 (`turn_duration_s` in the config) a track starts with a
    straight leg or is one, and every leg lasts within its range (the last one may be cut).
    Data v2 has no ranges: a track may start in a turn, and any duration is possible.
    """
    tolerance = 1e-9
    ranged = "turn_duration_s" in generator
    max_accel = float(generator["max_lateral_accel_g"]) * STANDARD_GRAVITY_MPS2

    def outside(value: float, interval: Any) -> bool:
        return not interval[0] - tolerance <= value <= interval[1] + tolerance

    problems: Counter[str] = Counter()
    worst_accel = 0.0
    ranges = np.linalg.norm(track_set.initial_states[:, :2], axis=1)
    problems["speed"] = sum(outside(v, generator["speed_mps"]) for v in track_set.speeds_mps)
    problems["initial_range"] = sum(outside(r, generator["initial_range_m"]) for r in ranges)
    for track in range(track_set.n_tracks):
        legs = track_set.segments.of_track(track)
        speed = float(track_set.speeds_mps[track])
        total = sum(leg.duration_s for leg in legs)
        problems["total_duration"] += abs(total - generator["duration_s"]) > 1e-9 * total
        if ranged and len(legs) == 1:
            problems["single_leg_not_straight"] += legs[0].turn_rate_dps != 0.0
            continue
        if ranged:
            problems["first_leg"] += outside(legs[0].duration_s, generator["first_leg_s"])
        starts_turning = not ranged and legs[0].turn_rate_dps != 0.0
        for index, leg in enumerate(legs):
            is_last = index == len(legs) - 1
            turning = (index % 2 == 1) != starts_turning
            problems["legs_do_not_alternate"] += (leg.turn_rate_dps != 0.0) != turning
            if turning:
                rate = abs(leg.turn_rate_dps)
                worst_accel = max(worst_accel, speed * math.radians(rate))
                problems["turn_rate"] += outside(rate, generator["turn_rate_dps"])
                accel = speed * math.radians(rate)
                problems["lateral_acceleration"] += accel > max_accel * (1 + tolerance)
            if not ranged:
                continue
            limits = generator["turn_duration_s" if turning else "straight_leg_s"]
            if index > 0:
                too_long = leg.duration_s > limits[1] + tolerance
                too_short = not is_last and outside(leg.duration_s, limits)
                problems["leg_duration"] += too_long or too_short
    details = {
        "violations": {key: int(value) for key, value in sorted(problems.items())},
        "max_lateral_accel_mps2": worst_accel,
        "max_lateral_accel_g": worst_accel / STANDARD_GRAVITY_MPS2,
        "limit_g": float(generator["max_lateral_accel_g"]),
    }
    return CheckResult("generator_limits", sum(problems.values()) == 0, details)


def check_turn_share(
    track_set: TrackSet,
    straight_only_probability: float,
    share_range: tuple[float, float] = (0.30, 0.40),
    sigmas: float = 4.0,
) -> CheckResult:
    """Share of turn steps in the planned range; shares of straight-only tracks and of left
    turns close to their expected values (within `sigmas` binomial standard deviations)."""
    n_tracks, n_turns = track_set.n_tracks, len(track_set.turns)
    turn_share = float(np.mean(track_set.phases == TURN))
    turns_per_track = np.bincount(track_set.turns.track, minlength=n_tracks)
    straight_only = float(np.mean(turns_per_track == 0))
    p = straight_only_probability
    straight_only_limit = sigmas * math.sqrt(p * (1.0 - p) / n_tracks)
    left_share = float(np.mean(track_set.turns.turn_rate_dps > 0.0)) if n_turns else 0.5
    left_limit = sigmas * math.sqrt(0.25 / max(n_turns, 1))
    details = {
        "turn_step_share": turn_share,
        "planned_turn_step_share": list(share_range),
        "straight_only_share": straight_only,
        "straight_only_expected": p,
        "straight_only_allowed_deviation": straight_only_limit,
        "left_turn_share": left_share,
        "left_turn_allowed_deviation": left_limit,
    }
    passed = (
        share_range[0] <= turn_share <= share_range[1]
        and abs(straight_only - p) <= straight_only_limit
        and abs(left_share - 0.5) <= left_limit
    )
    return CheckResult("turn_share", passed, details)


def check_turn_timing(
    track_set: TrackSet,
    mean_straight_s: float,
    mean_turn_s: float,
    bin_s: float = 20.0,
    longest_bin_s: float = 120.0,
    sigmas: float = 4.0,
    min_expected: float = 10.0,
) -> CheckResult:
    """Data v2 (PLAN.md decision 17): the timing of the turns tells nothing about what comes
    next.

      - Tracks start in a turn with the long-run share of turning time,
        mean_turn / (mean_straight + mean_turn), within `sigmas` binomial standard deviations.
      - The mean duration of each kind of leg, estimated as the time spent in legs of that
        kind over the number of them that end, is the configured one within `sigmas`
        standard errors (mean / sqrt(ends)). For exponential durations this is the
        maximum-likelihood estimate, also with legs cut by the start or the end of a track.
      - The chance that a leg ends does not depend on how long it has lasted ("leg" clock,
        bins of `bin_s` seconds, the last one from `longest_bin_s` on) nor on how long the
        track has run ("track" clock): in every bin, the number of legs that end is the time
        at risk over the mean duration, within `sigmas` Poisson standard deviations. A bin
        in which fewer than `min_expected` ends are expected is reported and not tested.
    """
    legs = Legs.of(track_set)
    share = mean_turn_s / (mean_straight_s + mean_turn_s)
    n_tracks = track_set.n_tracks
    starts_in_turn = float(np.mean(legs.turning[legs.first]))
    start_limit = sigmas * math.sqrt(share * (1.0 - share) / n_tracks)
    passed = abs(starts_in_turn - share) <= start_limit
    details: dict[str, Any] = {
        "starts_in_turn_share": starts_in_turn,
        "starts_in_turn_expected": share,
        "starts_in_turn_allowed_deviation": start_limit,
    }
    duration = float(track_set.times[-1])
    edges = {
        "leg": bin_edges(bin_s, longest_bin_s, open_end=True),
        "track": bin_edges(bin_s, duration),
    }
    for kind, turning, mean in (("straight", False, mean_straight_s), ("turn", True, mean_turn_s)):
        mine = legs.turning == turning
        ends = int(np.count_nonzero(legs.ended[mine]))
        estimate = float(legs.duration_s[mine].sum()) / ends if ends else math.inf
        allowed = sigmas * mean / math.sqrt(max(ends, 1))
        passed = passed and abs(estimate - mean) <= allowed
        entry: dict[str, Any] = {
            "legs": int(np.count_nonzero(mine)),
            "ends": ends,
            "mean_s": estimate,
            "expected_mean_s": mean,
            "allowed_deviation_s": allowed,
        }
        for clock in CLOCKS:
            found = hazard(legs, turning, clock, edges[clock])
            expected = found.exposure_s / mean
            tested = expected >= min_expected
            z = (found.ends - expected) / np.sqrt(np.maximum(expected, 1e-12))
            passed = passed and bool(np.all(np.abs(z[tested]) <= sigmas))
            entry[clock] = {
                "bin_start_s": found.bin_start_s,
                "last_edge_s": None if math.isinf(found.last_edge_s) else found.last_edge_s,
                "time_at_risk_s": found.exposure_s,
                "ends": found.ends,
                "expected_ends": expected,
                "z": z,
                "tested": tested,
                "max_abs_z_tested": float(np.max(np.abs(z[tested]), initial=0.0)),
            }
        details[kind] = entry
    details["sigmas"] = sigmas
    return CheckResult("turn_timing", bool(passed), details)


def check_noise(track_set: TrackSet, noise_std_m: float, sigmas: float = 4.0) -> CheckResult:
    """Measurement errors: zero mean, the configured standard deviation, no correlation
    between the two axes or between consecutive steps (each within `sigmas` standard errors)."""
    errors = track_set.measurements - track_set.states[..., :2]
    flat = errors.reshape(-1, 2)
    count = len(flat)
    mean = flat.mean(axis=0)
    std = flat.std(axis=0, ddof=1)
    axis_correlation = float(np.corrcoef(flat.T)[0, 1])
    before, after = errors[:, :-1, :].reshape(-1, 2), errors[:, 1:, :].reshape(-1, 2)
    lag_correlation = [float(np.corrcoef(before[:, a], after[:, a])[0, 1]) for a in (0, 1)]
    limits = {
        "mean_m": sigmas * noise_std_m / math.sqrt(count),
        "std_relative": sigmas / math.sqrt(2.0 * count),
        "axis_correlation": sigmas / math.sqrt(count),
        "lag1_correlation": sigmas / math.sqrt(len(before)),
    }
    details = {
        "samples": count,
        "mean_m": mean.tolist(),
        "std_m": std.tolist(),
        "expected_std_m": noise_std_m,
        "axis_correlation": axis_correlation,
        "lag1_correlation": lag_correlation,
        "allowed": limits,
    }
    passed = (
        bool(np.all(np.abs(mean) <= limits["mean_m"]))
        and bool(np.all(np.abs(std / noise_std_m - 1.0) <= limits["std_relative"]))
        and abs(axis_correlation) <= limits["axis_correlation"]
        and all(abs(value) <= limits["lag1_correlation"] for value in lag_correlation)
    )
    return CheckResult("measurement_noise", passed, details)


def check_measurement_noise(
    track_set: TrackSet, model: MeasurementModel, sigmas: float = 4.0
) -> CheckResult:
    """Measurement errors of a sensor other than the position radar (`check_noise`), e.g.
    the range and bearing radar of Phase 7: the errors z - h(x), with the bearing wrapped,
    divided by the standard deviation of their component, have zero mean, unit standard
    deviation and no correlation between the components or between consecutive steps (each
    within `sigmas` standard errors)."""
    stds = np.sqrt(np.diag(model.noise_covariance))
    errors = model.residual(track_set.measurements, model.observe(track_set.states)) / stds
    dim = errors.shape[-1]
    flat = errors.reshape(-1, dim)
    count = len(flat)
    mean = flat.mean(axis=0)
    std = flat.std(axis=0, ddof=1)
    correlation = np.corrcoef(flat.T)
    between = [float(correlation[a, b]) for a in range(dim) for b in range(a + 1, dim)]
    before, after = errors[:, :-1, :].reshape(-1, dim), errors[:, 1:, :].reshape(-1, dim)
    lag_correlation = [float(np.corrcoef(before[:, a], after[:, a])[0, 1]) for a in range(dim)]
    limits = {
        "mean_in_stds": sigmas / math.sqrt(count),
        "std_relative": sigmas / math.sqrt(2.0 * count),
        "component_correlation": sigmas / math.sqrt(count),
        "lag1_correlation": sigmas / math.sqrt(len(before)),
    }
    details = {
        "samples": count,
        "expected_std": stds.tolist(),
        "mean_in_stds": mean.tolist(),
        "std_relative_to_expected": std.tolist(),
        "component_correlation": between,
        "lag1_correlation": lag_correlation,
        "allowed": limits,
    }
    passed = (
        bool(np.all(np.abs(mean) <= limits["mean_in_stds"]))
        and bool(np.all(np.abs(std - 1.0) <= limits["std_relative"]))
        and all(abs(value) <= limits["component_correlation"] for value in between)
        and all(abs(value) <= limits["lag1_correlation"] for value in lag_correlation)
    )
    return CheckResult("measurement_noise", passed, details)


def check_same_tracks(
    track_sets: Mapping[str, TrackSet], others: Mapping[str, TrackSet]
) -> CheckResult:
    """Each set flies exactly the tracks of the set of another data version it is paired
    with (`others`, by the name of the set here): every array but the measurements (times,
    true states, labels, turn rates, speeds, the segment and turn tables) is equal. The range
    and bearing sets of Phase 7 are the tracks of data v2 measured by another radar
    (PLAN.md, Faz 7)."""
    pairs: dict[str, dict[str, Any]] = {}
    for name, other in others.items():
        if name not in track_sets:
            continue
        own, theirs = track_set_arrays(track_sets[name]), track_set_arrays(other)
        differing = [
            key
            for key in own
            if key not in ("metadata", "measurements")
            and (key not in theirs or not np.array_equal(own[key], theirs[key]))
        ]
        pairs[name] = {
            "other_set": other.name,
            "tracks": track_sets[name].n_tracks,
            "tracks_of_other_set": other.n_tracks,
            "differing_arrays": differing,
            "passed": track_sets[name].n_tracks == other.n_tracks and not differing,
        }
    return CheckResult(
        "same_tracks_as_other_version",
        bool(pairs) and all(pair["passed"] for pair in pairs.values()),
        {"pairs": pairs},
    )


def check_matched_model(
    motion: MotionModel,
    measurement: MeasurementModel,
    initial: GaussianState,
    n_tracks: int,
    n_steps: int,
    rng: np.random.Generator,
    alternatives: Mapping[str, MotionModel] | None = None,
    nees_tolerance: float = 0.02,
    step_nees_tolerance: float = 0.10,
    rmse_tolerance: float = 0.05,
) -> CheckResult:
    """Matched-model test: the Kalman filter on tracks drawn from its own linear-Gaussian
    model and measured by the simulated radar.

    On such data the Kalman filter is the optimal estimator, so
      - its normalised estimation error squared (NEES, e^T P^-1 e) averages the state
        dimension: overall within `nees_tolerance`, at every step within
        `step_nees_tolerance` (relative);
      - the position RMSE it reaches at the last step is the one its covariance promises,
        within `rmse_tolerance` (relative);
      - filters that assume one of the `alternatives` motion models do worse.
    A failure points to an error in the simulation, the radar or the filter.
    """
    truth = simulate_linear_gaussian(
        motion, initial.mean, initial.covariance, n_tracks, n_steps, rng
    )
    measurements = Radar(measurement).measure(truth, rng)
    kalman = KalmanFilter(motion, measurement)
    estimates = np.empty_like(truth)
    nees = np.empty((n_steps, n_tracks))
    state = initial
    for step in range(n_steps):
        state, _ = kalman.update(kalman.predict(state), measurements[:, step])
        error = state.mean - truth[:, step]
        inverse = np.linalg.inv(state.covariance)
        nees[step] = np.einsum("...i,...ij,...j->...", error, inverse, error)
        estimates[:, step] = state.mean
    dim = motion.state_dim
    measured = math.sqrt(float(np.mean(np.sum(error[:, POSITION] ** 2, axis=1))))
    position_variance = np.trace(state.covariance[..., POSITION, POSITION], axis1=-2, axis2=-1)
    promised = math.sqrt(float(np.mean(position_variance)))
    rmse_m = {"matched": rmse(squared_position_error(estimates, truth))}
    for name, alternative in (alternatives or {}).items():
        other = KalmanFilter(alternative, measurement).estimate(measurements, initial)
        rmse_m[name] = rmse(squared_position_error(other, truth))
    step_means = nees.mean(axis=1)
    details = {
        "tracks": n_tracks,
        "steps": n_steps,
        "state_dim": dim,
        "nees_mean": float(nees.mean()),
        "nees_step_mean_range": [float(step_means.min()), float(step_means.max())],
        "last_step_rmse_measured_m": measured,
        "last_step_rmse_promised_m": promised,
        "rmse_m": rmse_m,
        "tolerances": {
            "nees_mean_relative": nees_tolerance,
            "nees_step_mean_relative": step_nees_tolerance,
            "rmse_relative": rmse_tolerance,
        },
    }
    passed = (
        abs(nees.mean() / dim - 1.0) <= nees_tolerance
        and bool(np.all(np.abs(step_means / dim - 1.0) <= step_nees_tolerance))
        and abs(measured / promised - 1.0) <= rmse_tolerance
        and all(rmse_m["matched"] < value for name, value in rmse_m.items() if name != "matched")
    )
    return CheckResult("matched_model", passed, details)


def check_labels(track_set: TrackSet) -> CheckResult:
    """Per-step turn rates, phase labels and the turn table agree with the segment table."""
    times = track_set.times
    window = float(track_set.metadata["post_turn_window_s"])
    turns = track_set.turns
    mismatch: Counter[str] = Counter()
    rows = 0
    for track in range(track_set.n_tracks):
        legs = track_set.segments.of_track(track)
        windows = track_set.segments.turns_of_track(track)
        ends = np.cumsum([leg.duration_s for leg in legs])
        index = np.minimum(np.searchsorted(ends, times, side="left"), len(legs) - 1)
        rates = np.array([leg.turn_rate_dps for leg in legs])[index]
        mismatch["turn_rate"] += int(np.count_nonzero(rates != track_set.turn_rates_dps[track]))
        labels = label_phases(times, windows, window)
        mismatch["phase"] += int(np.count_nonzero(labels != track_set.phases[track]))
        mine = np.flatnonzero(turns.track == track)
        rows += len(mine)
        if len(mine) != len(windows):
            mismatch["turn_rows"] += 1
            continue
        for row, turn in zip(mine, windows, strict=True):
            first = int(np.searchsorted(times, turn.start_s, side="right"))
            last = int(np.searchsorted(times, turn.end_s, side="right")) - 1
            mismatch["turn_rows"] += (
                turns.start_s[row] != turn.start_s
                or turns.end_s[row] != turn.end_s
                or turns.turn_rate_dps[row] != turn.turn_rate_dps
                or turns.first_step[row] != first
                or turns.last_step[row] != last
                or bool(turns.complete[row]) != (turn.end_s < times[-1] - 1e-9)
            )
    mismatch["turn_label_vs_rate"] = int(
        np.count_nonzero((track_set.phases == TURN) != (track_set.turn_rates_dps != 0.0))
    )
    mismatch["unknown_label"] = int(
        np.count_nonzero(~np.isin(track_set.phases, [STRAIGHT, TURN, POST_TURN]))
    )
    mismatch["table_rows"] = int(rows != len(turns))
    details = {"mismatches": {key: int(value) for key, value in sorted(mismatch.items())}}
    return CheckResult("labels", sum(mismatch.values()) == 0, details)


def check_distinct(
    track_sets: Mapping[str, TrackSet], extends: Mapping[str, str] | None = None
) -> CheckResult:
    """No seed is used by two sets and no track appears twice, within a set or across sets.

    A track is identified by its speed and initial state. The fixed scenario repeats one
    trajectory on purpose, so repeats inside such a set are allowed. A set that extends
    another (`extends`: set -> the set it extends) shares that set's seed and first tracks
    on purpose; `check_extensions` checks that those tracks are the same.
    """
    extends = dict(extends or {})
    family = {name: extends.get(name, name) for name in track_sets}
    owners: dict[int, list[str]] = {}
    for name, track_set in track_sets.items():
        owners.setdefault(int(track_set.metadata["seed"]), []).append(name)
    shared_seeds = {
        str(seed): names
        for seed, names in owners.items()
        if len({family[name] for name in names}) > 1
    }

    fingerprints: dict[str, set[bytes]] = {}
    repeats_inside: dict[str, int] = {}
    for name, track_set in track_sets.items():
        keys = [
            np.concatenate([[track_set.speeds_mps[i]], track_set.initial_states[i]]).tobytes()
            for i in range(track_set.n_tracks)
        ]
        fingerprints[name] = set(keys)
        fixed = track_set.metadata.get("spec", {}).get("generator", {}).get("type") == "fixed"
        repeats_inside[name] = 0 if fixed else track_set.n_tracks - len(fingerprints[name])
    names = list(track_sets)
    shared_tracks = {
        f"{a} & {b}": len(fingerprints[a] & fingerprints[b])
        for i, a in enumerate(names)
        for b in names[i + 1 :]
        if family[a] != family[b] and fingerprints[a] & fingerprints[b]
    }
    details = {
        "sets": names,
        "extended_sets": {name: parent for name, parent in extends.items() if name in names},
        "shared_seeds": shared_seeds,
        "tracks_shared_between_sets": shared_tracks,
        "repeated_tracks_inside_sets": {k: v for k, v in repeats_inside.items() if v},
    }
    passed = not shared_seeds and not shared_tracks and not any(repeats_inside.values())
    return CheckResult("distinct_sets", passed, details)


def _starts_with(larger: TrackSet, smaller: TrackSet) -> dict[str, Any]:
    """Whether `larger` has more tracks and its first tracks are exactly `smaller`."""
    more = larger.n_tracks > smaller.n_tracks
    differing = []
    if more:
        head = track_set_arrays(larger.head(smaller.n_tracks))
        own = track_set_arrays(smaller)
        differing = [
            key for key in own if key != "metadata" and not np.array_equal(head[key], own[key])
        ]
    return {
        "tracks": larger.n_tracks,
        "tracks_of_extended_set": smaller.n_tracks,
        "differing_arrays": differing,
        "passed": more and not differing,
    }


def check_extensions(track_sets: Mapping[str, TrackSet], extends: Mapping[str, str]) -> CheckResult:
    """A set that extends another starts with exactly the other set and has more tracks.

    Every array of the smaller set (times, true states, measurements, labels, turn rates,
    speeds, the segment and turn tables) must equal the first tracks of the larger set.
    A pair whose smaller set is not loaded is listed and not compared. Sets that extend the
    same set have its seed, so each also starts with the ones of them that have fewer tracks
    (`same_parent`, e.g. train_60k with train_30k); they are compared when loaded.
    """
    pairs: dict[str, dict[str, Any]] = {}
    not_compared: dict[str, str] = {}
    for name, parent in extends.items():
        if name not in track_sets:
            continue
        if parent not in track_sets:
            not_compared[name] = parent
            continue
        pairs[name] = {"extends": parent, **_starts_with(track_sets[name], track_sets[parent])}
    same_parent: dict[str, dict[str, Any]] = {}
    for parent in sorted(set(extends.values())):
        loaded = sorted(
            (name for name, of in extends.items() if of == parent and name in track_sets),
            key=lambda name: track_sets[name].n_tracks,
        )
        for index, smaller in enumerate(loaded):
            for larger in loaded[index + 1 :]:
                same_parent[f"{larger} / {smaller}"] = {
                    "extends": parent,
                    **_starts_with(track_sets[larger], track_sets[smaller]),
                }
    details = {"pairs": pairs, "same_parent": same_parent, "not_compared": not_compared}
    passed = all(pair["passed"] for pair in [*pairs.values(), *same_parent.values()])
    return CheckResult("extended_sets", passed, details)


def _spread(values: np.ndarray) -> dict[str, float]:
    if len(values) == 0:
        return {}
    return {
        "min": float(np.min(values)),
        "mean": float(np.mean(values)),
        "max": float(np.max(values)),
    }


def summarize(track_set: TrackSet) -> dict[str, Any]:
    """Descriptive statistics of a set, for the data card.

    The turn durations and heading changes are those of the turns seen whole
    (`TurnTable.seen_whole`); the start of the first turn is given for the tracks that start
    straight. A turn between two steps starts and ends between two step times, so no step is
    labelled as turning (it may happen in data v2, whose turns can be short).
    """
    turns = track_set.turns
    n_tracks = track_set.n_tracks
    turns_per_track = np.bincount(turns.track, minlength=n_tracks)
    rates = np.abs(turns.turn_rate_dps)
    lateral_g = track_set.speeds_mps[turns.track] * np.radians(rates) / STANDARD_GRAVITY_MPS2
    whole = turns.seen_whole
    durations = (turns.end_s - turns.start_s)[whole]
    heading_change = rates[whole] * durations
    # the first turn of each track, of the tracks that start straight (rows are in time order)
    _, first_rows = np.unique(turns.track, return_index=True)
    first_turn = turns.start_s[first_rows]
    first_turn = first_turn[first_turn > 0.0]
    in_turn = np.zeros(n_tracks, dtype=bool)
    in_turn[turns.track[turns.start_s <= 0.0]] = True
    distance = np.linalg.norm(track_set.states[..., :2], axis=-1).min(axis=1)
    phases = track_set.phases
    spec = track_set.metadata.get("spec", {})
    return {
        "tracks": n_tracks,
        "steps": track_set.n_steps,
        "sampling_interval_s": float(track_set.metadata["sampling_interval_s"]),
        "duration_s": float(track_set.times[-1]),
        "noise_std_m": spec.get("radar", {}).get("noise_std_m"),
        "speed_mps": _spread(track_set.speeds_mps),
        "turns": len(turns),
        "turns_per_track": {
            "mean": float(turns_per_track.mean()),
            "max": int(turns_per_track.max()),
        },
        "tracks_by_turn_count": np.bincount(turns_per_track).tolist(),  # index: turns
        "straight_only_share": float(np.mean(turns_per_track == 0)),
        "starts_in_turn_share": float(np.mean(in_turn)),
        "left_turn_share": float(np.mean(turns.turn_rate_dps > 0.0)) if len(turns) else None,
        "turn_rate_dps": _spread(rates),
        "complete_turn_duration_s": _spread(durations),
        "heading_change_deg": _spread(heading_change),
        "turns_over_full_circle": int(np.count_nonzero(heading_change > 360.0)),
        "turns_between_two_steps": int(np.count_nonzero(turns.first_step > turns.last_step)),
        "turns_cut_by_track_end": int(np.count_nonzero(~turns.complete)),
        "lateral_accel_g": _spread(lateral_g),
        "first_turn_start_s": _spread(first_turn),
        "step_share": {
            "straight": float(np.mean(phases == STRAIGHT)),
            "turn": float(np.mean(phases == TURN)),
            "post_turn": float(np.mean(phases == POST_TURN)),
        },
        "initial_range_km": _spread(np.linalg.norm(track_set.initial_states[:, :2], axis=1) / 1e3),
        "closest_approach_to_radar_km": _spread(distance / 1e3),
    }
