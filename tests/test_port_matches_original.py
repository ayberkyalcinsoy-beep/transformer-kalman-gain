"""The package against the original preliminary script, used as an oracle.

The original script runs its whole simulation at import time, so only the part that defines
its functions is executed here. Both implementations then filter the same measurements.
"""

from types import SimpleNamespace

import numpy as np
import pytest

from kalman_tracking.filters import GaussianState, InteractingMultipleModel, KalmanFilter
from kalman_tracking.models import ConstantVelocity, PositionMeasurement
from kalman_tracking.simulation import Segment, simulate_segments

MARKER = "\nXt = simulate_truth()\n"


@pytest.fixture(scope="module")
def original(repo_root):
    path = repo_root / "scripts" / "preliminary" / "on_simulasyon.py"
    source = path.read_text(encoding="utf-8")
    assert MARKER in source, "the original script changed; this test needs updating"
    namespace: dict = {}
    exec(compile(source.split(MARKER)[0], str(path), "exec"), namespace)
    return SimpleNamespace(**namespace)


@pytest.fixture(scope="module")
def case(original):
    truth = original.simulate_truth()
    rng = np.random.default_rng(123)
    measurements = truth[1:, :2] + rng.normal(0.0, original.R_STD, (4, len(truth) - 1, 2))
    covariance = np.diag([original.R_STD**2, original.R_STD**2, 20.0**2, 20.0**2])
    return SimpleNamespace(measurements=measurements, mean=truth[0], covariance=covariance)


def test_closed_form_truth_stays_within_the_integration_error_of_the_original(original):
    segments = [Segment(duration, rate) for duration, rate in original.SEGMENTS]
    exact = simulate_segments(segments, original.V0, original.T)
    numerical = original.simulate_truth()
    gap = np.linalg.norm(exact.states[:, :2] - numerical[:, :2], axis=1)
    # The original integrates with 0.01 s steps and uses the heading at the end of each
    # step, which shifts the position by up to speed x step = 1.1 m after the turn.
    assert gap.max() == pytest.approx(original.V0 * original.T / 200, rel=1e-3)
    np.testing.assert_allclose(exact.states[:, 2:], numerical[:, 2:], atol=1e-9)


@pytest.mark.parametrize("accel_std", [0.5, 6.0])
def test_kalman_filter_matches_the_original(original, case, accel_std):
    kalman = KalmanFilter(
        ConstantVelocity(original.T, accel_std), PositionMeasurement(original.R_STD)
    )
    ours = kalman.estimate(case.measurements, GaussianState(case.mean, case.covariance))
    for run, measurements in enumerate(case.measurements):
        theirs = original.kalman(measurements, case.mean, case.covariance, accel_std)[1:]
        np.testing.assert_allclose(ours[run], theirs, rtol=0, atol=1e-6)


def test_imm_matches_the_original(original, case):
    measurement = PositionMeasurement(original.R_STD)
    modes = [
        KalmanFilter(ConstantVelocity(original.T, std), measurement) for std in original.IMM_SIGS
    ]
    imm = InteractingMultipleModel(modes, original.IMM_PI, original.IMM_MU0)
    ours = imm.estimate(case.measurements, GaussianState(case.mean, case.covariance))
    for run, measurements in enumerate(case.measurements):
        theirs = original.imm(
            measurements,
            case.mean,
            case.covariance,
            original.IMM_SIGS,
            original.IMM_PI,
            original.IMM_MU0,
        )[1:]
        np.testing.assert_allclose(ours[run], theirs, rtol=0, atol=1e-6)
