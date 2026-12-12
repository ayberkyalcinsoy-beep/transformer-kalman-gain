"""The committed experiment configs: they build, and the tuned settings are the ones the
tuning run selected."""

import json
import re
from pathlib import Path

import numpy as np
import pytest

from kalman_tracking.experiments.config import load_yaml, merge_specs
from kalman_tracking.experiments.evaluate import EvaluationSettings
from kalman_tracking.experiments.factory import (
    MEASUREMENT_MODELS,
    build_learned_filter,
    build_trackers,
)
from kalman_tracking.experiments.search import search_configs
from kalman_tracking.experiments.training import load_training_config
from kalman_tracking.experiments.tuning import grid_values, imm_grid, start_params
from kalman_tracking.learned import parameter_count
from kalman_tracking.visualization.style import CATEGORICAL


@pytest.fixture(scope="module")
def baselines(repo_root):
    return load_yaml(repo_root / "configs" / "baselines.yaml")


@pytest.fixture(scope="module")
def baselines_v2(repo_root):
    return load_yaml(repo_root / "configs" / "baselines_v2.yaml")


@pytest.fixture(scope="module")
def evaluation(repo_root):
    return load_yaml(repo_root / "configs" / "evaluation.yaml")


@pytest.mark.parametrize("dt_s", [2.0, 4.0])
@pytest.mark.parametrize("version", ["v1", "v2"])
def test_every_baseline_builds(baselines, baselines_v2, evaluation, dt_s, version):
    methods = (baselines if version == "v1" else baselines_v2)["methods"]
    settings = EvaluationSettings.from_config(evaluation)
    trackers = build_trackers(methods, settings.filter_measurement_model,
                              settings.initialization, dt_s)
    assert list(trackers) == list(methods)
    reference = build_trackers({"reference": settings.reference},
                               settings.filter_measurement_model, settings.initialization, dt_s)
    assert reference["reference"].reports_covariance


def test_tuned_settings_are_those_of_the_tuning_run(repo_root, baselines, evaluation):
    selected = load_yaml(repo_root / baselines["tuned_in"])
    for name, spec in selected.items():
        assert baselines["methods"][name] == spec, name
    reference = evaluation["fixed_scenario"]["recovery"]["reference"]
    assert reference == selected["KF, best q"]
    assert set(baselines["sets"]) <= {"validation", "test_e"}  # Phase 2 never scores test sets


def test_v2_baselines_are_those_of_phase_2_retuned_on_data_v2(repo_root, baselines,
                                                               baselines_v2, evaluation):
    """PLAN.md, Faz 4, step 3: the same methods and comparisons as in Phase 2; the tuned ones
    come from the tuning run on data v2, the methods of the proposal keep their values."""
    selected = load_yaml(repo_root / baselines_v2["tuned_in"])
    for name, spec in selected.items():
        assert baselines_v2["methods"][name] == spec, name
    assert list(baselines_v2["methods"]) == list(baselines["methods"])
    for name in set(baselines["methods"]) - set(selected):
        assert baselines_v2["methods"][name] == baselines["methods"][name], name
    assert baselines_v2["comparisons"] == baselines["comparisons"]
    assert baselines_v2["datasets"] == "configs/datasets_v2.yaml"
    assert set(baselines_v2["sets"]) <= {"validation", "test_e"}
    # the reference of the recovery threshold is the best q of v2 as well
    assert evaluation["fixed_scenario"]["recovery"]["reference"] == selected["KF, best q"]


def test_v2_learned_filters_start_from_the_kalman_filter_tuned_on_v2(repo_root, baselines_v2):
    training = load_yaml(repo_root / "configs" / "train_gru_v2.yaml")
    assert training["model"]["base"] == baselines_v2["methods"]["KF, best q"]["motion"]


def test_learned_filters_start_from_the_tuned_kalman_filter(repo_root, baselines):
    """K0 is the settled gain of "KF, best q" (PLAN.md, Faz 3); check 3 compares with
    "KF, low q"."""
    training = load_yaml(repo_root / "configs" / "train_gru.yaml")
    assert training["model"]["base"] == baselines["methods"]["KF, best q"]["motion"]
    checks = load_yaml(repo_root / "configs" / "learning_checks.yaml")
    assert checks["checks"]["straight"]["compare"] == baselines["methods"]["KF, low q"]
    assert checks["training_config"] == "configs/train_gru.yaml"


def test_the_transformer_learning_checks_are_those_of_phase_3(repo_root):
    """The same checks and pass rules as the GRU's, with the transformer's training config,
    on the data of the GRU's checks: the first 10,000 training tracks of data v1; the window
    of the day they ran (L = 16)."""
    gru = load_yaml(repo_root / "configs" / "learning_checks.yaml")
    transformer = load_yaml(repo_root / "configs" / "learning_checks_transformer.yaml")
    assert transformer["checks"] == gru["checks"] and transformer["seed"] == gru["seed"]
    assert transformer["training_config"] == "configs/train_transformer_v2.yaml"
    assert transformer["training_changes"] == {
        "datasets": "configs/datasets.yaml", "train_set": "train", "train_tracks": 10000,
        "model": {"network": {"window": 16}}}
    assert {gru["training_changes"][key] for key in ("train_set", "train_tracks")} == {
        "train", 10000}


@pytest.mark.parametrize(("config", "run"), [
    ("learning_checks.yaml", "2026-12-03_learning_checks_2"),
    ("learning_checks_transformer.yaml", "2026-12-04_learning_checks_transformer")])
def test_learning_checks_redo_their_record(repo_root, config, run):
    """The GRU's learning checks ran on 3 Dec with the first 10,000 tracks and the 64-unit GRU
    of that day, the transformer's on 4 Dec with L = 16. They keep that setting whatever the
    training config trains now, so the same command redoes the record."""
    checks = load_yaml(repo_root / "configs" / config)
    training = merge_specs(load_yaml(repo_root / checks["training_config"]),
                           checks["training_changes"])
    record = load_yaml(repo_root / "results" / "runs" / run / "config.yaml")
    changes = "training_changes"  # the record of 4 Dec keeps them; the merged config counts
    assert {key: value for key, value in checks.items() if key != changes} == {
        key: value for key, value in record["checks"].items() if key != changes}
    recorded = record["training"]
    recorded["training"].setdefault("min_improvement_m", 0.0)  # not a setting yet: every gain
    ignored = {"name", "description", "selected_in"}
    assert {key: value for key, value in training.items() if key not in ignored} == {
        key: value for key, value in recorded.items() if key not in ignored}


@pytest.mark.parametrize("config", ["train_gru.yaml", "train_gru_v2.yaml"])
def test_learned_filters_train_on_30000_tracks_that_start_with_the_train_set(repo_root, config):
    """Since 3 Dec the training set has 30,000 tracks (PLAN.md, Faz 3, "Eğitim verisi");
    its first 10,000 are the train set of Phase 1, so the RQ3 subsets stay nested."""
    training = load_yaml(repo_root / "configs" / config)
    assert (training["train_set"], training["train_tracks"]) == ("train_30k", 30000)
    datasets = load_yaml(repo_root / training["datasets"])["sets"]
    assert datasets["train_30k"] == {"extends": "train", "tracks": 30000}
    assert datasets["train"]["tracks"] == 10000


RQ3_SIZES = {"1k": 1000, "3k": 3000, "10k": 10000, "60k": 60000}


