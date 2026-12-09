"""Generating the synthetic datasets and auditing them.

scripts/generate_data.py and scripts/check_data.py are thin wrappers around this module.
"""

import hashlib
import json
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

import numpy as np

import kalman_tracking
from kalman_tracking.datasets import TrackSet, load_track_set, simulate_track_set
from kalman_tracking.datasets.checks import (
    CheckResult,
    check_distinct,
    check_extensions,
    check_generator_limits,
    check_geometry,
    check_labels,
    check_matched_model,
    check_measurement_noise,
    check_noise,
    check_same_tracks,
    check_trajectory_reference,
    check_turn_share,
    check_turn_timing,
    summarize,
)
from kalman_tracking.datasets.manifest import (
    read_manifest,
    record_in_manifest,
    sha256_of_bytes,
    sha256_of_file,
)
from kalman_tracking.datasets.storage import npz_bytes, track_set_arrays, write_bytes_atomically
from kalman_tracking.experiments.config import ConfigError, load_yaml, require
from kalman_tracking.experiments.factory import (
    MEASUREMENT_MODELS,
    MOTION_MODELS,
    TRAJECTORY_GENERATORS,
    build_dataset_specs,
    build_preliminary_experiment,
)
from kalman_tracking.experiments.preliminary import PreliminaryExperiment
from kalman_tracking.experiments.provenance import git_state
from kalman_tracking.filters import GaussianState
from kalman_tracking.simulation import MemorylessManeuverGenerator
from kalman_tracking.visualization.datasets import (
    plot_distributions,
    plot_example_tracks,
    plot_speed_vs_turn_rate,
    plot_turn_timing,
)


def resolve(root: Path, path: str | Path) -> Path:
    """A path from the config: absolute as given, otherwise relative to the project root."""
    path = Path(path)
    return path if path.is_absolute() else root / path


@dataclass(frozen=True)
class DataLayout:
    """Where the files of one version of the datasets live."""

    root: Path
    version: str
    directory: Path
    manifest: Path

    @classmethod
    def from_config(cls, config: Mapping[str, Any], root: str | Path) -> "DataLayout":
        root = Path(root)
        version = str(require(config, "version"))
        return cls(
            root=root,
            version=version,
            directory=resolve(root, require(config, "output_dir")) / version,
            manifest=resolve(root, require(config, "manifest")),
        )

    def file_of(self, name: str) -> Path:
        return self.directory / f"{name}.npz"

    def key_of(self, name: str) -> str:
        """The key of a set in the manifest."""
        return f"{self.version}/{name}"

    def show(self, path: Path) -> str:
        """The path relative to the project root when it lies inside it."""
        try:
            return path.relative_to(self.root).as_posix()
        except ValueError:
            return path.as_posix()


def select_sets(available: Sequence[str], names: Sequence[str] | None) -> list[str]:
    """The requested sets in the requested order; all sets when `names` is None."""
    if names is None:
        return list(available)
    unknown = sorted(set(names) - set(available))
    if unknown:
        raise ConfigError(f"unknown set(s): {', '.join(unknown)}; known: {', '.join(available)}")
    return list(dict.fromkeys(names))


@dataclass(frozen=True)
class GenerationOutcome:
    """What happened to one set. `status` is written, unchanged, overwritten or refused."""

    name: str
    path: Path
    n_tracks: int
    n_steps: int
    size_bytes: int
    sha256: str
    status: str
    seconds: float


