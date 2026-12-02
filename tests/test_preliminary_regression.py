"""Regression test: the package reproduces Table 1 of the proposal.

Expected values are the numbers printed in the proposal PDF (300 Monte Carlo runs, seed 42).
"""

import pytest

from kalman_tracking.evaluation import AFTER_TURN, BEFORE_TURN, IN_TURN
from kalman_tracking.experiments.factory import build_preliminary_experiment
from kalman_tracking.experiments.preliminary import format_report

# Position RMSE in metres: before the turn, in the turn, after the turn.
TABLE_1 = {
    "KF, low q": (111, 1226, 1009),
    "KF, high q": (189, 254, 194),
    "IMM, 2 CV modes": (138, 252, 172),
}


@pytest.fixture(scope="module")
def result(preliminary_config):
    return build_preliminary_experiment(preliminary_config).run()


@pytest.mark.parametrize("estimator", TABLE_1)
def test_phase_rmse_matches_table_1(result, estimator):
    by_phase = result.phase_rmse_m[estimator]
    rounded = tuple(round(by_phase[phase]) for phase in (BEFORE_TURN, IN_TURN, AFTER_TURN))
    assert rounded == TABLE_1[estimator]


def test_table_has_exactly_the_three_filters_of_the_proposal(result):
    assert list(result.phase_rmse_m) == list(TABLE_1)
    assert result.monte_carlo_runs == 300


def test_peak_error_of_the_low_q_filter(result):
    assert result.reference_estimator == "KF, low q"
    assert round(result.peak_error_m) == 1777
    assert result.peak_time_after_turn_start_s == 60.0  # the peak is at the end of the turn


def test_recovery_time_of_the_low_q_filter(result):
    assert result.recovery_time_s == 78.0
    before_turn = result.phase_rmse_m["KF, low q"][BEFORE_TURN]
    assert result.recovery_threshold_m == pytest.approx(1.5 * before_turn)


def test_report_shows_the_table(result):
    report = format_report(result)
    assert "KF, low q                  111         1226         1009" in report
    assert "peak error 1777 m, 60 s after the start of the turn" in report
    assert "recovers 78 s after the end of the turn" in report
