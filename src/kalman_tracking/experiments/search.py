"""The setting search of a learned-gain filter on the validation set (PLAN.md, Faz 3 and 4:
at most 8 settings per model, one seed each; the selected setting is then trained with three
seeds).

Every setting is a normal training run (experiments/training.py) of the base training config
with the setting's changes; the search run records the table of all settings and the
selection. scripts/search.py is a thin wrapper around `run_search`.
"""

import json
import multiprocessing
from collections.abc import Mapping
from concurrent.futures import ProcessPoolExecutor
from contextlib import ExitStack
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path
from typing import Any

from kalman_tracking.experiments.config import ConfigError, load_yaml, merge_specs, require
from kalman_tracking.experiments.data_pipeline import provenance, resolve
from kalman_tracking.experiments.reporting import write_csv
from kalman_tracking.experiments.runs import (
    append_log,
    commit_note,
    new_run_directory,
    write_json,
    write_yaml,
)
from kalman_tracking.experiments.training import run_training
from kalman_tracking.learned import EpochRecord


@dataclass(frozen=True)
class SettingResult:
    """One setting of a search: its training run and what the run found. The training RMSE
    is that of the kept weights on the training tracks; the memorization is defined in
    docs/olcutler.md ("Ezberleme")."""

    key: str
    run: str
    parameters: int
    initial_validation_rmse_m: float
    best_validation_rmse_m: float
    best_epoch: int
    epochs: int
    minutes: float
    train_rmse_m: float
    memorization_m: float
    device: str


@dataclass(frozen=True)
class _Job:
    key: str
    config: dict[str, Any]
    root: Path
    results_dir: Path
    checkpoints_dir: Path
    day: date
    seed: int
    log: bool
    show_progress: bool


def search_configs(config: Mapping[str, Any], root: str | Path) -> dict[str, dict[str, Any]]:
    """The training config of every setting: the base config with the setting's changes,
    named <base name>_<setting>. At most `max_settings` settings (PLAN.md: 8)."""
    base = load_yaml(resolve(Path(root), require(config, "base")))
    settings = require(config, "settings")
    limit = int(require(config, "max_settings"))
    if not 1 <= len(settings) <= limit:
        raise ConfigError(f"a search has 1 to {limit} settings, got {len(settings)}")
    name = str(require(base, "name"))
    return {
        str(key): {**merge_specs(base, changes), "name": f"{name}_{key}"}
        for key, changes in settings.items()
    }


def _train_setting(job: _Job) -> SettingResult:
    """Train one setting; run in a worker process when settings train at once."""

    def show(record: EpochRecord) -> None:
        print(
            f"{job.key}: epoch {record.epoch:3d}  train {record.train_rmse_m:7.1f} m  "
            f"validation {record.validation_rmse_m:7.1f} m  {record.seconds:5.1f} s",
            flush=True,
        )

    run_dir, result = run_training(
        job.config,
        job.root,
        job.results_dir,
        job.checkpoints_dir,
        job.day,
        seed=job.seed,
        log=job.log,
        progress=show if job.show_progress else None,
    )
    metrics = json.loads((run_dir / "metrics.json").read_text(encoding="utf-8"))
    generalization = metrics["generalization"]
    return SettingResult(
        key=job.key,
        run=run_dir.name,
        parameters=int(metrics["parameters"]),
        initial_validation_rmse_m=result.initial_validation_rmse_m,
        best_validation_rmse_m=result.best_validation_rmse_m,
        best_epoch=result.best_epoch,
        epochs=len(result.history),
        minutes=float(metrics["training_seconds"]) / 60.0,
        train_rmse_m=float(generalization["rmse_after_burn_in_m"]["train"]["after"]),
        memorization_m=float(generalization["memorization_m"]),
        device=str(job.config.get("device", "cpu")),
    )


def _pool_size(value: Any) -> int:
    number = int(value)
    if number < 1:
        raise ConfigError(f"parallel must be at least 1, got {number}")
    return number


def search_pools(
    parallel: Any, configs: Mapping[str, Mapping[str, Any]]
) -> tuple[dict[str, int], dict[str, str]]:
    """How the settings train at once: `parallel` trainings in one pool, or, when `parallel`
    maps devices to numbers, that many at once on each device; a setting trains on the
    device of its training config. Returns the size of every pool and the pool of every
    setting."""
    if not isinstance(parallel, Mapping):
        return {"all": _pool_size(parallel)}, {key: "all" for key in configs}
    sizes = {str(device): _pool_size(number) for device, number in parallel.items()}
    pools = {key: str(training.get("device", "cpu")) for key, training in configs.items()}
    missing = sorted(set(pools.values()) - set(sizes))
    if missing:
        raise ConfigError(f"parallel gives no number of trainings at once on {missing}")
    return sizes, pools