def generate_datasets(
    config: Mapping[str, Any],
    root: str | Path,
    config_label: str,
    names: Sequence[str] | None = None,
    force: bool = False,
    report: Callable[[GenerationOutcome], None] | None = None,
) -> list[GenerationOutcome]:
    """Simulate the sets, write their files and record them in the manifest.

    A file that already exists is left alone when the new content is identical. Generated
    sets are frozen: when the content differs, the set is refused unless `force` is set.
    A change of content should come with a new `version` in the config.
    """
    layout = DataLayout.from_config(config, root)
    specs = build_dataset_specs(config)
    selected = select_sets(list(specs), names)
    git = git_state(layout.root)
    outcomes = []
    for name in selected:
        spec = specs[name]
        started = time.perf_counter()
        track_set = simulate_track_set(spec)
        spec_text = json.dumps(spec.metadata.get("spec", {}), sort_keys=True)
        record = {
            "seed": spec.seed,
            "config": config_label,
            "spec_sha256": hashlib.sha256(spec_text.encode()).hexdigest(),
        }
        outcome = store_set(layout, name, track_set, record, git, force, started)
        outcomes.append(outcome)
        if report is not None:
            report(outcome)
    return outcomes


def store_set(
    layout: DataLayout,
    name: str,
    track_set: TrackSet,
    record: Mapping[str, Any],
    git: Mapping[str, Any],
    force: bool,
    started: float,
) -> GenerationOutcome:
    """Write the file of a set and record it in the manifest.

    A file that already exists is left alone when the new content is identical. Sets are
    frozen: when the content differs, the set is refused unless `force` is set. `record`
    holds what describes how the set was made (seed, config, ...); the manifest entry adds
    the file, its size and SHA-256, the shape of the set and the software state.
    """
    content = npz_bytes(track_set_arrays(track_set))
    digest = sha256_of_bytes(content)
    target = layout.file_of(name)
    if not target.exists():
        status = "written"
    elif sha256_of_file(target) == digest:
        status = "unchanged"
    elif force:
        status = "overwritten"
    else:
        status = "refused"
    if status in ("written", "overwritten"):
        write_bytes_atomically(target, content)
    key = layout.key_of(name)
    recorded = read_manifest(layout.manifest).get("sets", {})
    if status != "refused" and recorded.get(key, {}).get("sha256") != digest:
        entry = {
            "file": layout.show(target),
            "sha256": digest,
            "bytes": len(content),
            "seed": record.get("seed"),
            "n_tracks": track_set.n_tracks,
            "n_steps": track_set.n_steps,
            "sampling_interval_s": track_set.metadata["sampling_interval_s"],
            **{k: v for k, v in record.items() if k != "seed"},
            "git_commit": git["commit"],
            "git_dirty": git["dirty"],
            "package_version": kalman_tracking.__version__,
            "numpy_version": np.__version__,
            "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
        }
        record_in_manifest(layout.manifest, key, entry)
    return GenerationOutcome(
        name=name,
        path=target,
        n_tracks=track_set.n_tracks,
        n_steps=track_set.n_steps,
        size_bytes=len(content),
        sha256=digest,
        status=status,
        seconds=time.perf_counter() - started,
    )


@dataclass
class AuditReport:
    """Results of the data checks: per set, across sets, and descriptive summaries."""

    per_set: dict[str, list[CheckResult]] = field(default_factory=dict)
    across_sets: list[CheckResult] = field(default_factory=list)
    summaries: dict[str, dict[str, Any]] = field(default_factory=dict)

    def results(self) -> list[tuple[str, CheckResult]]:
        """Every result with the set it belongs to ("all" for the checks across sets)."""
        pairs = [(name, result) for name, results in self.per_set.items() for result in results]
        return pairs + [("all", result) for result in self.across_sets]

    @property
    def passed(self) -> bool:
        return all(result.passed for _, result in self.results())

    def failures(self) -> list[str]:
        return [f"{owner}: {result.name}" for owner, result in self.results() if not result.passed]

    def checks_as_dict(self) -> dict[str, Any]:
        def entry(result: CheckResult) -> dict[str, Any]:
            return {"passed": result.passed, **result.details}

        return {
            "passed": self.passed,
            "failures": self.failures(),
            "sets": {
                name: {result.name: entry(result) for result in results}
                for name, results in self.per_set.items()
            },
            "across_sets": {result.name: entry(result) for result in self.across_sets},
        }


