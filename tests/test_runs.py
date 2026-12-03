"""Run folders, JSON and YAML records and the results log."""

import json
import math
from datetime import date

import numpy as np
import pytest
import yaml

from kalman_tracking.experiments.runs import (
    LOG_HEADER,
    append_log,
    new_run_directory,
    to_jsonable,
    write_json,
    write_yaml,
)

DAY = date(2026, 12, 3)


def test_run_directories_never_overwrite(tmp_path):
    first = new_run_directory(tmp_path, "baselines", DAY)
    second = new_run_directory(tmp_path, "baselines", DAY)
    third = new_run_directory(tmp_path, "baselines", DAY)
    assert [path.name for path in (first, second, third)] == [
        "2026-12-03_baselines",
        "2026-12-03_baselines_2",
        "2026-12-03_baselines_3",
    ]
    with pytest.raises(ValueError):
        new_run_directory(tmp_path, "two words", DAY)


def test_records_hold_plain_values(tmp_path):
    content = {
        "array": np.array([1.0, math.inf]),
        "number": np.float64(2.5),
        "nested": {"tuple": (np.int64(3), math.nan)},
    }
    assert to_jsonable(content) == {"array": [1.0, None], "number": 2.5,
                                    "nested": {"tuple": [3, None]}}
    path = write_json(tmp_path / "metrics.json", content)
    assert json.loads(path.read_text(encoding="utf-8"))["array"] == [1.0, None]
    path = write_yaml(tmp_path / "config.yaml", {"b": 1, "a": [np.float64(0.5)], "ü": "ö"})
    text = path.read_text(encoding="utf-8")
    assert text.index("b:") < text.index("a:")  # key order is kept
    assert yaml.safe_load(text) == {"b": 1, "a": [0.5], "ü": "ö"}


def test_log_lines(tmp_path):
    log = tmp_path / "results" / "LOG.md"
    append_log(log, DAY, "[run](runs/run/summary.md)", "first | try", "RMSE 1")
    append_log(log, DAY, "run_2", "second\ntry", "RMSE 2")
    text = log.read_text(encoding="utf-8")
    assert text.startswith(LOG_HEADER)
    lines = text[len(LOG_HEADER):].splitlines()
    assert lines == [
        "| 2026-12-03 | [run](runs/run/summary.md) | first / try | RMSE 1 |",
        "| 2026-12-03 | run_2 | second try | RMSE 2 |",
    ]