def _train_all(
    jobs: list[_Job], sizes: Mapping[str, int], pools: Mapping[str, str]
) -> list[SettingResult]:
    """Train every job in its pool; the results in the order of the jobs. A single pool of
    one training runs in this process."""
    used = sorted({pools[job.key] for job in jobs})
    if len(used) == 1 and sizes[used[0]] == 1:
        return [_train_setting(job) for job in jobs]
    context = multiprocessing.get_context("spawn")  # the same on every platform
    with ExitStack() as stack:
        executors = {
            pool: stack.enter_context(
                ProcessPoolExecutor(max_workers=sizes[pool], mp_context=context)
            )
            for pool in used
        }
        futures = [executors[pools[job.key]].submit(_train_setting, job) for job in jobs]
        return [future.result() for future in futures]


def _summary(
    title: str,
    results: list[SettingResult],
    selected: SettingResult,
    settings: Mapping[str, Any],
    notes: Mapping[str, str],
) -> str:
    lines = [
        f"# {title}",
        "",
        "One training per setting, the same seed; the selection is the lowest validation RMSE "
        "after the burn-in (configs/evaluation.yaml). The memorization is how much the gap "
        "between the validation and the training tracks grew in training (docs/olcutler.md); "
        "it is reported, not used for the selection.",
        "",
        "| Setting | Changes | Parameters | Validation RMSE (m) | Training tracks RMSE (m) "
        "| Memorization (m) | Best epoch | Epochs | Minutes | Device |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for result in results:
        mark = " (selected)" if result is selected else ""
        changes = json.dumps(settings[result.key], separators=(", ", ": "))
        lines.append(
            f"| [{result.key}](../{result.run}/summary.md){mark} | `{changes}` | "
            f"{result.parameters:,} | {result.best_validation_rmse_m:.1f} | "
            f"{result.train_rmse_m:.1f} | {result.memorization_m:.1f} | "
            f"{result.best_epoch} | {result.epochs} | {result.minutes:.0f} | {result.device} |"
        )
    lines += ["", "| | |", "|---|---|"] + [f"| {key} | {value} |" for key, value in notes.items()]
    return "\n".join(lines) + "\n"


def run_search(
    config: Mapping[str, Any],
    root: str | Path,
    results_dir: str | Path,
    checkpoints_dir: str | Path,
    day: date,
    log: bool = True,
    show_progress: bool = False,
) -> tuple[Path, SettingResult]:
    """Train every setting of a search config with its seed, `parallel` at a time (in all,
    or per device: `search_pools`), and record the search in results_dir/runs/<day>_<name>/:
    the table of all settings, and selected.yaml with the changes of the setting with the
    lowest validation RMSE. Each training is recorded as its own run; with `log`, each adds
    a line to results_dir/LOG.md, and so does the search."""
    root = Path(root)
    results_dir = Path(results_dir)
    origin = provenance(root)  # before the trainings: the code that runs
    configs = search_configs(config, root)
    seed = int(require(config, "seed"))
    sizes, pools = search_pools(require(config, "parallel"), configs)
    jobs = [
        _Job(key, training, root, results_dir, Path(checkpoints_dir), day, seed, log,
             show_progress)
        for key, training in configs.items()
    ]
    results = _train_all(jobs, sizes, pools)
    selected = min(results, key=lambda result: result.best_validation_rmse_m)
    settings = require(config, "settings")

    name = str(require(config, "name"))
    run_dir = new_run_directory(results_dir / "runs", name, day)
    write_yaml(run_dir / "config.yaml", {"search": dict(config), "trainings": configs})
    write_yaml(run_dir / "selected.yaml", {"setting": selected.key, **settings[selected.key]})
    write_json(
        run_dir / "metrics.json",
        {
            "provenance": origin,
            "selected": selected.key,
            "settings": [asdict(result) for result in results],
        },
    )
    header = list(SettingResult.__dataclass_fields__)
    write_csv(
        run_dir / "tables" / "search.csv",
        header,
        [[getattr(result, field) for field in header] for result in results],
    )
    description = str(config.get("description", name))
    notes = {
        "Config": description,
        "Seed": str(seed),
        "Selected": f"{selected.key}: {selected.best_validation_rmse_m:.1f} m",
        "Git commit": commit_note(origin),
        "Created": str(origin["created_at"]),
    }
    (run_dir / "summary.md").write_text(
        _summary(f"Search {run_dir.name}", results, selected, settings, notes),
        encoding="utf-8",
        newline="\n",
    )
    if log:
        values = ", ".join(f"{r.key} {r.best_validation_rmse_m:.1f}" for r in results)
        append_log(
            results_dir / "LOG.md",
            day,
            f"[{run_dir.name}](runs/{run_dir.name}/summary.md)",
            description,
            f"validation RMSE after the burn-in (m): {values}; selected: {selected.key}",
        )
    return run_dir, selected