def check_known_scenario(
    track_set: TrackSet, experiment: PreliminaryExperiment, rtol: float = 1e-9
) -> CheckResult:
    """The fixed-scenario set reproduces the preliminary simulation of the proposal.

    The filters of the preliminary simulation run on the stored measurements, and the
    figures of Table 1 (position RMSE per phase), the peak error and the recovery time must
    equal those of the preliminary simulation itself, which the regression tests tie to the
    numbers printed in the proposal.
    """
    same_trajectory = bool(np.all(track_set.states == track_set.states[:1]))
    expected = experiment.run()
    actual = experiment.evaluate(
        track_set.times,
        track_set.states,
        track_set.measurements,
        track_set.initial_states[0],
        track_set.segments.turns_of_track(0),
    )
    pairs = [
        (actual.phase_rmse_m[name][phase], value)
        for name, by_phase in expected.phase_rmse_m.items()
        for phase, value in by_phase.items()
    ]
    pairs += [
        (actual.peak_error_m, expected.peak_error_m),
        (actual.recovery_threshold_m, expected.recovery_threshold_m),
    ]
    worst = max(abs(found - wanted) / abs(wanted) for found, wanted in pairs)
    passed = (
        same_trajectory
        and worst <= rtol
        and actual.monte_carlo_runs == expected.monte_carlo_runs
        and actual.peak_time_after_turn_start_s == expected.peak_time_after_turn_start_s
        and actual.recovery_time_s == expected.recovery_time_s
    )
    details = {
        "set": track_set.name,
        "runs": actual.monte_carlo_runs,
        "all_tracks_share_one_trajectory": same_trajectory,
        "max_relative_difference": worst,
        "allowed_relative_difference": rtol,
        "position_rmse_m": actual.phase_rmse_m,
        "reference_estimator": actual.reference_estimator,
        "peak_error_m": actual.peak_error_m,
        "peak_time_after_turn_start_s": actual.peak_time_after_turn_start_s,
        "recovery_time_s": actual.recovery_time_s,
    }
    return CheckResult("known_scenario", passed, details)


def run_matched_model_check(settings: Mapping[str, Any]) -> CheckResult:
    """The matched-model check with the models and sizes given in the config."""
    where = "checks.matched_model"
    dt_s = float(require(settings, "sampling_interval_s", where))
    initial_std = np.asarray(require(settings, "initial_std", where), dtype=float)
    alternatives = require(settings, "alternatives", where) or {}
    return check_matched_model(
        motion=MOTION_MODELS.build(require(settings, "motion", where), dt_s=dt_s),
        measurement=MEASUREMENT_MODELS.build(require(settings, "radar", where)),
        initial=GaussianState(
            np.asarray(require(settings, "initial_mean", where), dtype=float),
            np.diag(initial_std**2),
        ),
        n_tracks=int(require(settings, "tracks", where)),
        n_steps=int(require(settings, "steps", where)),
        rng=np.random.default_rng(int(require(settings, "seed", where))),
        alternatives={
            name: MOTION_MODELS.build(spec, dt_s=dt_s) for name, spec in alternatives.items()
        },
    )


def _noise_check(track_set: TrackSet, radar: Mapping[str, Any], sigmas: float) -> CheckResult:
    """The noise check of the radar of a set: in metres for the position radar of data v1
    and v2, in standard deviations of each component for any other (Phase 7)."""
    if radar.get("type", "position") == "position":
        return check_noise(track_set, float(radar["noise_std_m"]), sigmas)
    return check_measurement_noise(track_set, MEASUREMENT_MODELS.build(radar), sigmas)


