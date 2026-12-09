"""Composition root: the only place where concrete classes are chosen from configuration."""

from collections.abc import Mapping, Sequence
from typing import Any

import numpy as np

from kalman_tracking.datasets import DatasetSpec, TrackSet
from kalman_tracking.experiments.config import ConfigError, merge_specs, require
from kalman_tracking.experiments.preliminary import PreliminaryExperiment
from kalman_tracking.experiments.registry import Registry
from kalman_tracking.filters import (
    FixedGainFilter,
    Initializer,
    InteractingMultipleModel,
    KalmanFilter,
    RangeScaledGainFilter,
    StateEstimator,
    Tracker,
    TwoPointInitializer,
    known_maneuver_filter,
    measurement_matrix,
    sojourn_transition_matrix,
    stationary_distribution,
    steady_state_gain,
)
from kalman_tracking.learned import (
    FeatureScales,
    GainNetwork,
    GRUGainNetwork,
    KalmanNetFeatures,
    LearnedGainEstimator,
    LearnedGainFilter,
    RangeBearingFeatures,
    RangeBearingGainFilter,
    RangeBearingScales,
    TransformerGainNetwork,
    read_checkpoint,
)
from kalman_tracking.models import (
    ConstantVelocity,
    CoordinatedTurn,
    MeasurementModel,
    MotionModel,
    PositionMeasurement,
    RangeBearingMeasurement,
)
from kalman_tracking.simulation import (
    FixedScenarioGenerator,
    MemorylessManeuverGenerator,
    Radar,
    RandomManeuverGenerator,
    Segment,
    TrajectoryGenerator,
)

MOTION_MODELS: Registry[MotionModel] = Registry("motion model")
MEASUREMENT_MODELS: Registry[MeasurementModel] = Registry("measurement model")
TRAJECTORY_GENERATORS: Registry[TrajectoryGenerator] = Registry("trajectory generator")
ESTIMATORS: Registry[StateEstimator] = Registry("estimator")
# Estimators that know the truth of the tracks they filter, built for one set at a time.
SET_ESTIMATORS: Registry[StateEstimator] = Registry("estimator that knows its tracks")
INITIALIZERS: Registry[Initializer] = Registry("initializer")
NETWORKS: Registry[GainNetwork] = Registry("gain network")
GAIN_FORMS = ("correction", "direct")  # K = K0 + dK, or K = dK (build_learned_filter)


@MOTION_MODELS.register("constant_velocity")
def _constant_velocity(*, accel_std_mps2: float, dt_s: float) -> MotionModel:
    return ConstantVelocity(dt_s=dt_s, accel_std_mps2=accel_std_mps2)


@MOTION_MODELS.register("coordinated_turn")
def _coordinated_turn(*, turn_rate_dps: float, accel_std_mps2: float, dt_s: float) -> MotionModel:
    return CoordinatedTurn(dt_s=dt_s, turn_rate_dps=turn_rate_dps, accel_std_mps2=accel_std_mps2)


@MEASUREMENT_MODELS.register("position")
def _position(*, noise_std_m: float) -> MeasurementModel:
    return PositionMeasurement(noise_std_m=noise_std_m)


@MEASUREMENT_MODELS.register("range_bearing")
def _range_bearing(*, range_std_m: float, bearing_std_deg: float) -> MeasurementModel:
    return RangeBearingMeasurement(range_std_m=range_std_m, bearing_std_deg=bearing_std_deg)


@TRAJECTORY_GENERATORS.register("fixed")
def _fixed_scenario(
    *,
    sampling_interval_s: float,
    speed_mps: float,
    segments: Sequence[Mapping[str, float]],
    initial_position_m: Sequence[float] = (0.0, 0.0),
    initial_heading_deg: float = 0.0,
) -> TrajectoryGenerator:
    try:
        flown = [Segment(**segment) for segment in segments]
    except TypeError as error:
        raise ConfigError(f"invalid segment in the scenario: {error}") from error
    return FixedScenarioGenerator(
        segments=flown,
        speed_mps=speed_mps,
        dt_s=sampling_interval_s,
        initial_position_m=(float(initial_position_m[0]), float(initial_position_m[1])),
        initial_heading_deg=initial_heading_deg,
    )