@pytest.mark.parametrize("method", ["gru", "transformer"])
@pytest.mark.parametrize("size", sorted(RQ3_SIZES))
def test_rq3_trainings_change_only_the_training_tracks(repo_root, method, size):
    """PLAN.md, Faz 5, RQ3: the main config of each method trained on nested sets of 1,000,
    3,000, 10,000 and 60,000 tracks; only the training tracks and the run name differ."""
    main = load_yaml(repo_root / "configs" / f"train_{method}_v2.yaml")
    path = repo_root / "configs" / f"train_{method}_v2_{size}.yaml"
    config = load_training_config(path, repo_root)
    assert config["base"] == f"configs/train_{method}_v2.yaml"
    tracks = RQ3_SIZES[size]
    train_set = "train_60k" if tracks > 30000 else "train_30k"
    assert (config["name"], config["train_set"], config["train_tracks"]) == (
        f"{method}_v2_{size}", train_set, tracks)
    changed = {"base", "name", "description", "train_set", "train_tracks"}
    assert {key: value for key, value in config.items() if key not in changed} == {
        key: value for key, value in main.items() if key not in changed}
    assert f"{tracks:,} training tracks" in config["description"]


def test_the_60000_track_set_extends_the_train_set_as_train_30k_does(repo_root):
    """Decision 19: train_60k has the seed of train; the data checks compare its first 10,000
    tracks with train and its first 30,000 with train_30k."""
    datasets = load_yaml(repo_root / "configs" / "datasets_v2.yaml")["sets"]
    assert datasets["train_60k"] == {"extends": "train", "tracks": 60000}
    assert datasets["train_30k"] == {"extends": "train", "tracks": 30000}


def test_the_ablation_is_the_transformer_without_k0(repo_root):
    """PLAN.md, Faz 5, "Ek analiz": the main transformer config with K = dK instead of
    K0 + dK; nothing else changes."""
    main = load_yaml(repo_root / "configs" / "train_transformer_v2.yaml")
    config = load_training_config(
        repo_root / "configs" / "train_transformer_v2_direct.yaml", repo_root)
    assert config["name"] == "transformer_v2_30k_direct"
    assert config["model"] == {**main["model"], "gain": "direct"}
    changed = {"base", "name", "description", "model"}
    assert {key: value for key, value in config.items() if key not in changed} == {
        key: value for key, value in main.items() if key not in changed}
    assert "gain" not in main["model"]  # the main models learn a correction of K0


@pytest.mark.parametrize("config", ["train_gru.yaml", "train_gru_v2.yaml",
                                    "train_transformer_v2.yaml"])
def test_trained_setting_is_the_one_the_search_selected(repo_root, config):
    """The seeds train the config that the 30,000-track search trained for the setting it
    selected on the validation set; only the run name differs."""
    training = load_yaml(repo_root / "configs" / config)
    selected = load_yaml(repo_root / training["selected_in"])
    search = load_yaml(repo_root / Path(training["selected_in"]).parent / "config.yaml")
    searched = search["trainings"][selected["setting"]]
    assert searched["name"] == f"{training['name']}_{selected['setting']}"
    ignored = {"name", "selected_in"}
    assert {key: value for key, value in training.items() if key not in ignored} == {
        key: value for key, value in searched.items() if key not in ignored}
    changes = {key: value for key, value in selected.items() if key != "setting"}
    assert merge_specs(training, changes) == training


@pytest.mark.parametrize("version", ["v1", "v2"])
def test_gru_comparison_uses_the_baselines_and_the_trained_models(repo_root, baselines,
                                                                 baselines_v2, evaluation,
                                                                 version):
    suffix = "" if version == "v1" else "_v2"
    compare = load_yaml(repo_root / "configs" / f"compare_gru{suffix}.yaml")
    training = load_yaml(repo_root / "configs" / f"train_gru{suffix}.yaml")
    classical = (baselines if version == "v1" else baselines_v2)
    assert compare["datasets"] == classical["datasets"] == training["datasets"]
    methods = compare["methods"]
    for name in ("KF, best q", "IMM, CV + CT (7 modes)"):
        assert methods[name] == classical["methods"][name], name
    assert methods["KF, fixed gain K0"]["motion"] == training["model"]["base"]
    learned = [name for name, spec in methods.items() if spec["type"] == "learned_gain"]
    for seed, name in enumerate(learned, 1):
        pattern = rf"checkpoints/\d{{4}}-\d{{2}}-\d{{2}}_{training['name']}_seed{seed}/model\.pt"
        assert re.fullmatch(pattern, methods[name]["checkpoint"]), name
    assert compare["groups"] == {"GRU (3 seeds)": learned} and len(learned) == 3
    assert set(compare["sets"]) <= {"validation", "test_e"}  # test sets only in Phase 5
    settings = EvaluationSettings.from_config(evaluation)
    fixed = {name: spec for name, spec in methods.items() if name not in learned}
    trackers = build_trackers(fixed, settings.filter_measurement_model,
                              settings.initialization, 2.0)
    assert list(trackers) == list(fixed)
    if version == "v2":
        assert compare["comparisons"] == load_yaml(
            repo_root / "configs" / "compare_gru.yaml")["comparisons"]


def test_the_v2_turn_sweep_repeats_the_sweep_of_phase_3(repo_root, baselines_v2):
    """PLAN.md, Faz 4, step 5: the start times, seed and runs of the sweep of Phase 3, the
    criterion written before the GRU was trained on v2, the classical methods of v2, the GRU
    seeds of configs/compare_gru_v2.yaml, and those of Phase 3 drawn dashed."""
    sweep = load_yaml(repo_root / "configs" / "sweep_gru_v2.yaml")
    record = json.loads((repo_root / "results" / "runs" / "2026-12-04_gru_turn_start_sweep"
                         / "sweep.json").read_text(encoding="utf-8"))["scenario"]
    assert sweep["sweep"] == {key: record[key] for key in ("start_times_s", "seed", "runs")}
    assert sweep["datasets"] == "configs/datasets_v2.yaml"
    compare_v2 = load_yaml(repo_root / "configs" / "compare_gru_v2.yaml")["methods"]
    compare_v1 = load_yaml(repo_root / "configs" / "compare_gru.yaml")["methods"]
    methods = sweep["methods"]
    for name in ("KF, best q", "IMM, CV + CT (7 modes)"):
        assert methods[name] == baselines_v2["methods"][name], name
    seeds = [f"GRU, seed {seed}" for seed in (1, 2, 3)]
    old = [f"GRU v1, seed {seed}" for seed in (1, 2, 3)]
    for new_name, old_name in zip(seeds, old, strict=True):
        assert methods[new_name] == compare_v2[new_name]
        assert methods[old_name] == compare_v1[new_name]
    assert sweep["criterion"] == {"max_spread": 0.05, "methods": seeds}
    assert sweep["figure"]["dashed"] == old


def test_the_gain_analysis_of_phase_3_reads_the_models_of_phase_3(repo_root):
    """The GRU models of configs/compare_gru.yaml on data v1, with the turn moved as in the
    turn-start sweep of Phase 3."""
    analysis = load_yaml(repo_root / "configs" / "gain_analysis_gru_v1.yaml")
    record = json.loads((repo_root / "results" / "runs" / "2026-12-04_gru_turn_start_sweep"
                         / "sweep.json").read_text(encoding="utf-8"))["scenario"]
    assert analysis["sweep"] == {key: record[key] for key in ("start_times_s", "seed", "runs")}
    assert analysis["datasets"] == "configs/datasets.yaml"
    compare = load_yaml(repo_root / "configs" / "compare_gru.yaml")["methods"]
    names = [f"GRU v1, seed {seed}" for seed in (1, 2, 3)]
    assert list(analysis["methods"]) == names
    for seed, name in enumerate(names, start=1):
        assert analysis["methods"][name] == compare[f"GRU, seed {seed}"]
    assert analysis["groups"] == {"GRU v1 (3 seeds)": names}


TRANSFORMERS = [f"Transformer, seed {seed}" for seed in (1, 2, 3)]


