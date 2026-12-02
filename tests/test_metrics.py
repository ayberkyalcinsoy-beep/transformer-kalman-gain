"""Error metrics and phase masks."""

import numpy as np
import pytest

from kalman_tracking.evaluation import (
    AFTER_TURN,
    BEFORE_TURN,
    IN_TURN,
    PeakError,
    peak_error,
    recovery_time,
    rmse,
    single_turn_phases,
    squared_position_error,
    stepwise_rmse,
    window_mask,
)

TIMES = np.array([2.0, 4.0, 6.0, 8.0, 10.0, 12.0, 14.0])


def test_squared_position_error_ignores_the_velocity():
    estimates = np.array([[[3.0, 4.0, 99.0, 99.0], [1.0, 0.0, 0.0, 0.0]]])
    errors = squared_position_error(estimates, np.zeros((1, 2, 4)))
    np.testing.assert_array_equal(errors, [[25.0, 1.0]])


def test_rmse_over_all_and_over_selected_steps():
    squared = np.array([[1.0, 4.0, 9.0], [1.0, 4.0, 9.0]])
    assert rmse(squared) == pytest.approx(np.sqrt(14.0 / 3.0))
    assert rmse(squared, np.array([False, True, True])) == pytest.approx(np.sqrt(6.5))
    with pytest.raises(ValueError):
        rmse(squared, np.array([False, False, False]))


def test_stepwise_rmse_averages_over_tracks():
    squared = np.array([[0.0, 4.0], [2.0, 12.0]])
    np.testing.assert_allclose(stepwise_rmse(squared), np.sqrt([1.0, 8.0]))


def test_peak_error_respects_the_mask():
    step_rmse = np.array([9.0, 1.0, 5.0, 3.0])
    times = TIMES[:4]
    assert peak_error(step_rmse, times) == PeakError(9.0, 2.0)
    assert peak_error(step_rmse, times, times > 2.0) == PeakError(5.0, 6.0)


def test_recovery_time_with_one_and_with_several_consecutive_steps():
    step_rmse = np.array([10.0, 10.0, 3.0, 10.0, 3.0, 3.0, 3.0])
    assert recovery_time(step_rmse, TIMES, start_time_s=2.0, threshold_m=5.0) == 4.0
    assert recovery_time(step_rmse, TIMES, 2.0, 5.0, consecutive_steps=3) == 8.0


def test_recovery_time_ignores_steps_up_to_the_start_time():
    step_rmse = np.array([1.0, 1.0, 10.0, 1.0])
    assert recovery_time(step_rmse, TIMES[:4], start_time_s=4.0, threshold_m=5.0) == 4.0


def test_recovery_time_is_none_when_the_error_never_recovers():
    assert recovery_time(np.full(7, 10.0), TIMES, 2.0, 5.0) is None
    too_short = np.array([10.0, 3.0, 3.0, 10.0])
    assert recovery_time(too_short, TIMES[:4], 0.0, 5.0, consecutive_steps=3) is None
    with pytest.raises(ValueError):
        recovery_time(np.full(7, 10.0), TIMES, 2.0, 5.0, consecutive_steps=0)


def test_window_is_open_at_the_start_and_closed_at_the_end():
    np.testing.assert_array_equal(window_mask(TIMES[:4], 2.0, 6.0), [False, True, True, False])
    np.testing.assert_array_equal(window_mask(TIMES[:4], 4.0), [False, False, True, True])


def test_single_turn_phases_partition_the_steps_after_the_burn_in():
    times = 2.0 * np.arange(1, 136)
    masks = single_turn_phases(times, turn_start_s=120.0, turn_end_s=180.0, burn_in_s=60.0)
    assert {name: int(mask.sum()) for name, mask in masks.items()} == {
        BEFORE_TURN: 30,
        IN_TURN: 30,
        AFTER_TURN: 45,
    }
    np.testing.assert_array_equal(sum(mask.astype(int) for mask in masks.values()), times > 60.0)
    with pytest.raises(ValueError):
        single_turn_phases(times, turn_start_s=50.0, turn_end_s=180.0, burn_in_s=60.0)