@TRAJECTORY_GENERATORS.register("random_maneuver")
def _random_maneuver(
    *,
    sampling_interval_s: float,
    duration_s: float,
    speed_mps: Sequence[float],
    turn_rate_dps: Sequence[float],
    turn_duration_s: Sequence[float],
    first_leg_s: Sequence[float],
    straight_leg_s: Sequence[float],
    straight_only_probability: float,
    max_lateral_accel_g: float,
    initial_range_m: Sequence[float],
) -> TrajectoryGenerator:
    return RandomManeuverGenerator(
        duration_s=duration_s,
        dt_s=sampling_interval_s,
        speed_mps=speed_mps,
        turn_rate_dps=turn_rate_dps,
        turn_duration_s=turn_duration_s,
        first_leg_s=first_leg_s,
        straight_leg_s=straight_leg_s,
        straight_only_probability=straight_only_probability,
        max_lateral_accel_g=max_lateral_accel_g,
        initial_range_m=initial_range_m,
    )


@TRAJECTORY_GENERATORS.register("memoryless_maneuver")
def _memoryless_maneuver(
    *,
    sampling_interval_s: float,
    duration_s: float,
    speed_mps: Sequence[float],
    turn_rate_dps: Sequence[float],
    mean_straight_s: float,
    mean_turn_s: float,
    max_lateral_accel_g: float,
    initial_range_m: Sequence[float],
) -> TrajectoryGenerator:
    return MemorylessManeuverGenerator(
        duration_s=duration_s,
        dt_s=sampling_interval_s,
        speed_mps=speed_mps,
        turn_rate_dps=turn_rate_dps,
        mean_straight_s=mean_straight_s,
        mean_turn_s=mean_turn_s,
        max_lateral_accel_g=max_lateral_accel_g,
        initial_range_m=initial_range_m,
    )


@ESTIMATORS.register("kalman")
def _kalman(
    *, motion: Mapping[str, Any], dt_s: float, measurement: MeasurementModel
) -> StateEstimator:
    return KalmanFilter(MOTION_MODELS.build(motion, dt_s=dt_s), measurement)


@ESTIMATORS.register("imm")
def _imm(
    *,
    modes: Sequence[Mapping[str, Any]],
    dt_s: float,
    measurement: MeasurementModel,
    transition_matrix: Sequence[Sequence[float]] | None = None,
    sojourn_s: Sequence[float] | None = None,
    exit_probabilities: Sequence[Sequence[float]] | None = None,
    initial_mode_probabilities: Sequence[float] | None = None,
) -> StateEstimator:
    """IMM over Kalman filters, one per motion model in `modes`.

    The mode switching is given either per step, as `transition_matrix`, or in seconds, as
    the mean time `sojourn_s` spent in each mode (with optional `exit_probabilities`; see
    `sojourn_transition_matrix`). The second form holds for every sampling interval. Without
    `initial_mode_probabilities` the chain starts from its stationary distribution.
    """
    if (transition_matrix is None) == (sojourn_s is None):
        raise ConfigError("an imm needs exactly one of 'transition_matrix' and 'sojourn_s'")
    if transition_matrix is not None and exit_probabilities is not None:
        raise ConfigError("'exit_probabilities' belongs with 'sojourn_s', not 'transition_matrix'")
    mode_filters = [
        KalmanFilter(MOTION_MODELS.build(mode, dt_s=dt_s), measurement) for mode in modes
    ]
    if transition_matrix is not None:
        transition = np.array(transition_matrix, dtype=float)
    else:
        assert sojourn_s is not None
        transition = sojourn_transition_matrix(sojourn_s, dt_s, exit_probabilities)
    initial = (
        stationary_distribution(transition)
        if initial_mode_probabilities is None
        else np.array(initial_mode_probabilities, dtype=float)
    )
    return InteractingMultipleModel(mode_filters, transition, initial)


@ESTIMATORS.register("fixed_gain_kalman")
def _fixed_gain_kalman(
    *, motion: Mapping[str, Any], dt_s: float, measurement: MeasurementModel
) -> StateEstimator:
    """Kalman filter that uses the settled gain of `motion` from the first step on: the
    learned filters before training (K0)."""
    model = MOTION_MODELS.build(motion, dt_s=dt_s)
    return FixedGainFilter(model, measurement, steady_state_gain(model, measurement))