def test_the_transformer_comparison_adds_its_seeds_to_the_gru_comparison(repo_root):
    """PLAN.md, Faz 4, "Bitti ölçütü": the sets, classical methods and GRU models of
    configs/compare_gru_v2.yaml but K0 (a figure colours at most 8 methods; K0 is scored there)
    and the seeds of configs/train_transformer_v2.yaml; every seed is paired with "KF, best
    q", the IMM and the GRU of the same seed."""
    compare = load_yaml(repo_root / "configs" / "compare_transformer_v2.yaml")
    gru = load_yaml(repo_root / "configs" / "compare_gru_v2.yaml")
    training = load_yaml(repo_root / "configs" / "train_transformer_v2.yaml")
    assert compare["datasets"] == gru["datasets"] == training["datasets"]
    assert compare["sets"] == gru["sets"]
    methods = compare["methods"]
    shared = [name for name in gru["methods"] if name != "KF, fixed gain K0"]
    assert list(methods) == shared + TRANSFORMERS
    assert len(methods) <= len(CATEGORICAL)
    for name in shared:
        assert methods[name] == gru["methods"][name], name
    assert gru["methods"]["KF, fixed gain K0"]["motion"] == training["model"]["base"]
    for seed, name in enumerate(TRANSFORMERS, 1):
        pattern = rf"checkpoints/\d{{4}}-\d{{2}}-\d{{2}}_{training['name']}_seed{seed}/model\.pt"
        assert methods[name]["type"] == "learned_gain"
        assert re.fullmatch(pattern, methods[name]["checkpoint"]), name
        for other in ("KF, best q", "IMM, CV + CT (7 modes)", f"GRU, seed {seed}"):
            assert [name, other] in compare["comparisons"], (name, other)
    assert compare["groups"] == {**gru["groups"], "Transformer (3 seeds)": TRANSFORMERS}


def test_the_transformer_turn_sweep_is_the_sweep_of_the_gru_of_v2(repo_root):
    """The scenario, classical methods and GRU models of configs/sweep_gru_v2.yaml, and the
    transformer models of configs/compare_transformer_v2.yaml. No criterion: the 5 % bound
    was written for the GRU seeds (decision 17); the transformer's spread is reported."""
    sweep = load_yaml(repo_root / "configs" / "sweep_transformer_v2.yaml")
    gru = load_yaml(repo_root / "configs" / "sweep_gru_v2.yaml")
    compare = load_yaml(repo_root / "configs" / "compare_transformer_v2.yaml")["methods"]
    assert (sweep["datasets"], sweep["sweep"]) == (gru["datasets"], gru["sweep"])
    assert "criterion" not in sweep and sweep["figure"] == {"marker": gru["figure"]["marker"]}
    kept = [name for name in gru["methods"] if not name.startswith("GRU v1")]
    assert list(sweep["methods"]) == kept + TRANSFORMERS
    for name in kept:
        assert sweep["methods"][name] == gru["methods"][name], name
    for name in TRANSFORMERS:
        assert sweep["methods"][name] == compare[name], name
    assert sweep["groups"] == {"GRU (3 seeds)": gru["groups"]["GRU (3 seeds)"],
                               "Transformer (3 seeds)": TRANSFORMERS}


def test_the_v2_gain_analysis_reads_the_learned_models_of_the_v2_comparison(repo_root):
    """The GRU and transformer models of configs/compare_transformer_v2.yaml, with the turn
    moved as in the analysis of Phase 3."""
    analysis = load_yaml(repo_root / "configs" / "gain_analysis_v2.yaml")
    compare = load_yaml(repo_root / "configs" / "compare_transformer_v2.yaml")
    v1 = load_yaml(repo_root / "configs" / "gain_analysis_gru_v1.yaml")
    assert analysis["sweep"] == v1["sweep"]
    assert analysis["datasets"] == compare["datasets"] == "configs/datasets_v2.yaml"
    learned = [name for name, spec in compare["methods"].items()
               if spec["type"] == "learned_gain"]
    assert list(analysis["methods"]) == learned
    assert analysis["methods"] == {name: compare["methods"][name] for name in learned}
    assert analysis["groups"] == compare["groups"]


@pytest.mark.parametrize("config", ["search_gru.yaml", "search_gru_v2.yaml"])
def test_search_settings_name_every_searched_value(repo_root, config):
    """Each setting of the GRU search names the hidden size, the layers and the learning
    rate, so the search does not depend on what the base config holds for them."""
    search = load_yaml(repo_root / "configs" / config)
    base = load_yaml(repo_root / search["base"])
    configs = search_configs(search, repo_root)
    assert len(configs) <= search["max_settings"] == 8  # PLAN.md, Faz 4: the same budget
    for key, changes in search["settings"].items():
        assert set(changes["model"]["network"]) == {"hidden_size", "layers"}, key
        assert set(changes["training"]) == {"learning_rate"}, key
        assert configs[key]["name"] == f"{base['name']}_{key}"
        assert configs[key]["train_set"] == "train_30k"
        assert configs[key]["datasets"] == base["datasets"]


def _unsearched(training):
    """A training config without what the search of a GRU chooses and what names the run."""
    kept = {key: value for key, value in training.items()
            if key not in {"name", "description", "selected_in", "datasets"}}
    kept["model"] = {key: value for key, value in kept["model"].items() if key != "network"}
    kept["training"] = {key: value for key, value in kept["training"].items()
                        if key != "learning_rate"}
    return kept


def test_v2_training_repeats_phase_3_on_data_v2(repo_root):
    """PLAN.md, Faz 4, step 4: the GRU is retrained on data v2 with the filter, the features
    and the training of Phase 3; the network and the learning rate are left to the v2 search."""
    old = load_yaml(repo_root / "configs" / "train_gru.yaml")
    new = load_yaml(repo_root / "configs" / "train_gru_v2.yaml")
    assert new["datasets"] == "configs/datasets_v2.yaml" and new["name"] == "gru_v2_30k"
    assert _unsearched(new) == _unsearched(old)


def test_v2_search_repeats_the_search_of_phase_3(repo_root):
    """The same 8 settings, seed and budget as in Phase 3, on the training config of v2."""
    old = load_yaml(repo_root / "configs" / "search_gru.yaml")
    new = load_yaml(repo_root / "configs" / "search_gru_v2.yaml")
    assert new["base"] == "configs/train_gru_v2.yaml"
    changed = {"name", "description", "base"}
    assert {k: v for k, v in new.items() if k not in changed} == {
        k: v for k, v in old.items() if k not in changed}


def test_the_transformer_trains_as_the_gru_with_only_the_network_changed(repo_root):
    """PLAN.md, Faz 4: the same filter, features, training code and training data (v2, 30,000
    tracks) as the GRU; only the network changes (and the device, which changes the time)."""
    gru = load_yaml(repo_root / "configs" / "train_gru_v2.yaml")
    transformer = load_yaml(repo_root / "configs" / "train_transformer_v2.yaml")
    assert transformer["name"] == "transformer_v2_30k"
    assert transformer["datasets"] == gru["datasets"] == "configs/datasets_v2.yaml"
    assert transformer["training"] == gru["training"]
    run = {"device", "threads"}
    assert _unsearched({k: v for k, v in transformer.items() if k not in run}) == _unsearched(
        {k: v for k, v in gru.items() if k not in run})
    assert transformer["model"]["network"]["type"] == "transformer"


