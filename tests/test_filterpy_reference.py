"""Our Kalman filter and IMM against FilterPy, an independent implementation (PLAN.md, Faz 2)."""

import numpy as np
import pytest

filterpy_kalman = pytest.importorskip("filterpy.kalman")

from kalman_tracking.filters import (  # noqa: E402
    GaussianState,
    InteractingMultipleModel,
    KalmanFilter,
    TwoPointInitializer,
    sojourn_transition_matrix,
)
from kalman_tracking.models import (  # noqa: E402
    ConstantVelocity,
    CoordinatedTurn,
    MotionModel,
    PositionMeasurement,
)
from kalman_tracking.simulation import Segment  # noqa: E402
from kalman_tracking.simulation.trajectory import simulate_segments  # noqa: E402

T = 2.0
MEASUREMENT = PositionMeasurement(250.0)


@pytest.fixture(scope="module")
def tracks():
    """Noisy measurements of a track with two turns, and the start from the first two."""
    trajectory = simulate_segments(
        [Segment(40.0), Segment(50.0, 3.5), Segment(30.0), Segment(40.0, -2.0), Segment(40.0)],
        200.0,
        T,
        (40_000.0, -30_000.0),
        initial_heading_deg=120.0,
    )
    rng = np.random.default_rng(2026)
    positions = trajectory.states[1:, :2]
    measurements = positions + rng.normal(0.0, 250.0, (3, *positions.shape))
    start = TwoPointInitializer(MEASUREMENT, T).initialize(measurements)
    return measurements[:, 2:], start.state


def _filterpy_kalman(motion: MotionModel, mean, covariance):
    kalman = filterpy_kalman.KalmanFilter(dim_x=4, dim_z=2)
    kalman.F = motion.transition_matrix.copy()
    kalman.Q = motion.process_noise.copy()
    kalman.H = MEASUREMENT.jacobian(mean).copy()
    kalman.R = MEASUREMENT.noise_covariance.copy()
    kalman.x = np.array(mean, dtype=float)
    kalman.P = np.array(covariance, dtype=float)
    return kalman


@pytest.mark.parametrize("motion", [ConstantVelocity(T, 6.0), CoordinatedTurn(T, -2.5, 1.0)])
def test_kalman_filter_matches_filterpy(tracks, motion):
    measurements, start = tracks
    means, covariances = KalmanFilter(motion, MEASUREMENT).estimate_gaussian(measurements, start)
    for track in range(measurements.shape[0]):
        reference = _filterpy_kalman(motion, start.mean[track], start.covariance)
        for step, z in enumerate(measurements[track]):
            reference.predict()
            reference.update(z)
            np.testing.assert_allclose(means[track, step], reference.x, rtol=1e-9, atol=1e-6)
            np.testing.assert_allclose(
                covariances[track, step], reference.P, rtol=1e-7, atol=1e-6
            )


def test_imm_matches_filterpy(tracks):
    measurements, start = tracks
    motions = [
        ConstantVelocity(T, 0.2),
        CoordinatedTurn(T, 3.0, 1.0),
        CoordinatedTurn(T, -3.0, 1.0),
    ]
    transition = sojourn_transition_matrix(
        [40.0, 20.0, 20.0], T, [[0, 0.5, 0.5], [1, 0, 0], [1, 0, 0]]
    )
    initial_probabilities = np.array([0.8, 0.1, 0.1])
    imm = InteractingMultipleModel(
        [KalmanFilter(motion, MEASUREMENT) for motion in motions],
        transition,
        initial_probabilities,
    )
    output = imm.run(measurements, start, keep_covariances=True)
    for track in range(measurements.shape[0]):
        reference = filterpy_kalman.IMMEstimator(
            [_filterpy_kalman(motion, start.mean[track], start.covariance) for motion in motions],
            initial_probabilities.copy(),
            transition.copy(),
        )
        for step, z in enumerate(measurements[track]):
            reference.predict()
            reference.update(z)
            np.testing.assert_allclose(output.means[track, step], reference.x, rtol=1e-9, atol=1e-5)
            np.testing.assert_allclose(
                output.covariances[track, step], reference.P, rtol=1e-6, atol=1e-4
            )
            np.testing.assert_allclose(
                output.mode_probabilities[track, step], reference.mu, rtol=1e-7, atol=1e-10
            )


def test_start_state_is_shared_by_all_tracks(tracks):
    _, start = tracks
    assert isinstance(start, GaussianState)
    assert start.covariance.shape == (4, 4)