@ESTIMATORS.register("range_scaled_gain")
def _range_scaled_gain(
    *, motion: Mapping[str, Any], dt_s: float, measurement: MeasurementModel
) -> StateEstimator:
    """The constant-velocity filter whose gain is set at every step for the predicted
    distance from the radar: the learned filters of the range and bearing stage before
    training (K0; PLAN.md, Faz 7). `motion` is a constant-velocity model."""
    if motion.get("type") != "constant_velocity":
        raise ConfigError("a range-scaled gain needs a constant_velocity motion model")
    if not isinstance(measurement, RangeBearingMeasurement):
        raise ConfigError("a range-scaled gain needs the range_bearing measurement model")
    return RangeScaledGainFilter(float(motion["accel_std_mps2"]), dt_s, measurement)


@SET_ESTIMATORS.register("known_maneuvers")
def _known_maneuvers(
    *, accel_std_mps2: float, track_set: TrackSet, measurement: MeasurementModel
) -> StateEstimator:
    """The upper-bound reference of PLAN.md, Faz 5 (decision 20): a Kalman filter that knows
    the legs every track of the set flies, so when each turn starts and ends and its rate.
    `accel_std_mps2` is its process noise, chosen on the validation set."""
    legs = [track_set.segments.of_track(track) for track in range(track_set.n_tracks)]
    return known_maneuver_filter(legs, track_set.times, float(accel_std_mps2), measurement)


@NETWORKS.register("gru")
def _gru(*, hidden_size: int, n_features: int, n_outputs: int, layers: int = 1) -> GainNetwork:
    return GRUGainNetwork(
        n_features=n_features, n_outputs=n_outputs, hidden_size=int(hidden_size), layers=int(layers)
    )


@NETWORKS.register("transformer")
def _transformer(
    *,
    d_model: int,
    layers: int,
    heads: int,
    window: int,
    n_features: int,
    n_outputs: int,
    feedforward: int | None = None,
) -> GainNetwork:
    return TransformerGainNetwork(
        n_features=n_features,
        n_outputs=n_outputs,
        d_model=int(d_model),
        layers=int(layers),
        heads=int(heads),
        window=int(window),
        feedforward=None if feedforward is None else int(feedforward),
    )


def build_learned_filter(
    spec: Mapping[str, Any], dt_s: float, measurement: MeasurementModel
) -> LearnedGainFilter | RangeBearingGainFilter:
    """The learned filter of a `model` config section, for tracks sampled every `dt_s` s.

    `base` is the motion model of the filter's prediction; K0 is the settled Kalman gain of
    that model with the filters' measurement model (PLAN.md, decision 12). `features` holds
    the scales of the features and `network` the gain network. A new network has random
    weights (from the torch seed) and a zero last layer.

    `gain` is "correction" (the default: K = K0 + dK) or "direct", for the ablation of
    PLAN.md, Faz 5: K0 is zero and the network gives the whole gain, K = dK. Everything else
    is the same, so a new direct filter starts with a zero gain.

    With the range and bearing measurement (Phase 7) it is the filter of
    `learned.range_bearing`; its K0 is set at every step for the predicted distance, the
    features need `distance_scale_m` too, and `fade_distance_m` is where dK fades out near
    the radar.
    """
    where = "the model config"
    form = str(spec.get("gain", "correction"))
    if form not in GAIN_FORMS:
        raise ConfigError(f"model gain '{form}' unknown; known: {', '.join(GAIN_FORMS)}")
    base = MOTION_MODELS.build(require(spec, "base", where), dt_s=dt_s)
    scales = require(spec, "features", where)
    state_scales = FeatureScales(
        position_m=float(require(scales, "position_scale_m", "model.features")),
        velocity_mps=float(require(scales, "velocity_scale_mps", "model.features")),
    )
    if isinstance(measurement, RangeBearingMeasurement):
        return _range_bearing_filter(spec, form, base, state_scales, dt_s, measurement)
    if "fade_distance_m" in spec:
        raise ConfigError("fade_distance_m is for the range and bearing filter only")
    features = KalmanNetFeatures(state_scales)
    gain = steady_state_gain(base, measurement)
    if form == "direct":
        gain = np.zeros_like(gain)
    network = NETWORKS.build(
        require(spec, "network", where), n_features=features.n_features, n_outputs=gain.size
    )
    return LearnedGainFilter(
        base.transition_matrix,
        measurement_matrix(measurement, base.state_dim),
        gain,
        dt_s,
        features,
        network,
    )