def check_track_set(
    track_set: TrackSet, spec: Mapping[str, Any], settings: Mapping[str, Any]
) -> list[CheckResult]:
    """The checks of one set. `spec` is the set's merged config, `settings` the `checks`
    section of the datasets config."""
    sigmas = float(require(settings, "sigmas", "checks"))
    results = [
        check_trajectory_reference(
            track_set, float(require(settings, "reference_tolerance_m", "checks"))
        ),
        check_geometry(track_set),
        check_labels(track_set),
        _noise_check(track_set, spec["radar"], sigmas),
    ]
    generator = spec["generator"]
    kind = generator.get("type")
    if kind not in ("random_maneuver", "memoryless_maneuver"):
        return results
    low, high = require(settings, "turn_step_share", "checks")
    share_range = (float(low), float(high))
    results.append(check_generator_limits(track_set, generator))
    if kind == "random_maneuver":
        results.append(
            check_turn_share(
                track_set, float(generator["straight_only_probability"]), share_range, sigmas
            )
        )
        return results
    flights = cast(
        MemorylessManeuverGenerator,
        TRAJECTORY_GENERATORS.build(
            generator, sampling_interval_s=float(require(spec, "sampling_interval_s", "set"))
        ),
    )
    timing = require(settings, "timing", "checks")
    results.append(check_turn_share(track_set, flights.no_turn_probability, share_range, sigmas))
    results.append(
        check_turn_timing(
            track_set,
            flights.mean_straight_s,
            flights.mean_turn_s,
            bin_s=float(require(timing, "bin_s", "checks.timing")),
            longest_bin_s=float(require(timing, "longest_bin_s", "checks.timing")),
            sigmas=sigmas,
            min_expected=float(require(timing, "min_expected_ends", "checks.timing")),
        )
    )
    return results


def audit_datasets(
    config: Mapping[str, Any],
    root: str | Path,
    names: Sequence[str] | None = None,
    report: Callable[[str, list[CheckResult]], None] | None = None,
) -> tuple[AuditReport, dict[str, TrackSet]]:
    """Check the generated files against the manifest and against a fresh regeneration,
    run the quality checks of every set and the checks across sets.

    Returns the report and the loaded sets.
    """
    layout = DataLayout.from_config(config, root)
    specs = build_dataset_specs(config)
    selected = select_sets(list(specs), names)
    settings = require(config, "checks")
    recorded = read_manifest(layout.manifest).get("sets", {})
    audit = AuditReport()
    track_sets: dict[str, TrackSet] = {}
    for name in selected:
        spec = specs[name]
        path = layout.file_of(name)
        regenerated = simulate_track_set(spec)
        regenerated_sha = sha256_of_bytes(npz_bytes(track_set_arrays(regenerated)))
        file_sha = sha256_of_file(path) if path.exists() else None
        manifest_sha = recorded.get(layout.key_of(name), {}).get("sha256")
        results = [
            CheckResult(
                "file_matches_manifest",
                file_sha is not None and file_sha == manifest_sha,
                {"file": layout.show(path), "sha256": file_sha, "manifest_sha256": manifest_sha},
            ),
            CheckResult(
                "regeneration_is_byte_identical",
                file_sha == regenerated_sha,
                {"regenerated_sha256": regenerated_sha},
            ),
        ]
        track_set = load_track_set(path) if file_sha is not None else regenerated
        results += check_track_set(track_set, spec.metadata["spec"], settings)
        track_sets[name] = track_set
        audit.per_set[name] = results
        audit.summaries[name] = summarize(track_set)
        if report is not None:
            report(name, results)

    extends = {
        name: str(spec.metadata["spec"]["extends"])
        for name, spec in specs.items()
        if "extends" in spec.metadata["spec"]
    }
    audit.across_sets.append(check_distinct(track_sets, extends))
    if any(name in track_sets for name in extends):
        audit.across_sets.append(check_extensions(track_sets, extends))
    known = settings.get("known_scenario")
    if known and known["set"] in track_sets:
        preliminary = load_yaml(resolve(layout.root, known["preliminary_config"]))
        audit.across_sets.append(
            check_known_scenario(
                track_sets[known["set"]],
                build_preliminary_experiment(preliminary),
                float(known.get("rtol", 1e-9)),
            )
        )
    same = settings.get("same_tracks")
    if same and any(name in track_sets for name in require(same, "sets", "checks.same_tracks")):
        audit.across_sets.append(_same_tracks_check(same, layout.root, track_sets))
    if settings.get("matched_model"):
        audit.across_sets.append(run_matched_model_check(settings["matched_model"]))
    return audit, track_sets


