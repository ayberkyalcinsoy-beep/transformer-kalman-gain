"""Generating and auditing the datasets end to end, on small versions of the real sets."""

import copy
import dataclasses
import json
import subprocess
import sys

import numpy as np
import pytest
import yaml

import kalman_tracking
from kalman_tracking.datasets import save_track_set, simulate_track_set
from kalman_tracking.datasets.manifest import read_manifest
from kalman_tracking.experiments.config import ConfigError
from kalman_tracking.experiments.data_pipeline import (
    DataLayout,
    audit_datasets,
    check_known_scenario,
    draw_figures,
    generate_datasets,
    provenance,
    select_sets,
    write_audit,
    write_json,
)
from kalman_tracking.experiments.factory import build_dataset_specs, build_preliminary_experiment
from kalman_tracking.visualization.datasets import plot_speed_vs_turn_rate

SMALL = {
    "train": 60,
    "train_30k": 90,  # extends train
    "validation": 20,
    "test_a": 20,
    "test_b": 20,
    "test_c_sigma125": 10,
    "test_c_sigma500": 10,
    "test_d": 10,
}  # test_e keeps its 300 runs: it must reproduce the preliminary simulation


@pytest.fixture
def small_config(datasets_config, tmp_path, repo_root):
    """The real config with fewer tracks, writing into a temporary folder."""
    config = copy.deepcopy(datasets_config)
    known = config["checks"]["known_scenario"]
    known["preliminary_config"] = str(repo_root / known["preliminary_config"])
    config["output_dir"] = str(tmp_path / "synthetic")
    config["manifest"] = str(tmp_path / "manifest.json")
    config["results_dir"] = str(tmp_path / "results")
    for name, tracks in SMALL.items():
        config["sets"][name]["tracks"] = tracks
    config["checks"]["turn_step_share"] = [0.2, 0.5]  # a few tracks scatter more
    config["checks"]["matched_model"].update(tracks=500, steps=30)
    config["figures"]["example_tracks"]["count"] = 6
    return config