def test_the_transformer_search_has_the_budget_and_the_grid_of_the_plan(repo_root):
    """At most 8 settings and one seed each, as for the GRU; the window, the model size and
    the layers from the grid of PLAN.md (Faz 4), 2 to 4 heads, and the learning rates of the
    GRU search. Every setting names all the values searched and a device of `parallel`."""
    search = load_yaml(repo_root / "configs" / "search_transformer_v2.yaml")
    gru = load_yaml(repo_root / "configs" / "search_gru_v2.yaml")
    base = load_yaml(repo_root / search["base"])
    configs = search_configs(search, repo_root)
    assert search["base"] == "configs/train_transformer_v2.yaml"
    assert search["max_settings"] == gru["max_settings"] == 8 and search["seed"] == gru["seed"]
    rates = {setting["training"]["learning_rate"] for setting in gru["settings"].values()}
    for key, changes in search["settings"].items():
        network = changes["model"]["network"]
        assert set(network) == {"window", "d_model", "layers", "heads"}, key
        assert network["window"] in {8, 16, 32} and network["d_model"] in {32, 64}, key
        assert network["layers"] in {1, 2} and network["heads"] in {2, 4}, key
        assert network["d_model"] // network["heads"] == 16, key
        assert set(changes["training"]) == {"learning_rate"}, key
        assert changes["training"]["learning_rate"] in rates, key
        assert changes["device"] in search["parallel"], key
        assert configs[key]["name"] == f"{base['name']}_{key}"
        assert configs[key]["train_set"] == "train_30k"
    assert search["parallel"]["cuda"] <= 4  # GPU memory (6 GB) fits four trainings


def test_the_main_transformer_setting_is_near_the_gru_in_size(repo_root):
    """PLAN.md, Faz 4: a parameter count near the GRU's (118,280 for the GRU chosen in
    Phase 3); the selected setting, 2 layers of d = 64, is within 15 % (the window does not
    change the count: L = 32 has as many as the start of the plan, L = 16)."""
    measurement = MEASUREMENT_MODELS.build({"type": "position", "noise_std_m": 250.0})
    sizes = {
        name: parameter_count(build_learned_filter(
            load_yaml(repo_root / "configs" / name)["model"], 2.0, measurement))
        for name in ("train_gru.yaml", "train_transformer_v2.yaml")
    }
    assert sizes["train_gru.yaml"] == 118_280
    assert abs(sizes["train_transformer_v2.yaml"] / sizes["train_gru.yaml"] - 1) < 0.15


def test_v2_tuning_repeats_the_search_of_phase_2_on_data_v2(repo_root):
    """PLAN.md, Faz 4, step 3: the same grids and starts as in Phase 2, on the validation set
    of data v2."""
    old = load_yaml(repo_root / "configs" / "tuning.yaml")
    new = load_yaml(repo_root / "configs" / "tuning_v2.yaml")
    assert new["datasets"] == "configs/datasets_v2.yaml" and new["set"] == "validation"
    changed = {"name", "description", "datasets"}
    assert {k: v for k, v in new.items() if k not in changed} == {
        k: v for k, v in old.items() if k not in changed}


def test_tuning_starts_are_on_the_grid(repo_root):
    tuning = load_yaml(repo_root / "configs" / "tuning.yaml")
    assert len(grid_values(tuning["kalman"]["accel_std_mps2"])) > 1
    for bank in tuning["imm"]["banks"].values():
        grid = imm_grid(tuning["imm"]["grid"], bank["turn_rates"])
        for start in bank["starts"]:
            params = start_params(start, bank["turn_rates"])
            assert set(params) == set(grid)
            assert all(params[name] in grid[name] for name in grid)


SIZES = ("30k", "60k")


def test_the_size_selection_scores_both_sizes_of_both_learned_filters(repo_root):
    """Decision 19 (docs/analiz_plani.md): the seeds of the GRU and the transformer trained on
    30,000 tracks (those of the Phase 4 comparison) and on 60,000 tracks, one group per method
    and size, on the validation set only."""
    selection = load_yaml(repo_root / "configs" / "select_size_v2.yaml")
    compare = load_yaml(repo_root / "configs" / "compare_transformer_v2.yaml")["methods"]
    assert selection["datasets"] == "configs/datasets_v2.yaml"
    assert selection["sets"] == ["validation"]
    methods = selection["methods"]
    groups = {}
    for label, method in (("GRU", "gru"), ("Transformer", "transformer")):
        names = {size: [f"{label} {size}, seed {seed}" for seed in (1, 2, 3)] for size in SIZES}
        for size in SIZES:
            groups[f"{label} {size} (3 seeds)"] = names[size]
        for seed, name in enumerate(names["30k"], 1):
            assert methods[name] == compare[f"{label}, seed {seed}"], name
        training = load_yaml(repo_root / "configs" / f"train_{method}_v2_60k.yaml")
        for seed, name in enumerate(names["60k"], 1):
            pattern = (rf"checkpoints/\d{{4}}-\d{{2}}-\d{{2}}_{training['name']}"
                       rf"_seed{seed}/model\.pt")
            assert methods[name]["type"] == "learned_gain"
            assert re.fullmatch(pattern, methods[name]["checkpoint"]), name
    assert selection["groups"] == groups
    assert list(methods) == [member for members in groups.values() for member in members]


TEST_SETS = ["test_a", "test_b", "test_c_sigma125", "test_c_sigma500", "test_d", "test_e"]
LEARNED = ("GRU", "Transformer")
BOUND = "Upper bound (known maneuvers)"


def _overall_validation_rmse(run_dir):
    metrics = json.loads((run_dir / "metrics.json").read_text(encoding="utf-8"))
    return {name: score["rmse_m"]["overall"]["value"]
            for name, score in metrics["sets"]["validation"]["methods"].items()}


def _chosen_size(selection, rmse, label):
    """Decision 19: the size whose seeds have the lower mean; equal to 0.1 m keeps 30k."""
    groups = selection["groups"]
    means = {size: np.mean([rmse[name] for name in groups[f"{label} {size} (3 seeds)"]])
             for size in SIZES}
    return "60k" if round(means["60k"], 1) < round(means["30k"], 1) else "30k"


def test_the_main_run_uses_the_tuned_baselines_the_chosen_size_and_the_bound_q(
        repo_root, baselines_v2):
    """docs/analiz_plani.md: the classical methods tuned on validation of v2, the learned seeds
    of the size decision 19 chose in the validation run, and the upper bound with the process
    noise of the lowest overall validation RMSE in the search of decision 20."""
    final = load_yaml(repo_root / "configs" / "final_v2.yaml")
    assert final["datasets"] == "configs/datasets_v2.yaml" and final["sets"] == TEST_SETS
    methods = final["methods"]
    for name in ("KF, low q", "KF, high q", "KF, best q", "IMM, 2 CV modes (proposal)",
                 "IMM, CV + CT (7 modes)"):
        assert methods[name] == baselines_v2["methods"][name], name
    search = load_yaml(repo_root / "configs" / "upper_bound_v2.yaml")["methods"]
    rmse = _overall_validation_rmse(repo_root / "results" / "runs" / "2026-12-06_upper_bound_v2")
    best = min((name for name, spec in search.items() if spec["type"] == "known_maneuvers"),
               key=rmse.__getitem__)
    assert methods[BOUND] == search[best]
    assert final["gap_closed"] == {"baseline": "KF, best q", "bound": BOUND}
    selection = load_yaml(repo_root / "configs" / "select_size_v2.yaml")
    chosen_rmse = _overall_validation_rmse(repo_root / final["size_selected_in"])
    for label in LEARNED:
        size = _chosen_size(selection, chosen_rmse, label)
        seeds = [f"{label}, seed {seed}" for seed in (1, 2, 3)]
        for seed, name in enumerate(seeds, 1):
            assert methods[name] == selection["methods"][f"{label} {size}, seed {seed}"], name
        assert final["groups"][f"{label} (3 seeds)"] == seeds
    lines = [name for name in methods
             if not any(name.startswith(f"{label}, ") for label in LEARNED)]
    assert len(lines) + len(final["groups"]) <= len(CATEGORICAL)  # one colour per line
    pairs = {"Transformer vs IMM (7 modes)": ("Transformer", "IMM, CV + CT (7 modes)"),
             "Transformer vs GRU": ("Transformer", "GRU"),
             "GRU vs IMM (7 modes)": ("GRU", "IMM, CV + CT (7 modes)"),
             "Transformer vs KF, best q": ("Transformer", "KF, best q"),
             "GRU vs KF, best q": ("GRU", "KF, best q")}
    for verdict, (first, second) in pairs.items():
        expected = [[f"{first}, seed {seed}",
                     f"{second}, seed {seed}" if second in LEARNED else second]
                    for seed in (1, 2, 3)]
        assert final["verdicts"][verdict] == expected, verdict
    assert set(final["verdicts"]) == set(pairs)


