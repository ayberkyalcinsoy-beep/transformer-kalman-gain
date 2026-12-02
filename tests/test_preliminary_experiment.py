"""The preliminary experiment runner on scenarios other than the one in the proposal."""

import copy

import pytest

from kalman_tracking.experiments.factory import build_preliminary_experiment
from kalman_tracking.experiments.preliminary import format_report


def _with_segments(config, segments, monte_carlo_runs=20):
    """Copy of the preliminary config with another list of (duration_s, turn_rate_dps) legs."""
    changed = copy.deepcopy(config)
    changed["scenario"]["segments"] = [
        {"duration_s": duration_s, "turn_rate_dps": turn_rate_dps}
        for duration_s, turn_rate_dps in segments
    ]
    changed["monte_carlo_runs"] = monte_carlo_runs
    return changed


@pytest.mark.parametrize(
    "segments",
    [
        [(60.0, 0.0), (120.0, 0.0)],  # no turn
        [(60.0, 0.0), (60.0, 3.0), (60.0, 0.0), (60.0, -3.0)],  # two turns
    ],
)
def test_scenario_must_contain_exactly_one_turn(preliminary_config, segments):
    experiment = build_preliminary_experiment(_with_segments(preliminary_config, segments))
    with pytest.raises(ValueError, match="exactly one turn"):
        experiment.run()


def test_filter_that_does_not_recover_is_reported(preliminary_config):
    # The low-q filter needs 78 s to recover; here the track ends 20 s after the turn.
    segments = [(60.0, 0.0), (60.0, 0.0), (60.0, 3.0), (20.0, 0.0)]
    result = build_preliminary_experiment(_with_segments(preliminary_config, segments)).run()
    assert result.recovery_time_s is None
    assert "does not recover before the end of the track" in format_report(result)