def _same_tracks_check(
    settings: Mapping[str, Any], root: Path, track_sets: Mapping[str, TrackSet]
) -> CheckResult:
    """`check_same_tracks` against the sets of another datasets config (`config`), paired by
    `sets` (name here: name there). Only the loaded sets are compared; the other files are
    read from that config's folder."""
    other = DataLayout.from_config(
        load_yaml(resolve(root, require(settings, "config", "checks.same_tracks"))), root
    )
    pairs = require(settings, "sets", "checks.same_tracks")
    others = {
        name: load_track_set(other.file_of(str(theirs)))
        for name, theirs in pairs.items()
        if name in track_sets
    }
    return check_same_tracks(track_sets, others)


def _jsonable(value: Any) -> Any:
    if isinstance(value, np.generic):
        return value.item()
    if isinstance(value, np.ndarray):
        return value.tolist()
    raise TypeError(f"cannot write {type(value).__name__} to JSON")


def write_json(path: str | Path, content: Mapping[str, Any]) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as stream:
        json.dump(content, stream, indent=2, default=_jsonable)
        stream.write("\n")
    return path


def write_audit(
    audit: AuditReport, directory: str | Path, provenance: Mapping[str, Any]
) -> list[Path]:
    """Write checks.json and summary.json."""
    directory = Path(directory)
    origin = {"provenance": dict(provenance)}
    return [
        write_json(directory / "checks.json", {**origin, **audit.checks_as_dict()}),
        write_json(directory / "summary.json", {**origin, "sets": audit.summaries}),
    ]


def draw_figures(
    settings: Mapping[str, Any], track_sets: Mapping[str, TrackSet], directory: str | Path
) -> list[Path]:
    """Draw the figures named in the `figures` section of the config whose sets are loaded."""
    directory = Path(directory)

    def limit_g(track_set: TrackSet) -> float:
        return float(track_set.metadata["spec"]["generator"]["max_lateral_accel_g"])

    written = []
    name = settings.get("distributions")
    if name in track_sets:
        written.append(
            plot_distributions(
                track_sets[name], directory / f"distributions_{name}.png", limit_g(track_sets[name])
            )
        )
    names = [name for name in settings.get("speed_vs_turn_rate", []) if name in track_sets]
    if names:
        written.append(
            plot_speed_vs_turn_rate(
                [(track_sets[name], limit_g(track_sets[name])) for name in names],
                directory / "speed_vs_turn_rate.png",
            )
        )
    timing = settings.get("turn_timing") or {}
    if timing.get("set") in track_sets:
        chosen = track_sets[timing["set"]]
        generator = chosen.metadata["spec"]["generator"]
        written.append(
            plot_turn_timing(
                chosen,
                directory / f"turn_timing_{timing['set']}.png",
                float(generator["mean_straight_s"]),
                float(generator["mean_turn_s"]),
                float(timing.get("bin_s", 10.0)),
                float(timing.get("longest_bin_s", 150.0)),
            )
        )
    examples = settings.get("example_tracks") or {}
    if examples.get("set") in track_sets:
        written.append(
            plot_example_tracks(
                track_sets[examples["set"]],
                directory / f"example_tracks_{examples['set']}.png",
                int(examples.get("count", 20)),
                int(examples.get("seed", 0)),
            )
        )
    return written


def provenance(root: str | Path) -> dict[str, Any]:
    """The code and library versions behind a result."""
    git = git_state(root)
    return {
        "git_commit": git["commit"],
        "git_dirty": git["dirty"],
        "package_version": kalman_tracking.__version__,
        "numpy_version": np.__version__,
        "created_at": datetime.now(UTC).isoformat(timespec="seconds"),
    }
