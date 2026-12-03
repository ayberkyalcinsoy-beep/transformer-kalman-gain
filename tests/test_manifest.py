"""The data manifest and the git provenance of generated files."""

import hashlib
import subprocess

import pytest

from kalman_tracking.datasets.manifest import (
    read_manifest,
    record_in_manifest,
    sha256_of_bytes,
    sha256_of_file,
)
from kalman_tracking.experiments.provenance import git_state


def test_sha256_of_bytes_and_of_the_file_agree(tmp_path):
    content = b"kalman" * 400_000  # larger than one read block
    path = tmp_path / "file.bin"
    path.write_bytes(content)
    assert sha256_of_file(path) == sha256_of_bytes(content) == hashlib.sha256(content).hexdigest()


def test_missing_manifest_reads_as_empty(tmp_path):
    assert read_manifest(tmp_path / "none.json") == {"sets": {}}


def test_records_are_added_replaced_and_kept_in_order(tmp_path):
    path = tmp_path / "data" / "manifest.json"
    records = [("v1/train", "a"), ("v1/validation", "b"), ("v1/test_a", "c"), ("v1/train", "d")]
    for key, digest in records:
        record_in_manifest(path, key, {"sha256": digest})
    manifest = read_manifest(path)
    assert list(manifest["sets"]) == ["v1/test_a", "v1/train", "v1/validation"]
    assert manifest["sets"]["v1/train"] == {"sha256": "d"}
    assert path.read_text(encoding="utf-8").endswith("}\n")


def test_git_state_of_this_repository(repo_root):
    state = git_state(repo_root)
    if state["commit"] is None:
        pytest.skip("git is not available")
    assert len(state["commit"]) == 40 and isinstance(state["dirty"], bool)


def test_run_outputs_do_not_mark_the_code_dirty(tmp_path, monkeypatch):
    # A git setup of its own, so that the test does not depend on the user's git config.
    config = tmp_path / "gitconfig"
    config.write_text("[user]\n\tname = test\n\temail = test@example.com\n", encoding="utf-8")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(config))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    repo = tmp_path / "repo"
    (repo / "results").mkdir(parents=True)
    (repo / "results" / "LOG.md").write_text("runs\n", encoding="utf-8")
    (repo / "code.py").write_text("x = 1\n", encoding="utf-8")

    def git(*args):
        subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)

    try:
        git("init", "-q")
        git("add", ".")
        git("commit", "-q", "-m", "start")
    except (OSError, subprocess.CalledProcessError):
        pytest.skip("git is not available")
    assert git_state(repo)["dirty"] is False
    with open(repo / "results" / "LOG.md", "a", encoding="utf-8") as log:
        log.write("the line of a run\n")  # every run does this
    assert git_state(repo)["dirty"] is False
    (repo / "code.py").write_text("x = 2\n", encoding="utf-8")
    assert git_state(repo)["dirty"] is True


def test_git_state_without_git(tmp_path, monkeypatch):
    assert git_state(tmp_path / "missing") == {"commit": None, "dirty": None}

    def failing(*args, **kwargs):
        raise subprocess.CalledProcessError(128, args[0])

    monkeypatch.setattr(subprocess, "run", failing)
    assert git_state(tmp_path) == {"commit": None, "dirty": None}
