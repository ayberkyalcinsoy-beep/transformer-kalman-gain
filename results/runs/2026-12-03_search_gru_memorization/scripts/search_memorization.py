"""Memorization of the settings of a search (docs/olcutler.md, "Ezberleme").

For the kept model of every setting: the RMSE after the burn-in on its training tracks and on
the validation tracks, and the same for the fixed gain K0 (every model before training). The
models are scored with the code of the training runs (`tracks_rmse`), on the CPU with the
threads of the training config.

Usage, from the repository root:
    python <this script> <search run folder> [<output json> [<repository root>]]

The output json defaults to memorization.json and the repository root to the current folder.
"""

import json
import sys
from pathlib import Path

from kalman_tracking.experiments.config import load_yaml
from kalman_tracking.experiments.factory import build_learned_filter
from kalman_tracking.experiments.pipeline import Experiment
from kalman_tracking.experiments.training import (
    GeneralizationGap,
    load_training_data,
    tracks_rmse,
    use_deterministic_torch,
)
from kalman_tracking.learned import parameter_count, read_checkpoint

search = Path(sys.argv[1])
root = Path(sys.argv[3]) if len(sys.argv) > 3 else Path.cwd()  # the repository root
metrics = json.loads((search / "metrics.json").read_text(encoding="utf-8"))
trainings = load_yaml(search / "config.yaml")["trainings"]  # setting -> training config
first = next(iter(trainings.values()))
for config in trainings.values():  # every setting trains on the same tracks
    assert (config["train_set"], config["train_tracks"], config["validation_set"]) == (
        first["train_set"], first["train_tracks"], first["validation_set"]
    )
use_deterministic_torch(first["threads"])
experiment = Experiment.load(first, root)
data = load_training_data(experiment, first)
train = data.scored(data.train.measurements, data.train.states)
validation = data.scored(data.validation.measurements, data.validation.states)
batch = int(first["training"]["validation_batch_size"])
print(f"training tracks: {data.train.n_tracks}, validation tracks: {data.validation.n_tracks}")

untrained = build_learned_filter(first["model"], data.dt_s, data.measurement)  # dK = 0: K0
before = (tracks_rmse(untrained, train, "cpu", batch), tracks_rmse(untrained, validation, "cpu", batch))
print(f"before training (K0): training tracks {before[0]:.2f} m, validation {before[1]:.2f} m")
print()
print("| Setting | Parameters | Validation RMSE (m) | Training tracks RMSE (m) "
      "| Validation minus training (m) | Memorization (m) |")
print("|---|---|---|---|---|---|")
rows = []
for setting in metrics["settings"]:
    content = read_checkpoint(root / "checkpoints" / setting["run"] / "model.pt")
    model = build_learned_filter(content["model"], data.dt_s, data.measurement)
    model.load_state_dict(content["state_dict"])
    gap = GeneralizationGap(
        train_before_m=before[0],
        train_after_m=tracks_rmse(model, train, "cpu", batch),
        validation_before_m=before[1],
        validation_after_m=tracks_rmse(model, validation, "cpu", batch),
    )
    # the kept weights give the validation RMSE the training recorded
    assert abs(gap.validation_after_m - setting["best_validation_rmse_m"]) < 1e-6 * gap.validation_after_m
    mark = " (selected)" if setting["key"] == metrics["selected"] else ""
    print(f"| {setting['key']}{mark} | {parameter_count(model):,} | {gap.validation_after_m:.1f} "
          f"| {gap.train_after_m:.1f} | {gap.after_m:+.1f} | {gap.memorization_m:+.1f} |", flush=True)
    rows.append({"key": setting["key"], "run": setting["run"], **gap.as_dict()})
print()
print(f"validation minus training before training (K0): {before[1] - before[0]:+.2f} m")
Path(sys.argv[2] if len(sys.argv) > 2 else "memorization.json").write_text(
    json.dumps({"before": {"train": before[0], "validation": before[1]}, "settings": rows}, indent=2),
    encoding="utf-8",
)