def test_rq3_scores_every_size_with_the_models_of_the_other_runs(repo_root):
    """The 30k and 60k seeds are those of the decision-19 run, the smaller sizes are trained
    with their RQ3 configs, the reference lines are the methods of the main run."""
    rq3 = load_yaml(repo_root / "configs" / "rq3_v2.yaml")
    final = load_yaml(repo_root / "configs" / "final_v2.yaml")["methods"]
    selection = load_yaml(repo_root / "configs" / "select_size_v2.yaml")["methods"]
    assert rq3["sets"] == ["validation", "test_a"]
    methods = rq3["methods"]
    for name in rq3["rq3"]["references"]:
        assert methods[name] == final[name], name
    assert rq3["rq3"]["against"] == "IMM, CV + CT (7 modes)"
    assert rq3["rq3"]["answer_set"] == "test_a"
    tracks = {"1k": 1000, "3k": 3000, "10k": 10000, "30k": 30000, "60k": 60000}
    for label, method in (("GRU", "gru"), ("Transformer", "transformer")):
        assert rq3["rq3"]["methods"][label] == {
            number: f"{label} {size} (3 seeds)" for size, number in tracks.items()}
        for size in tracks:
            seeds = [f"{label} {size}, seed {seed}" for seed in (1, 2, 3)]
            assert rq3["groups"][f"{label} {size} (3 seeds)"] == seeds
            for seed, name in enumerate(seeds, 1):
                if size in SIZES:
                    assert methods[name] == selection[name], name
                    continue
                training = load_yaml(repo_root / "configs" / f"train_{method}_v2_{size}.yaml")
                pattern = (rf"checkpoints/\d{{4}}-\d{{2}}-\d{{2}}_{training['name']}"
                           rf"_seed{seed}/model\.pt")
                assert re.fullmatch(pattern, methods[name]["checkpoint"]), name


def test_the_ablation_pairs_the_transformer_with_and_without_k0(repo_root):
    """The 30k transformer seeds of Phase 4 and the seeds of configs/train_transformer_v2_direct
    .yaml, paired by number, on validation, Test-A and Test-E."""
    ablation = load_yaml(repo_root / "configs" / "ablation_v2.yaml")
    compare = load_yaml(repo_root / "configs" / "compare_transformer_v2.yaml")["methods"]
    direct = load_yaml(repo_root / "configs" / "train_transformer_v2_direct.yaml")
    assert ablation["sets"] == ["validation", "test_a", "test_e"]
    methods = ablation["methods"]
    assert methods["KF, best q"] == compare["KF, best q"]
    pairs = []
    for seed in (1, 2, 3):
        with_k0, alone = f"Transformer K0 + ΔK, seed {seed}", f"Transformer ΔK alone, seed {seed}"
        assert methods[with_k0] == compare[f"Transformer, seed {seed}"]
        pattern = rf"checkpoints/\d{{4}}-\d{{2}}-\d{{2}}_{direct['name']}_seed{seed}/model\.pt"
        assert re.fullmatch(pattern, methods[alone]["checkpoint"]), alone
        pairs.append([alone, with_k0])
    assert ablation["verdicts"] == {"ΔK alone vs K0 + ΔK": pairs}


def test_the_error_analysis_reads_the_main_run_with_the_planned_tags(repo_root):
    """docs/analiz_plani.md, "Hata analizi": Test-A, 10 worst tracks, the thresholds of the
    plan, the middle seed on the validation set of the decision-19 run."""
    analysis = load_yaml(repo_root / "configs" / "error_analysis_v2.yaml")
    final = load_yaml(repo_root / "configs" / "final_v2.yaml")
    assert re.fullmatch(rf"results/runs/\d{{4}}-\d{{2}}-\d{{2}}_{final['name']}", analysis["run"])
    assert analysis["selection_run"] == final["size_selected_in"]
    assert analysis["set"] == "test_a" and analysis["worst"] == 10
    assert analysis["methods"] == ["KF, best q", "IMM, CV + CT (7 modes)"]
    assert analysis["seeds"] == {label: final["groups"][f"{label} (3 seeds)"] for label in LEARNED}
    assert analysis["tags"] == {"fast_turn_dps": 4.0, "high_acceleration_g": 1.5,
                                "consecutive_gap_s": 20.0, "short_turn_s": 10.0,
                                "early_turn_s": 40.0}


def test_the_60k_turn_sweep_repeats_the_sweep_of_phase_4_with_the_main_models(repo_root):
    """docs/analiz_plani.md, "Dönüş zamanı taraması": the scenario and classical methods of
    the Phase 4 sweep, the learned seeds of the main run, and the 5 % criterion for the GRU."""
    sweep = load_yaml(repo_root / "configs" / "sweep_v2_60k.yaml")
    old = load_yaml(repo_root / "configs" / "sweep_transformer_v2.yaml")
    gru = load_yaml(repo_root / "configs" / "sweep_gru_v2.yaml")
    final = load_yaml(repo_root / "configs" / "final_v2.yaml")["methods"]
    for key in ("datasets", "evaluation", "sweep", "figure"):
        assert sweep[key] == old[key], key
    assert sweep["criterion"] == gru["criterion"]
    assert list(sweep["methods"]) == list(old["methods"])
    for name, spec in sweep["methods"].items():
        source = final if spec["type"] == "learned_gain" else old["methods"]
        assert spec == source[name], name
    assert sweep["groups"] == old["groups"]


@pytest.mark.parametrize("name", ["real_validation_v2"])
def test_the_real_runs_use_the_methods_of_the_main_run_without_the_bound(repo_root, name):
    """Phase 6 scores the Phase 5 methods, trained and tuned on synthetic data only, on the
    real sets; the upper bound is left out (real turns have no constant rate)."""
    final = load_yaml(repo_root / "configs" / "final_v2.yaml")
    real = load_yaml(repo_root / "configs" / f"{name}.yaml")
    expected = {key: spec for key, spec in final["methods"].items()
                if spec["type"] != "known_maneuvers"}
    assert real["methods"] == expected
    assert list(real["methods"]) == list(expected)  # the same colours as in Phase 5
    assert real["groups"] == final["groups"] and real["verdicts"] == final["verdicts"]
    assert real["datasets"] == "configs/realdata.yaml" and "gap_closed" not in real
    datasets = load_yaml(repo_root / "configs" / "realdata.yaml")
    assert set(real["sets"]) <= set(datasets["sets"])


@pytest.mark.parametrize("method,day", [("gru", "2026-12-06"), ("transformer", "2026-12-07")])
def test_the_fine_tunings_follow_the_rules_of_the_phase_6_plan(repo_root, method, day):
    """docs/analiz_plani_faz6.md, "İnce ayarın kuralları": every seed starts from its 60,000-
    track model of the main tables; the same network, features and K0; real training and
    validation days; a tenth of the learning rate, batches of 8, at most 30 whole-segment
    epochs with a patience of 10. The two methods follow the same rule."""
    main = load_yaml(repo_root / "configs" / f"train_{method}_v2.yaml")
    config = load_training_config(
        repo_root / "configs" / f"finetune_{method}_v2_real.yaml", repo_root)
    assert config["base"] == f"configs/train_{method}_v2.yaml"
    assert config["start_from"] == f"checkpoints/{day}_{method}_v2_60k_seed{{seed}}/model.pt"
    assert config["model"] == main["model"] and config["device"] == main["device"]
    assert (config["datasets"], config["train_set"], config["validation_set"]) == (
        "configs/realdata.yaml", "real_train", "real_validation")
    assert config["train_tracks"] is None
    training = config["training"]
    assert training["learning_rate"] == pytest.approx(main["training"]["learning_rate"] / 10)
    assert training["batch_size"] == 8 and training["stages"] == [
        {"piece_steps": None, "epochs": 30, "patience": 10}]
    assert training["lr_decay"] == {"factor": 0.5, "patience": 5, "minimum": 1.0e-6}
    same = ("grad_clip_norm", "min_improvement_m", "validation_batch_size")
    assert all(training[key] == main["training"][key] for key in same)
    sixty = load_training_config(
        repo_root / "configs" / f"train_{method}_v2_60k.yaml", repo_root)
    assert sixty["model"] == config["model"]  # the start models hold this model
    other = "transformer" if method == "gru" else "gru"
    twin = load_training_config(
        repo_root / "configs" / f"finetune_{other}_v2_real.yaml", repo_root)
    assert twin["training"] == training


