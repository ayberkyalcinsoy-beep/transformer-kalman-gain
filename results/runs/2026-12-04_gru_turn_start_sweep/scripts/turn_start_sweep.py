"""Turn-start sweep: does the learned gain miss the turn of Test-E because the turn comes late?

Test-E flies 120 s straight before its 180-degree turn. In the training data the first turn
starts 30-60 s after the start of a track and the straight legs between turns last 20-80 s
(configs/datasets.yaml); a track with no turn in its first 60 s never turns. This flies the
Test-E scenario (110 m/s, 3 deg/s for 60 s, the radar of Test-E) with the turn starting at
other times, 270 s in all, and scores the methods of configs/compare_gru.yaml and two models of
the GRU search with the first 10,000 training tracks. Every run has its own noise streams (the
seed below); all tracks have 135 steps, so a run has the same noise at every start time.

The windows are those of Test-E around the turn: before it (from the burn-in of the random
sets, 20 s, to the start of the turn), in it and after it. The recovery threshold is 1.5 times
the RMSE of "KF, best q" before the turn, as in Test-E.

Usage, from the repository root:
    python <this script> <output folder>
"""

import dataclasses
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from kalman_tracking.datasets.synthetic import simulate_track_set  # noqa: E402
from kalman_tracking.experiments.config import load_yaml  # noqa: E402
from kalman_tracking.experiments.data_pipeline import provenance, write_json  # noqa: E402
from kalman_tracking.experiments.evaluate import (  # noqa: E402
    EvaluationSettings,
    sampling_interval,
    score_fixed_scenario,
)
from kalman_tracking.experiments.factory import build_dataset_specs, build_trackers  # noqa: E402
from kalman_tracking.experiments.pipeline import resolve_checkpoints  # noqa: E402
from kalman_tracking.visualization.evaluation import method_colors  # noqa: E402
from kalman_tracking.visualization.style import (  # noqa: E402
    INK_SECONDARY,
    SHADE,
    STYLE,
    save,
    tidy,
)

START_TIMES_S = (40, 60, 80, 100, 120, 140)
TURN_S, TOTAL_S, TURN_RATE_DPS = 60.0, 270.0, 3.0
SEED, RUNS = 4242, 300
FIRST_TURN_IN_TRAINING_S = (30.0, 60.0)  # configs/datasets.yaml, first_leg_s
TEN_THOUSAND = {  # the GRU search with the first 10,000 training tracks
    "GRU (10,000 tracks), h128_l1": "checkpoints/2026-12-03_gru_h128_l1_seed1/model.pt",
    "GRU (10,000 tracks), h64_l1_lr3e-3": "checkpoints/2026-12-03_gru_h64_l1_lr3e-3_seed1/model.pt",
}

output = Path(sys.argv[1])
root = Path.cwd()
origin = provenance(root)
datasets = load_yaml(root / "configs" / "datasets.yaml")
compare = load_yaml(root / "configs" / "compare_gru.yaml")
settings = EvaluationSettings.from_config(load_yaml(root / compare["evaluation"]))
settings = dataclasses.replace(settings, fixed_burn_in_s=settings.burn_in_s)
methods = {name: spec for name, spec in compare["methods"].items() if name != "KF, fixed gain K0"}
methods.update({name: {"type": "learned_gain", "checkpoint": path}
                for name, path in TEN_THOUSAND.items()})
methods, checkpoints = resolve_checkpoints(methods, root)
scenario = datasets["sets"]["test_e"]["generator"]

