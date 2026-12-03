"""Building blocks of the tuning: grids, coordinate search and the IMM configs it tries."""

import itertools

import numpy as np
import pytest

from kalman_tracking.experiments.config import ConfigError
from kalman_tracking.experiments.factory import ESTIMATORS
from kalman_tracking.experiments.tuning import (
    coordinate_search,
    grid_values,
    imm_spec,
    kalman_spec,
    neighbours,
    rates_increase,
)
from kalman_tracking.filters import InteractingMultipleModel, KalmanFilter
from kalman_tracking.models import PositionMeasurement


def test_grid_values():
    assert grid_values([1, 2.5]) == [1.0, 2.5]
    values = grid_values({"geomspace": [0.1, 30.0, 31]})
    assert len(values) == 31 and values[0] == 0.1 and values[-1] == 30.0
    assert all(first < second for first, second in itertools.pairwise(values))
    assert all(float(f"{value:.3g}") == value for value in values)
    with pytest.raises(ConfigError):
        grid_values([])


GRID = {"x": [-2, -1, 0, 1, 2, 3], "y": [0, 1, 2, 3, 4], "z": ["a", "b"]}


def _bowl(params):
    """Minimum at x = 1, y = 3, z = "b"; the parameters interact through the x*y term."""
    x, y = params["x"], params["y"]
    return {"overall": (x - 1) ** 2 + (y - 3) ** 2 + 0.5 * (x - 1) * (y - 3)
            + (0.0 if params["z"] == "b" else 1.0)}


def test_coordinate_search_finds_the_minimum():
    calls = []

    def evaluate(params):
        calls.append(dict(params))
        return _bowl(params)

    search = coordinate_search(evaluate, GRID, {"x": -2, "y": 0, "z": "a"}, "overall")
    assert search.best.params == {"x": 1, "y": 3, "z": "b"}
    assert search.best.scores["overall"] == 0.0
    # Every setting is evaluated once, however often the search passes it.
    keys = [tuple(sorted(params.items())) for params in calls]
    assert len(keys) == len(set(keys)) == len(search.trials)
    # The last sweep checked every single change of the optimum.
    rows = neighbours(search.best.params, GRID, {tuple(sorted(t.params.items())): t
                                                 for t in search.trials})
    assert len(rows) == sum(len(values) for values in GRID.values())
    assert min(scores["overall"] for _, _, scores in rows) == 0.0


def test_coordinate_search_respects_the_valid_settings():
    def valid(params):
        return params["x"] <= 0

    search = coordinate_search(_bowl, GRID, {"x": -2, "y": 0, "z": "a"}, "overall", valid=valid)
    assert search.best.params["x"] == 0
    assert all(trial.params["x"] <= 0 for trial in search.trials)


@pytest.mark.parametrize(
    "start",
    [{"x": 0, "y": 0}, {"x": 0.5, "y": 0, "z": "a"}, {"x": 1, "y": 0, "z": "a", "w": 1}],
)
def test_coordinate_search_needs_a_start_on_the_grid(start):
    with pytest.raises(ConfigError):
        coordinate_search(_bowl, GRID, start, "overall")


def test_coordinate_search_needs_a_valid_start():
    with pytest.raises(ConfigError, match="not a valid setting"):
        coordinate_search(_bowl, GRID, {"x": 1, "y": 0, "z": "a"}, "overall",
                          valid=lambda params: params["x"] <= 0)


def test_coordinate_search_stops_after_max_sweeps():
    # One sweep is not enough here: x is chosen while y is still far from its optimum.
    search = coordinate_search(_bowl, GRID, {"x": -2, "y": 0, "z": "a"}, "overall", max_sweeps=1)
    assert search.sweeps == 1
    assert search.best.params == {"x": 2, "y": 3, "z": "b"}
    assert search.best.scores["overall"] == 1.0
    assert neighbours(search.best.params, GRID, {}) == []  # nothing evaluated, nothing listed


def test_cache_is_shared_between_searches():
    cache = {}
    first = coordinate_search(_bowl, GRID, {"x": -2, "y": 0, "z": "a"}, "overall", cache=cache)
    second = coordinate_search(_bowl, GRID, {"x": 3, "y": 4, "z": "b"}, "overall", cache=cache)
    assert first.best.params == second.best.params
    assert len(cache) == len(first.trials) + len(second.trials)


IMM_PARAMS = {
    "cv_accel_std_mps2": 0.1,
    "ct_accel_std_mps2": 2.0,
    "turn_rate_1_dps": 2.0,
    "turn_rate_2_dps": 4.0,
    "straight_sojourn_s": 40.0,
    "turn_sojourn_s": 20.0,
    "turn_exit": "to_straight",
}


def test_imm_spec_builds_left_and_right_turn_modes():
    spec = imm_spec(IMM_PARAMS, 2)
    rates = [mode.get("turn_rate_dps") for mode in spec["modes"]]
    assert rates == [None, 2.0, -2.0, 4.0, -4.0]
    assert spec["sojourn_s"] == [40.0, 20.0, 20.0, 20.0, 20.0]
    exits = np.array(spec["exit_probabilities"])
    np.testing.assert_array_equal(exits[0], [0, 0.25, 0.25, 0.25, 0.25])
    np.testing.assert_array_equal(exits[1:, 0], 1.0)
    uniform = np.array(imm_spec({**IMM_PARAMS, "turn_exit": "uniform"}, 2)["exit_probabilities"])
    np.testing.assert_array_equal(uniform, (1 - np.eye(5)) / 4)
    estimator = ESTIMATORS.build(spec, dt_s=2.0, measurement=PositionMeasurement(250.0))
    assert isinstance(estimator, InteractingMultipleModel)
    np.testing.assert_allclose(estimator.initial_mode_probabilities, [2 / 3] + [1 / 12] * 4)
    with pytest.raises(ConfigError):
        imm_spec({**IMM_PARAMS, "turn_exit": "sideways"}, 2)


def test_kalman_spec():
    estimator = ESTIMATORS.build(kalman_spec(7.5), dt_s=2.0, measurement=PositionMeasurement(250.0))
    assert isinstance(estimator, KalmanFilter)


def test_rates_increase():
    assert rates_increase(IMM_PARAMS)
    assert not rates_increase({**IMM_PARAMS, "turn_rate_2_dps": 2.0})
    assert rates_increase({"turn_rate_1_dps": 3.0})