def test_the_real_tuning_is_the_v2_tuning_of_the_7_mode_bank_with_a_slower_rate(repo_root):
    """docs/analiz_plani_faz6.md: the grids and starts of configs/tuning_v2.yaml on the real
    validation days, the 7-mode bank only, with 0.5 deg/s added to the turn rates."""
    v2 = load_yaml(repo_root / "configs" / "tuning_v2.yaml")
    real = load_yaml(repo_root / "configs" / "tuning_real.yaml")
    assert (real["datasets"], real["set"]) == ("configs/realdata.yaml", "real_validation")
    assert real["kalman"] == v2["kalman"]
    assert real["imm"]["max_sweeps"] == v2["imm"]["max_sweeps"]
    grid = dict(real["imm"]["grid"])
    assert grid.pop("turn_rate_dps") == [0.5, *v2["imm"]["grid"]["turn_rate_dps"]]
    assert grid == {k: v for k, v in v2["imm"]["grid"].items() if k != "turn_rate_dps"}
    bank = "IMM, CV + CT (7 modes)"
    assert real["imm"]["banks"] == {bank: v2["imm"]["banks"][bank]}
    for start in real["imm"]["banks"][bank]["starts"]:
        params = start_params(start, 3)
        options = imm_grid(real["imm"]["grid"], 3)
        assert all(params[name] in options[name] for name in options)


def test_the_real_test_scores_the_synthetic_only_and_the_adapted_methods(repo_root):
    """docs/analiz_plani_faz6.md, "Gerçek doğrulama ve test": the synthetic-only methods of
    the real validation run, then the classical filters retuned on the real validation days
    and the networks fine-tuned from their own seeds; the planned pairs; the same methods on
    the real validation days and on the two real test sets."""
    synthetic = load_yaml(repo_root / "configs" / "real_validation_v2.yaml")
    test = load_yaml(repo_root / "configs" / "real_test_v2.yaml")
    validation = load_yaml(repo_root / "configs" / "real_adapted_validation_v2.yaml")
    assert test["sets"] == ["real_test", "real_test_slow"]
    assert validation["sets"] == ["real_validation"]
    for key in ("datasets", "methods", "groups", "verdicts", "figures"):
        assert validation[key] == test[key], key
    methods = list(test["methods"])
    assert methods[: len(synthetic["methods"])] == list(synthetic["methods"])
    assert {k: test["methods"][k] for k in synthetic["methods"]} == synthetic["methods"]
    selected = load_yaml(repo_root / "results" / "runs" / "2026-12-09_tuning_real" / "selected.yaml")
    assert test["methods"]["KF, best q (real)"] == selected["KF, best q"]
    assert test["methods"]["IMM, CV + CT (7 modes, real)"] == selected["IMM, CV + CT (7 modes)"]
    for net, label in (("gru", "GRU"), ("transformer", "Transformer")):
        for seed in (1, 2, 3):
            spec = test["methods"][f"{label}, fine-tuned, seed {seed}"]
            run = f"2026-12-09_{net}_v2_60k_real_seed{seed}"
            assert spec == {"type": "learned_gain", "checkpoint": f"checkpoints/{run}/model.pt"}
            record = load_yaml(repo_root / "results" / "runs" / run / "config.yaml")
            assert record["training"]["start_from"] == load_training_config(
                repo_root / "configs" / f"finetune_{net}_v2_real.yaml", repo_root)["start_from"]
            assert record["seed"] == seed
    assert len(methods) == len(synthetic["methods"]) + 8
    for name, pairs in synthetic["verdicts"].items():
        assert test["verdicts"][name] == pairs
    adapted = {name: pairs for name, pairs in test["verdicts"].items()
               if name not in synthetic["verdicts"]}
    assert len(adapted) == 5 and all(len(pairs) == 3 for pairs in adapted.values())
    assert all(member in methods for pairs in test["verdicts"].values()
               for pair in pairs for member in pair)
    shown = [name for name in methods if not any(name in g for g in test["groups"].values())]
    shown = [name for name in shown if name not in test["figures"]["hidden"]]
    assert len(shown) + len(test["groups"]) == len(CATEGORICAL)


def test_the_range_bearing_sets_are_the_v2_tracks_with_another_radar(repo_root):
    from kalman_tracking.experiments.factory import build_dataset_specs

    config = load_yaml(repo_root / "configs" / "datasets_v2_rb.yaml")
    ours = build_dataset_specs(config)
    theirs = build_dataset_specs(load_yaml(repo_root / "configs" / "datasets_v2.yaml"))
    pairs = config["checks"]["same_tracks"]["sets"]
    assert config["checks"]["same_tracks"]["config"] == "configs/datasets_v2.yaml"
    assert set(pairs) == set(ours)
    for name, other in pairs.items():
        mine, v2 = dict(ours[name].metadata["spec"]), dict(theirs[other].metadata["spec"])
        assert mine.pop("radar")["type"] == "range_bearing"
        assert v2.pop("radar")["type"] == "position"
        v2.pop("extends", None)
        assert mine == v2, name
        assert ours[name].rng_mode == theirs[other].rng_mode
    radar = {name: ours[name].metadata["spec"]["radar"] for name in ours}
    assert radar["validation"] == {"type": "range_bearing", "range_std_m": 100.0, "bearing_std_deg": 0.2}
    assert radar["test_c_half"]["range_std_m"] == 50.0 and radar["test_c_half"]["bearing_std_deg"] == 0.1
    assert radar["test_c_double"]["range_std_m"] == 200.0
    assert radar["test_c_double"]["bearing_std_deg"] == 0.4


def test_the_range_bearing_scoring_is_the_v2_scoring_with_the_new_radar(repo_root, evaluation):
    scoring = load_yaml(repo_root / "configs" / "evaluation_rb.yaml")
    assert scoring["filter_measurement_model"] == {
        "type": "range_bearing", "range_std_m": 100.0, "bearing_std_deg": 0.2
    }
    assert scoring["locked_sets"] == ["test_a", "test_b", "test_c_half", "test_c_double", "test_d"]
    for key in set(evaluation) | set(scoring):
        if key in ("filter_measurement_model", "locked_sets", "fixed_scenario"):
            continue
        assert scoring[key] == evaluation[key], key
    ours, theirs = dict(scoring["fixed_scenario"]), dict(evaluation["fixed_scenario"])
    ours["recovery"], theirs["recovery"] = dict(ours["recovery"]), dict(theirs["recovery"])
    ours["recovery"].pop("reference"), theirs["recovery"].pop("reference")
    assert ours == theirs
    EvaluationSettings.from_config(scoring)