results = {}
for start in START_TIMES_S:
    name = f"turn_at_{start}s"
    generator = {**scenario, "segments": [
        {"duration_s": float(start), "turn_rate_dps": 0.0},
        {"duration_s": TURN_S, "turn_rate_dps": TURN_RATE_DPS},
        {"duration_s": TOTAL_S - start - TURN_S, "turn_rate_dps": 0.0},
    ]}
    config = {"version": "turn_start_sweep", "defaults": datasets["defaults"],
              "sets": {name: {"seed": SEED, "tracks": RUNS, "generator": generator}}}
    track_set = simulate_track_set(build_dataset_specs(config)[name])
    dt_s = sampling_interval(track_set)
    trackers = build_trackers(methods, settings.filter_measurement_model,
                              settings.initialization, dt_s)
    reference = build_trackers({"reference": settings.reference},
                               settings.filter_measurement_model, settings.initialization,
                               dt_s)["reference"]
    result = score_fixed_scenario(track_set, trackers, reference, settings)
    results[start] = {
        "details": result.details,
        "methods": {
            method: {
                "rmse_m": {window: dataclasses.asdict(scores.rmse[window])
                           for window in result.phases},
                "peak_m": dataclasses.asdict(scores.peak),
                "peak_time_after_turn_start_s": scores.peak_time_after_turn_start_s,
                "recovery_s": dataclasses.asdict(scores.recovery_s),
            }
            for method, scores in result.scores.items()
        },
    }
    print(f"turn at {start} s: " + ", ".join(
        f"{method} {scores.rmse['in_turn'].value:.0f}" for method, scores in result.scores.items()),
        flush=True)

write_json(output / "sweep.json", {
    "provenance": origin,
    "scenario": {"start_times_s": list(START_TIMES_S), "turn_s": TURN_S,
                 "turn_rate_dps": TURN_RATE_DPS, "total_s": TOTAL_S, "seed": SEED,
                 "runs": RUNS, "speed_mps": scenario["speed_mps"]},
    "checkpoints": checkpoints,
    "results": {str(start): content for start, content in results.items()},
})

for key, title in (("in_turn", "RMSE in the turn (m)"), ("peak", "Peak error (m)")):
    print()
    print(f"{title}, by the start of the turn (s)")
    print("| Method | " + " | ".join(f"{start} s" for start in START_TIMES_S) + " |")
    print("|---|" + "---|" * len(START_TIMES_S))
    for method in methods:
        cells = []
        for start in START_TIMES_S:
            entry = results[start]["methods"][method]
            value = entry["rmse_m"]["in_turn"] if key == "in_turn" else entry["peak_m"]
            cells.append(f"{value['value']:.0f} [{value['low']:.0f}, {value['high']:.0f}]")
        print(f"| {method} | " + " | ".join(cells) + " |")

plt.rcParams.update(STYLE)
colors = method_colors(list(methods))
figure, axes = plt.subplots(1, 2, figsize=(7.4, 3.3), sharex=True)
for ax, key, title in zip(axes, ("in_turn", "peak"), ("RMSE in the turn (m)", "Peak error (m)")):
    ax.axvspan(*FIRST_TURN_IN_TRAINING_S, color=SHADE, zorder=0)
    ax.axvline(120.0, color=INK_SECONDARY, linewidth=0.8, linestyle=":")
    for method in methods:
        values = [results[start]["methods"][method]["rmse_m"]["in_turn"]["value"]
                  if key == "in_turn" else results[start]["methods"][method]["peak_m"]["value"]
                  for start in START_TIMES_S]
        ax.plot(START_TIMES_S, values, "--" if method in TEN_THOUSAND else "-",
                color=colors[method], linewidth=1.6, marker="o", markersize=3.5,
                label=method.replace("GRU, seed", "GRU (30,000 tracks), seed"))
    ax.set_title(title, loc="left")
    ax.set_xlabel("Start of the turn (s after the start of the track)")
    ax.set_ylim(bottom=0.0)
    tidy(ax)
    top = ax.get_ylim()[1]
    ax.text(sum(FIRST_TURN_IN_TRAINING_S) / 2, top * 0.97, "first turn of\ntraining tracks",
            ha="center", va="top", fontsize=7, color=INK_SECONDARY)
    ax.text(122.0, top * 0.03, "Test-E", ha="left", va="bottom", fontsize=7,
            color=INK_SECONDARY)
handles, labels = axes[0].get_legend_handles_labels()
figure.legend(handles, labels, loc="lower center", ncol=3, fontsize=7.5)
figure.tight_layout(rect=(0.0, 0.17, 1.0, 1.0))
save(figure, output / "figures" / "turn_start_sweep.png")
print(f"wrote {output}")