def _range_bearing_filter(
    spec: Mapping[str, Any],
    form: str,
    base: MotionModel,
    state_scales: FeatureScales,
    dt_s: float,
    measurement: RangeBearingMeasurement,
) -> RangeBearingGainFilter:
    """The learned filter of the range and bearing stage (PLAN.md, Faz 7, design 4)."""
    motion = require(spec, "base", "the model config")
    if motion.get("type") != "constant_velocity" or form != "correction":
        raise ConfigError(
            "with range and bearing the model needs a constant_velocity base and the gain "
            "K = K0 + dK"
        )
    features = RangeBearingFeatures(
        RangeBearingScales(
            state=state_scales,
            distance_m=float(
                require(require(spec, "features", "the model config"), "distance_scale_m", "model.features")
            ),
        )
    )
    network = NETWORKS.build(
        require(spec, "network", "the model config"), n_features=features.n_features, n_outputs=8
    )
    return RangeBearingGainFilter(
        base.transition_matrix,
        float(motion["accel_std_mps2"]),
        dt_s,
        measurement.range_std_m,
        measurement.bearing_std_rad,
        features,
        network,
        float(require(spec, "fade_distance_m", "the model config")),
    )


@ESTIMATORS.register("learned_gain")
def _learned_gain(
    *, checkpoint: str, dt_s: float, measurement: MeasurementModel
) -> StateEstimator:
    """A trained learned-gain filter from its checkpoint file. F, H and K0 are rebuilt for
    the sampling interval of the set and the filters' measurement model."""
    content = read_checkpoint(checkpoint)
    model = build_learned_filter(content["model"], dt_s, measurement)
    model.load_state_dict(content["state_dict"])
    return LearnedGainEstimator(model)


@INITIALIZERS.register("two_point")
def _two_point(*, measurement: MeasurementModel, dt_s: float) -> Initializer:
    return TwoPointInitializer(measurement=measurement, dt_s=dt_s)


def set_measurement_model(track_set: TrackSet) -> MeasurementModel:
    """The sensor that measured a set, from the radar entry of its specification."""
    radar = (track_set.metadata.get("spec") or {}).get("radar")
    if radar is None:
        raise ConfigError(f"set '{track_set.name}' does not record its radar")
    return MEASUREMENT_MODELS.build(radar)


def build_trackers(
    methods: Mapping[str, Mapping[str, Any]],
    measurement: Mapping[str, Any],
    initialization: Mapping[str, Any],
    dt_s: float,
    track_set: TrackSet | None = None,
) -> dict[str, Tracker]:
    """Build every method of an experiment, by name, for tracks sampled every `dt_s` seconds.

    All methods assume the same measurement model and start in the same way, except the
    estimators that know the truth of their tracks (`SET_ESTIMATORS`, the upper-bound
    reference): they are built for `track_set`, and they also know the set's true
    measurement noise, which their start uses too (docs/analiz_plani.md).
    """
    measurement_model = MEASUREMENT_MODELS.build(measurement)
    initializer = INITIALIZERS.build(initialization, measurement=measurement_model, dt_s=dt_s)
    trackers = {}
    for name, spec in methods.items():
        try:
            if isinstance(spec, Mapping) and spec.get("type") in SET_ESTIMATORS.names:
                if track_set is None:
                    raise ConfigError("it knows the tracks of a set and needs one to be built")
                true_model = set_measurement_model(track_set)
                trackers[name] = Tracker(
                    SET_ESTIMATORS.build(spec, track_set=track_set, measurement=true_model),
                    INITIALIZERS.build(initialization, measurement=true_model, dt_s=dt_s),
                )
                continue
            estimator = ESTIMATORS.build(spec, dt_s=dt_s, measurement=measurement_model)
        except (TypeError, ValueError) as error:  # ConfigError is a ValueError
            raise ConfigError(f"method '{name}': {error}") from error
        trackers[name] = Tracker(estimator, initializer)
    return trackers