def test_the_range_bearing_tuning_is_the_v2_tuning_of_the_7_mode_bank(repo_root):
    ours = load_yaml(repo_root / "configs" / "tuning_v2_rb.yaml")
    theirs = load_yaml(repo_root / "configs" / "tuning_v2.yaml")
    assert ours["datasets"] == "configs/datasets_v2_rb.yaml"
    assert ours["evaluation"] == "configs/evaluation_rb.yaml"
    assert ours["set"] == "validation"
    assert ours["kalman"] == theirs["kalman"]
    assert ours["imm"]["grid"] == theirs["imm"]["grid"]
    assert ours["imm"]["max_sweeps"] == theirs["imm"]["max_sweeps"]
    assert list(ours["imm"]["banks"]) == ["IMM, CV + CT (7 modes)"]
    assert ours["imm"]["banks"]["IMM, CV + CT (7 modes)"] == theirs["imm"]["banks"]["IMM, CV + CT (7 modes)"]


def test_the_range_bearing_bound_search_is_that_of_v2(repo_root):
    ours = load_yaml(repo_root / "configs" / "upper_bound_v2_rb.yaml")
    theirs = load_yaml(repo_root / "configs" / "upper_bound_v2.yaml")
    assert ours["sets"] == ["validation"] and ours["evaluation"] == "configs/evaluation_rb.yaml"
    known = {name: spec for name, spec in theirs["methods"].items() if spec["type"] == "known_maneuvers"}
    assert ours["methods"] == known


@pytest.mark.parametrize("network", ["gru", "transformer"])
def test_the_range_bearing_trainings_are_those_of_phase_5_with_the_new_radar(repo_root, network):
    ours = load_training_config(repo_root / "configs" / f"train_{network}_v2_rb.yaml", repo_root)
    theirs = load_training_config(repo_root / "configs" / f"train_{network}_v2_60k.yaml", repo_root)
    assert ours["datasets"] == "configs/datasets_v2_rb.yaml"
    assert ours["evaluation"] == "configs/evaluation_rb.yaml"
    assert (ours["train_set"], ours["train_tracks"]) == ("train_60k", 60000)
    assert ours["name"] == f"{network}_v2_rb_60k"
    for key in ("validation_set", "device", "threads", "training"):
        assert ours[key] == theirs[key], key
    assert ours["model"]["network"] == theirs["model"]["network"]
    assert ours["model"]["features"] == {**theirs["model"]["features"], "distance_scale_m": 100000.0}
    assert set(ours["model"]) == set(theirs["model"]) | {"fade_distance_m"}
    assert ours["model"]["fade_distance_m"] == 5000.0
    # K0's q is the EKF's best q of the tuning on v2_rb
    selected = load_yaml(repo_root / "results/runs/2026-12-09_tuning_v2_rb/selected.yaml")
    assert ours["model"]["base"] == selected["KF, best q"]["motion"]
    scoring = load_yaml(repo_root / "configs" / "evaluation_rb.yaml")
    assert scoring["fixed_scenario"]["recovery"]["reference"] == selected["KF, best q"]
    measurement = MEASUREMENT_MODELS.build(scoring["filter_measurement_model"])
    model = build_learned_filter(ours["model"], 2.0, measurement)
    first = build_learned_filter(theirs["model"], 2.0, MEASUREMENT_MODELS.build(
        {"type": "position", "noise_std_m": 250.0}))
    extra = 128 if network == "gru" else 64  # one more input feature: the predicted distance
    assert parameter_count(model) == parameter_count(first) + extra


RB_TEST_SETS = ["test_a", "test_b", "test_c_half", "test_c_double", "test_d", "test_e"]
K0_LINE = "K0 (before training)"


def test_the_range_bearing_main_run_is_the_phase_5_run_with_the_new_radar(repo_root):
    """docs/analiz_plani_faz7.md, "Yöntemler": the rows of the Phase 5 main run in its order;
    the EKF's q and the 7-mode IMM tuned on validation of v2_rb, the proposal's three as they
    were, the bound q of the lowest overall validation RMSE, and the learned seeds of
    configs/train_{gru,transformer}_v2_rb.yaml (decisions 24 and 26)."""
    ours = load_yaml(repo_root / "configs" / "final_v2_rb.yaml")
    theirs = load_yaml(repo_root / "configs" / "final_v2.yaml")
    assert ours["datasets"] == "configs/datasets_v2_rb.yaml"
    assert ours["evaluation"] == "configs/evaluation_rb.yaml"
    assert ours["sets"] == RB_TEST_SETS
    scoring = load_yaml(repo_root / "configs" / "evaluation_rb.yaml")
    assert set(scoring["locked_sets"]) <= set(ours["sets"])
    methods = ours["methods"]
    assert list(methods) == list(theirs["methods"])  # the same colours as in Phase 5
    selected = load_yaml(repo_root / "results/runs/2026-12-09_tuning_v2_rb/selected.yaml")
    for name in ("KF, best q", "IMM, CV + CT (7 modes)"):
        assert methods[name] == selected[name], name
    for name in ("KF, low q", "KF, high q", "IMM, 2 CV modes (proposal)"):
        assert methods[name] == theirs["methods"][name], name
    search = load_yaml(repo_root / "configs" / "upper_bound_v2_rb.yaml")["methods"]
    rmse = _overall_validation_rmse(repo_root / "results" / "runs" / "2026-12-09_upper_bound_v2_rb")
    assert methods[BOUND] == search[min(search, key=rmse.__getitem__)]
    for label, network in (("GRU", "gru"), ("Transformer", "transformer")):
        training = load_yaml(repo_root / "configs" / f"train_{network}_v2_rb.yaml")
        for seed in (1, 2, 3):
            spec = methods[f"{label}, seed {seed}"]
            assert spec["type"] == "learned_gain"
            pattern = rf"checkpoints/\d{{4}}-\d{{2}}-\d{{2}}_{training['name']}_seed{seed}/model\.pt"
            assert re.fullmatch(pattern, spec["checkpoint"]), (label, seed)
    for key in ("groups", "verdicts", "gap_closed"):
        assert ours[key] == theirs[key], key
    assert ours["figures"]["hidden"] == theirs["figures"]["hidden"]
    assert ours["figures"]["turn_rate_sets"] == theirs["figures"]["turn_rate_sets"]
    noise, interval = ours["figures"]["conditions"].values()
    assert noise == {"test_c_half": 0.5, "test_a": 1, "test_c_double": 2}
    assert interval == {"test_a": 2, "test_d": 4}


def test_the_range_bearing_validation_run_adds_k0_to_the_main_run(repo_root):
    """docs/analiz_plani_faz7.md, "Koşu sırası", step 1: every method of the main run on
    validation, and the learned filters before training (K0, with the q of their configs)."""
    ours = load_yaml(repo_root / "configs" / "validation_v2_rb.yaml")
    final = load_yaml(repo_root / "configs" / "final_v2_rb.yaml")
    assert ours["sets"] == ["validation"]
    for key in ("datasets", "evaluation", "groups", "gap_closed"):
        assert ours[key] == final[key], key
    methods = dict(ours["methods"])
    k0 = methods.pop(K0_LINE)
    assert methods == final["methods"]
    assert list(methods) == list(final["methods"])
    training = load_training_config(repo_root / "configs" / "train_gru_v2_rb.yaml", repo_root)
    assert k0 == {"type": "range_scaled_gain", "motion": training["model"]["base"]}
    assert ours["figures"] == {"hidden": ["KF, low q"]}  # nine lines; eight colours


def test_the_closest_approach_analysis_reads_test_a_of_the_main_run(repo_root):
    """docs/analiz_plani_faz7.md, "Radara yakınlık": Test-A of the main run, 4 equal-count
    bins of the closest approach, every method (the learned ones as the mean of their seeds),
    the excess over the 7-mode IMM."""
    analysis = load_yaml(repo_root / "configs" / "closest_approach_v2_rb.yaml")
    final = load_yaml(repo_root / "configs" / "final_v2_rb.yaml")
    assert analysis["property"] == "closest_approach" and analysis["bins"] == 4
    assert list(analysis["runs"]) == ["test_a"]
    assert re.fullmatch(rf"results/runs/\d{{4}}-\d{{2}}-\d{{2}}_{final['name']}",
                        analysis["runs"]["test_a"])
    assert analysis["reference"] == "IMM, CV + CT (7 modes)"
    for key in ("datasets", "evaluation"):
        assert analysis[key] == final[key], key
    expected = {name: [name] for name in final["methods"]
                if not any(name.startswith(f"{label}, ") for label in LEARNED)}
    expected.update(final["groups"])
    assert analysis["entities"] == expected