def test_generate_then_audit(small_config, tmp_path):
    outcomes = generate_datasets(small_config, tmp_path, "small.yaml")
    assert [outcome.status for outcome in outcomes] == ["written"] * 9
    manifest = read_manifest(tmp_path / "manifest.json")["sets"]
    assert sorted(manifest) == sorted(f"v1/{name}" for name in small_config["sets"])
    record = manifest["v1/test_e"]
    assert (record["seed"], record["n_tracks"], record["n_steps"]) == (42, 300, 135)
    assert record["sha256"] == outcomes[-1].sha256 and record["config"] == "small.yaml"
    assert record["file"] == "synthetic/v1/test_e.npz"

    again = generate_datasets(small_config, tmp_path, "small.yaml", names=["test_e"])
    assert again[0].status == "unchanged" and again[0].sha256 == record["sha256"]

    audit, track_sets = audit_datasets(small_config, tmp_path)
    assert audit.passed, audit.failures()
    assert [result.name for result in audit.across_sets] == [
        "distinct_sets",
        "extended_sets",
        "known_scenario",
        "matched_model",
    ]
    assert len(audit.per_set["train"]) == 8 and len(audit.per_set["test_e"]) == 6
    assert len(audit.per_set["train_30k"]) == 8
    extension = audit.across_sets[1].details["pairs"]["train_30k"]
    assert (extension["extends"], extension["tracks_of_extended_set"]) == ("train", 60)
    alone, _ = audit_datasets(small_config, tmp_path, names=["train_30k", "validation"])
    assert alone.passed and [result.name for result in alone.across_sets][:2] == [
        "distinct_sets",
        "extended_sets",
    ]
    assert alone.across_sets[1].details["not_compared"] == {"train_30k": "train"}
    without, _ = audit_datasets(small_config, tmp_path, names=["validation"])
    assert "extended_sets" not in [result.name for result in without.across_sets]
    assert audit.summaries["test_d"]["steps"] == 75

    checks_file, summary_file = write_audit(audit, tmp_path / "results", {"git_commit": None})
    checks = json.loads(checks_file.read_text(encoding="utf-8"))
    assert checks["passed"] is True and checks["failures"] == []
    assert set(checks["sets"]) == set(small_config["sets"])
    assert checks["across_sets"]["known_scenario"]["recovery_time_s"] == 78.0
    summary = json.loads(summary_file.read_text(encoding="utf-8"))
    assert summary["sets"]["train"]["tracks"] == 60

    figures = draw_figures(small_config["figures"], track_sets, tmp_path / "results")
    assert [path.name for path in figures] == [
        "distributions_train.png",
        "speed_vs_turn_rate.png",
        "example_tracks_train.png",
    ]
    assert all(path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n" for path in figures)
    assert draw_figures({}, track_sets, tmp_path / "none") == []


@pytest.fixture
def small_v2_config(datasets_v2_config, tmp_path, repo_root):
    """The v2 config with fewer tracks, writing into a temporary folder."""
    config = copy.deepcopy(datasets_v2_config)
    known = config["checks"]["known_scenario"]
    known["preliminary_config"] = str(repo_root / known["preliminary_config"])
    config["output_dir"] = str(tmp_path / "synthetic")
    config["manifest"] = str(tmp_path / "manifest.json")
    config["results_dir"] = str(tmp_path / "results")
    for name, tracks in SMALL.items():
        config["sets"][name]["tracks"] = 3 * tracks  # the timing checks need some turns
    config["sets"]["train_60k"]["tracks"] = 3 * 2 * SMALL["train_30k"]  # extends train too
    config["checks"]["turn_step_share"] = [0.2, 0.5]
    config["checks"]["matched_model"].update(tracks=500, steps=30)
    config["figures"]["example_tracks"]["count"] = 6
    return config


def test_generate_then_audit_v2(small_v2_config, tmp_path):
    outcomes = generate_datasets(small_v2_config, tmp_path, "small_v2.yaml")
    assert [outcome.status for outcome in outcomes] == ["written"] * 10
    manifest = read_manifest(tmp_path / "manifest.json")["sets"]
    assert sorted(manifest) == sorted(f"v2/{name}" for name in small_v2_config["sets"])
    audit, track_sets = audit_datasets(small_v2_config, tmp_path)
    assert audit.passed, audit.failures()
    extensions = audit.across_sets[1].details  # train_60k starts with train and with train_30k
    assert set(extensions["pairs"]) == {"train_30k", "train_60k"}
    assert extensions["same_parent"]["train_60k / train_30k"]["tracks_of_extended_set"] == 270
    names = [result.name for result in audit.per_set["train"]]
    assert names[-3:] == ["generator_limits", "turn_share", "turn_timing"] and len(names) == 9
    assert len(audit.per_set["test_e"]) == 6  # the fixed scenario has no timing to check
    assert audit.across_sets[2].name == "known_scenario" and audit.across_sets[2].passed
    timing = audit.per_set["test_d"][-1].details
    assert timing["turn"]["track"]["bin_start_s"][-1] == 280.0  # T = 4 s, the same 300 s
    checks = json.loads(write_audit(audit, tmp_path / "results", {})[0].read_text("utf-8"))
    assert checks["sets"]["validation"]["turn_timing"]["passed"] is True
    figures = draw_figures(small_v2_config["figures"], track_sets, tmp_path / "results")
    assert [path.name for path in figures] == [
        "distributions_train.png",
        "speed_vs_turn_rate.png",
        "turn_timing_train.png",
        "example_tracks_train.png",
    ]
    assert all(path.read_bytes()[:4] == bytes([0x89]) + b"PNG" for path in figures)


def test_v2_checks_need_their_timing_settings(small_v2_config, tmp_path):
    generate_datasets(small_v2_config, tmp_path, "small_v2.yaml", names=["validation"])
    checks = {k: v for k, v in small_v2_config["checks"].items() if k != "timing"}
    with pytest.raises(ConfigError, match="missing 'timing' in checks"):
        audit_datasets({**small_v2_config, "checks": checks}, tmp_path, ["validation"])


def test_changed_content_is_refused_unless_forced(small_config, tmp_path):
    first = generate_datasets(small_config, tmp_path, "small.yaml", names=["validation"])[0]
    changed = copy.deepcopy(small_config)
    changed["sets"]["validation"]["seed"] = 999
    refused = generate_datasets(changed, tmp_path, "small.yaml", names=["validation"])[0]
    assert refused.status == "refused"
    def recorded():
        return read_manifest(tmp_path / "manifest.json")["sets"]["v1/validation"]["sha256"]

    assert recorded() == first.sha256
    forced = generate_datasets(changed, tmp_path, "small.yaml", ["validation"], force=True)[0]
    assert forced.status == "overwritten"
    assert recorded() == forced.sha256


def test_audit_reports_missing_and_replaced_files(small_config, tmp_path):
    generate_datasets(small_config, tmp_path, "small.yaml", names=["validation", "test_a"])
    layout = DataLayout.from_config(small_config, tmp_path)
    layout.file_of("validation").unlink()
    spec = build_dataset_specs(small_config)["test_a"]
    replacement = simulate_track_set(dataclasses.replace(spec, seed=12345))
    save_track_set(replacement, layout.file_of("test_a"))
    audit, _ = audit_datasets(small_config, tmp_path, names=["validation", "test_a"])
    assert not audit.passed
    assert sorted(audit.failures()) == [
        "test_a: file_matches_manifest",
        "test_a: regeneration_is_byte_identical",
        "validation: file_matches_manifest",
        "validation: regeneration_is_byte_identical",
    ]


def test_known_scenario_check_detects_other_noise(datasets_config, preliminary_config):
    spec = build_dataset_specs(datasets_config)["test_e"]
    other = simulate_track_set(dataclasses.replace(spec, seed=43))
    result = check_known_scenario(other, build_preliminary_experiment(preliminary_config))
    assert not result.passed and result.details["max_relative_difference"] > 1e-3


def test_set_selection_and_paths(small_config, tmp_path):
    assert select_sets(["a", "b"], None) == ["a", "b"]
    assert select_sets(["a", "b"], ["b", "a", "b"]) == ["b", "a"]
    with pytest.raises(ConfigError, match="unknown set"):
        generate_datasets(small_config, tmp_path, "small.yaml", names=["nope"])
    layout = DataLayout.from_config(small_config, tmp_path / "elsewhere")
    assert layout.show(tmp_path / "x.npz") == (tmp_path / "x.npz").as_posix()


def test_json_writer_and_provenance(tmp_path, repo_root):
    values = {"a": np.float64(1.5), "b": np.arange(3), "c": np.int64(2)}
    path = write_json(tmp_path / "x.json", values)
    assert json.loads(path.read_text(encoding="utf-8")) == {"a": 1.5, "b": [0, 1, 2], "c": 2}
    with pytest.raises(TypeError):
        write_json(tmp_path / "y.json", {"a": object()})
    record = provenance(repo_root)
    assert record["numpy_version"] == np.__version__
    assert record["package_version"] == kalman_tracking.__version__


def test_scripts_generate_and_check_with_one_command_each(small_config, tmp_path, repo_root):
    small_config["sets"] = {name: small_config["sets"][name] for name in ("validation", "test_b")}
    small_config["checks"].pop("matched_model")
    config_path = tmp_path / "small.yaml"
    config_path.write_text(yaml.safe_dump(small_config), encoding="utf-8")

    def run(script, *arguments):
        return subprocess.run(
            [sys.executable, str(repo_root / "scripts" / script), "--config", str(config_path)]
            + list(arguments),
            capture_output=True,
            text=True,
        )

    generated = run("generate_data.py")
    assert generated.returncode == 0, generated.stderr
    assert "written" in generated.stdout
    checked = run("check_data.py")
    assert checked.returncode == 0, checked.stdout + checked.stderr
    assert "all checks passed" in checked.stdout
    assert (tmp_path / "results" / "speed_vs_turn_rate.png").exists()
    assert run("generate_data.py", "--sets", "nope").returncode == 2

    small_config["sets"]["validation"]["seed"] = 999
    config_path.write_text(yaml.safe_dump(small_config), encoding="utf-8")
    assert run("generate_data.py").returncode == 1  # the frozen file is not overwritten
    failed = run("check_data.py")
    assert failed.returncode == 1 and "FAILED" in failed.stdout


def test_progress_reports_and_figure_limits(small_config, tmp_path):
    seen = []
    generate_datasets(small_config, tmp_path, "small.yaml", ["test_d"], report=seen.append)
    checks = {**small_config["checks"], "matched_model": None}
    audit_datasets(
        {**small_config, "checks": checks},
        tmp_path,
        ["test_d"],
        report=lambda name, _: seen.append(name),
    )
    assert [getattr(item, "name", item) for item in seen] == ["test_d", "test_d"]
    with pytest.raises(ValueError, match="expected 1 to 3 sets"):
        plot_speed_vs_turn_rate([], tmp_path / "empty.png")