def build_preliminary_experiment(config: Mapping[str, Any]) -> PreliminaryExperiment:
    """Build the preliminary simulation of the proposal from its configuration."""
    scenario = require(config, "scenario")
    dt_s = float(require(scenario, "sampling_interval_s", "scenario"))
    filter_model = MEASUREMENT_MODELS.build(require(config, "filter_measurement_model"))
    initial = require(config, "initial_state")
    position_variance = float(require(initial, "position_std_m", "initial_state")) ** 2
    velocity_variance = float(require(initial, "velocity_std_mps", "initial_state")) ** 2
    evaluation = require(config, "evaluation")
    recovery = require(evaluation, "recovery", "evaluation")
    return PreliminaryExperiment(
        generator=TRAJECTORY_GENERATORS.build(scenario),
        radar=Radar(MEASUREMENT_MODELS.build(require(config, "radar"))),
        estimators={
            name: ESTIMATORS.build(spec, dt_s=dt_s, measurement=filter_model)
            for name, spec in require(config, "estimators").items()
        },
        initial_covariance=np.diag(
            [position_variance, position_variance, velocity_variance, velocity_variance]
        ),
        monte_carlo_runs=int(require(config, "monte_carlo_runs")),
        seed=int(require(config, "seed")),
        burn_in_s=float(require(evaluation, "burn_in_s", "evaluation")),
        reference_estimator=str(require(recovery, "estimator", "evaluation.recovery")),
        recovery_threshold_factor=float(
            require(recovery, "threshold_factor", "evaluation.recovery")
        ),
    )


def _extended_entries(sets: Mapping[str, Any], name: str) -> Mapping[str, Any]:
    """The entries of the set that set `name` extends (its `extends` entry).

    An extending set is the other set with more tracks: it may change nothing but `tracks`,
    and the set it extends must not extend a third one.
    """
    where = f"set '{name}'"
    own = sets[name] or {}
    parent = own["extends"]
    if parent == name or parent not in sets:
        raise ConfigError(f"{where} extends '{parent}', which is not another set")
    entries = sets[parent] or {}
    if "extends" in entries:
        raise ConfigError(f"{where} extends '{parent}', which extends another set itself")
    changed = sorted(set(own) - {"extends", "tracks"})
    if changed:
        raise ConfigError(
            f"{where} extends '{parent}' and may change only 'tracks', not {', '.join(changed)}"
        )
    return entries


def build_dataset_specs(config: Mapping[str, Any]) -> dict[str, DatasetSpec]:
    """Build the specification of every set in a datasets config (configs/datasets.yaml).

    Each set is its `defaults` merged with the set's own entries (see `merge_specs`). The
    sampling interval of the set is passed on to its trajectory generator. A set with
    `extends: <set>` takes the entries of that set, its seed included, and more tracks: the
    random streams of a track depend only on the seed and the track's index, so its first
    tracks are the other set (data checks: `check_extensions`). Apart from that, no two sets
    share a seed.
    """
    version = str(require(config, "version"))
    defaults = config.get("defaults") or {}
    sets = require(config, "sets")
    specs: dict[str, DatasetSpec] = {}
    seed_owner: dict[int, str] = {}  # seed -> the set that does not extend another
    for name, override in sets.items():
        where = f"set '{name}'"
        override = override or {}
        if "extends" in override:
            spec = merge_specs(merge_specs(defaults, _extended_entries(sets, name)), override)
            parent = merge_specs(defaults, sets[override["extends"]] or {})
            if int(require(spec, "tracks", where)) <= int(require(parent, "tracks", where)):
                raise ConfigError(f"{where} must have more tracks than the set it extends")
            owner = str(override["extends"])
        else:
            spec = merge_specs(defaults, override)
            owner = name
        seed = int(require(spec, "seed", where))
        if seed_owner.setdefault(seed, owner) != owner:
            raise ConfigError(f"sets '{seed_owner[seed]}' and '{name}' use the same seed {seed}")
        dt_s = float(require(spec, "sampling_interval_s", where))
        try:
            generator = TRAJECTORY_GENERATORS.build(
                require(spec, "generator", where), sampling_interval_s=dt_s
            )
            radar = Radar(MEASUREMENT_MODELS.build(require(spec, "radar", where)))
        except ConfigError:
            raise
        except ValueError as error:
            raise ConfigError(f"{where}: {error}") from error
        specs[name] = DatasetSpec(
            name=name,
            generator=generator,
            radar=radar,
            n_tracks=int(require(spec, "tracks", where)),
            seed=seed,
            post_turn_window_s=float(require(spec, "post_turn_window_s", where)),
            rng_mode=spec.get("rng_mode", "per_track"),
            metadata={"version": version, "spec": spec},
        )
    return specs
