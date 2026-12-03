"""Memorization of the 10,000-track GRU search, measured on unseen tracks of the same kind.

The models of the GRU search with the first 10,000 training tracks never saw tracks 10,000 to
29,999 of the set train_30k: the same generator and settings, and its first 10,000 tracks are
the training tracks (data check extended_sets). For the fixed gain K0 and the kept model of
every setting, this scores the pooled RMSE after the burn-in on those 20,000 unseen tracks
and on the 10,000 training tracks, with the code of the training runs (`tracks_rmse`), on the
CPU with the threads of the training config. Memorization is then measured as in
docs/olcutler.md, with the 20,000 unseen tracks in place of the 1,000 validation tracks.

Usage, from the repository root:
    python <this script> <search run folder> <memorization json of that search> <output json>
"""

import json
import sys
from pathlib import Path

import numpy as np

from kalman_tracking.experiments.config import load_yaml
from kalman_tracking.experiments.factory import build_learned_filter
from kalman_tracking.experiments.pipeline import Experiment
from kalman_tracking.experiments.training import (
    load_training_data,
    tracks_rmse,
    use_deterministic_torch,
)
from kalman_tracking.learned import read_checkpoint

search, previous_path, output = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
root = Path.cwd()
previous = json.loads(previous_path.read_text(encoding="utf-8"))
metrics = json.loads((search / "metrics.json").read_text(encoding="utf-8"))
trainings = load_yaml(search / "config.yaml")["trainings"]
first = next(iter(trainings.values()))
for config in trainings.values():  # every setting trained on the first 10,000 tracks of train
    assert (config["train_set"], config["train_tracks"]) == ("train", 10000)
use_deterministic_torch(first["threads"])
experiment = Experiment.load(first, root)
data = load_training_data(experiment, first)
experiment.check_sets(["train_30k"], final=False)
larger, record = experiment.load_set("train_30k")
n = data.train.n_tracks
assert larger.n_tracks == 30000
for name in ("measurements", "states"):  # its first tracks are the training tracks
    assert np.array_equal(getattr(larger, name)[:n], getattr(data.train, name))
train = data.scored(data.train.measurements, data.train.states)
unseen = data.scored(larger.measurements[n:], larger.states[n:])
batch = int(first["training"]["validation_batch_size"])
print(f"training tracks: {n}, unseen tracks: {larger.n_tracks - n} (train_30k {record['sha256'][:12]})")


def scores(model) -> dict[str, float]:
    return {"train": tracks_rmse(model, train, "cpu", batch),
            "unseen": tracks_rmse(model, unseen, "cpu", batch)}


untrained = build_learned_filter(first["model"], data.dt_s, data.measurement)  # dK = 0: K0
before = scores(untrained)
assert abs(before["train"] - previous["before"]["train"]) < 1e-6 * before["train"]
before["validation"] = previous["before"]["validation"]
print(f"K0: training tracks {before['train']:.2f} m, unseen {before['unseen']:.2f} m, "
      f"validation {before['validation']:.2f} m")
print()
print("| Setting | Validation RMSE (m) | Unseen tracks RMSE (m) | Training tracks RMSE (m) "
      "| Memorization, validation (m) | Memorization, unseen tracks (m) |")
print("|---|---|---|---|---|---|")
rows = []
for setting in metrics["settings"]:
    content = read_checkpoint(root / "checkpoints" / setting["run"] / "model.pt")
    model = build_learned_filter(content["model"], data.dt_s, data.measurement)
    model.load_state_dict(content["state_dict"])
    after = scores(model)
    earlier = next(row for row in previous["settings"] if row["key"] == setting["key"])
    rmse = earlier["rmse_after_burn_in_m"]
    # the training tracks give the RMSE the earlier record measured
    assert abs(after["train"] - rmse["train"]["after"]) < 1e-6 * after["train"]
    after["validation"] = rmse["validation"]["after"]
    memorization_unseen = (after["unseen"] - after["train"]) - (before["unseen"] - before["train"])
    mark = " (selected)" if setting["key"] == metrics["selected"] else ""
    print(f"| {setting['key']}{mark} | {after['validation']:.1f} | {after['unseen']:.1f} "
          f"| {after['train']:.1f} | {earlier['memorization_m']:+.1f} | {memorization_unseen:+.1f} |",
          flush=True)
    rows.append({"key": setting["key"], "run": setting["run"], "rmse_after_burn_in_m": after,
                 "memorization_validation_m": earlier["memorization_m"],
                 "memorization_unseen_m": memorization_unseen})
output.write_text(json.dumps({
    "unseen_tracks": {"set": "train_30k", "sha256": record["sha256"], "first": n,
                      "last": larger.n_tracks - 1},
    "before": before, "settings": rows,
}, indent=2), encoding="utf-8")