@pytest.mark.parametrize("method", ["gru", "transformer"])
def test_the_addendum_fine_tunings_are_those_of_phase_6_on_the_adsb_lol_days(repo_root, method):
    """docs/analiz_plani_faz6_ek.md: the rules of Phase 6, the same start models; only the
    data (and the names) change."""
    phase6 = load_training_config(
        repo_root / "configs" / f"finetune_{method}_v2_real.yaml", repo_root)
    addendum = load_training_config(
        repo_root / "configs" / f"finetune_{method}_v2_adsb.yaml", repo_root)
    changed = {"name", "description", "selected_in", "datasets", "train_set", "validation_set"}
    assert {k: v for k, v in addendum.items() if k not in changed} == {
        k: v for k, v in phase6.items() if k not in changed}
    assert set(addendum) == set(phase6)
    assert (addendum["datasets"], addendum["train_set"], addendum["validation_set"]) == (
        "configs/realdata_adsblol.yaml", "adsb_train", "adsb_validation")
    assert addendum["selected_in"] == "docs/analiz_plani_faz6_ek.md"
    assert addendum["name"] == f"{method}_v2_60k_adsb"


def test_the_addendum_retuning_is_that_of_phase_6_on_the_adsb_lol_validation_day(repo_root):
    """docs/analiz_plani_faz6_ek.md: the grids and starts of Phase 6; only the set changes."""
    phase6 = load_yaml(repo_root / "configs" / "tuning_real.yaml")
    addendum = load_yaml(repo_root / "configs" / "tuning_adsb.yaml")
    changed = {"name", "description", "datasets", "set"}
    assert {k: v for k, v in addendum.items() if k not in changed} == {
        k: v for k, v in phase6.items() if k not in changed}
    assert (addendum["datasets"], addendum["set"]) == (
        "configs/realdata_adsblol.yaml", "adsb_validation")


def test_the_addendum_runs_score_the_three_groups_on_the_adsb_lol_days(repo_root):
    """docs/analiz_plani_faz6_ek.md, "Test (bir kez) ve karşılaştırmalar": the methods of the
    Phase 6 real test, then the classical filters retuned on the adsb.lol validation day and
    the networks fine-tuned on the training days from their own seeds; the planned pairs, the
    primary first; the same methods on the validation day and on the test day; the figures
    show only the methods adapted in the addendum."""
    phase6 = load_yaml(repo_root / "configs" / "real_test_v2.yaml")
    test = load_yaml(repo_root / "configs" / "adsb_test_v2.yaml")
    validation = load_yaml(repo_root / "configs" / "adsb_validation_v2.yaml")
    assert (test["sets"], validation["sets"]) == (["adsb_test"], ["adsb_validation"])
    for key in ("datasets", "evaluation", "methods", "groups", "verdicts", "figures"):
        assert validation[key] == test[key], key
    assert test["datasets"] == "configs/realdata_adsblol.yaml"
    assert set(test["sets"]) | set(validation["sets"]) <= set(
        load_yaml(repo_root / "configs" / "realdata_adsblol.yaml")["sets"])
    methods = list(test["methods"])
    assert methods[: len(phase6["methods"])] == list(phase6["methods"])
    assert {k: test["methods"][k] for k in phase6["methods"]} == phase6["methods"]
    selected = load_yaml(repo_root / "results" / "runs" / "2026-12-11_tuning_adsb" / "selected.yaml")
    assert test["methods"]["KF, best q (adsb.lol)"] == selected["KF, best q"]
    assert test["methods"]["IMM, CV + CT (7 modes, adsb.lol)"] == selected["IMM, CV + CT (7 modes)"]
    for net, label in (("gru", "GRU"), ("transformer", "Transformer")):
        finetune = load_training_config(
            repo_root / "configs" / f"finetune_{net}_v2_adsb.yaml", repo_root)
        for seed in (1, 2, 3):
            run = f"2026-12-11_{net}_v2_60k_adsb_seed{seed}"
            assert test["methods"][f"{label}, adsb.lol, seed {seed}"] == {
                "type": "learned_gain", "checkpoint": f"checkpoints/{run}/model.pt"}
            record = load_yaml(repo_root / "results" / "runs" / run / "config.yaml")
            assert record["seed"] == seed
            for key in ("start_from", "datasets", "train_set", "validation_set"):
                assert record["training"][key] == finetune[key], (run, key)
        assert test["groups"][f"{label}, adsb.lol (3 seeds)"] == [
            f"{label}, adsb.lol, seed {seed}" for seed in (1, 2, 3)]
    assert len(methods) == len(phase6["methods"]) + 8
    assert {k: v for k, v in test["groups"].items() if k in phase6["groups"]} == phase6["groups"]
    assert len(test["groups"]) == len(phase6["groups"]) + 2
    assert list(test["verdicts"]) == [
        "adsb.lol transformer vs IMM (7 modes, adsb.lol)", "adsb.lol transformer vs adsb.lol GRU",
        "adsb.lol GRU vs IMM (7 modes, adsb.lol)", "adsb.lol transformer vs fine-tuned transformer",
        "adsb.lol GRU vs fine-tuned GRU"]
    for pairs in test["verdicts"].values():
        assert len(pairs) == 3 and all(member in methods for pair in pairs for member in pair)
        seeds = [[re.search(r"seed (\d)", m) for m in pair] for pair in pairs]
        assert all(len({s.group(1) for s in pair if s}) == 1 for pair in seeds)
    grouped = {member for members in test["groups"].values() for member in members}
    lines = [name for name in methods if name not in grouped] + list(test["groups"])
    shown = [name for name in lines if name not in test["figures"]["hidden"]]
    assert shown == ["KF, best q (adsb.lol)", "IMM, CV + CT (7 modes, adsb.lol)",
                     "GRU, adsb.lol (3 seeds)", "Transformer, adsb.lol (3 seeds)"]
    assert set(test["figures"]["hidden"]) == set(lines) - set(shown)


def test_the_addendum_speed_change_analysis_is_that_of_phase_6_on_the_test_day(repo_root):
    """docs/analiz_plani_faz6_ek.md: the analysis of Phase 6 on adsb_test, with the
    synthetic-only methods and those adapted to the adsb.lol days."""
    phase6 = load_yaml(repo_root / "configs" / "speed_change_real.yaml")
    ours = load_yaml(repo_root / "configs" / "speed_change_adsb.yaml")
    test = load_yaml(repo_root / "configs" / "adsb_test_v2.yaml")
    for key in ("evaluation", "bins", "reference"):
        assert ours[key] == phase6[key], key
    assert ours["datasets"] == test["datasets"]
    assert list(ours["runs"]) == ["adsb_test"]
    assert re.fullmatch(rf"results/runs/\d{{4}}-\d{{2}}-\d{{2}}_{test['name']}",
                        ours["runs"]["adsb_test"])
    synthetic = list(phase6["entities"])[:4]
    assert {k: ours["entities"][k] for k in synthetic} == {k: phase6["entities"][k] for k in synthetic}
    adapted = {name: ([name] if name in test["methods"] else test["groups"][name])
               for name in ("KF, best q (adsb.lol)", "IMM, CV + CT (7 modes, adsb.lol)",
                            "GRU, adsb.lol (3 seeds)", "Transformer, adsb.lol (3 seeds)")}
    assert ours["entities"] == {**{k: phase6["entities"][k] for k in synthetic}, **adapted}
    assert list(ours["entities"]) == [*synthetic, *adapted]
