"""Motion and measurement models."""

import numpy as np
import pytest

from kalman_tracking.models import ConstantVelocity, PositionMeasurement


def test_constant_velocity_matrices():
    model = ConstantVelocity(dt_s=2.0, accel_std_mps2=0.5)
    transition = np.array([[1, 0, 2, 0], [0, 1, 0, 2], [0, 0, 1, 0], [0, 0, 0, 1]], dtype=float)
    noise_gain = np.array([[2, 0], [0, 2], [2, 0], [0, 2]], dtype=float)
    np.testing.assert_array_equal(model.transition_matrix, transition)
    np.testing.assert_allclose(model.process_noise, 0.25 * noise_gain @ noise_gain.T)
    assert model.state_dim == 4


def test_constant_velocity_moves_the_position_by_velocity_times_interval():
    model = ConstantVelocity(dt_s=4.0, accel_std_mps2=1.0)
    state = np.array([10.0, -20.0, 3.0, 5.0])
    np.testing.assert_allclose(model.transition_matrix @ state, [22.0, 0.0, 3.0, 5.0])


def test_zero_acceleration_noise_gives_zero_process_noise():
    np.testing.assert_array_equal(ConstantVelocity(2.0, 0.0).process_noise, np.zeros((4, 4)))


def test_model_matrices_are_read_only():
    model = ConstantVelocity(dt_s=2.0, accel_std_mps2=0.5)
    with pytest.raises(ValueError):
        model.transition_matrix[0, 0] = 2.0
    with pytest.raises(ValueError):
        PositionMeasurement(250.0).noise_covariance[0, 0] = 1.0


def test_position_measurement():
    model = PositionMeasurement(noise_std_m=250.0)
    states = np.array([[1.0, 2.0, 3.0, 4.0], [5.0, 6.0, 7.0, 8.0]])
    jacobian = np.array([[1.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0]])
    np.testing.assert_array_equal(model.observe(states), [[1.0, 2.0], [5.0, 6.0]])
    np.testing.assert_array_equal(model.jacobian(states), jacobian)
    np.testing.assert_array_equal(model.observe(states), states @ jacobian.T)
    np.testing.assert_array_equal(model.noise_covariance, 62500.0 * np.eye(2))
    residual = model.residual(np.array([3.0, 3.0]), np.array([1.0, 5.0]))
    np.testing.assert_array_equal(residual, [2.0, -2.0])
    assert model.measurement_dim == 2


@pytest.mark.parametrize("bad", [0.0, -1.0, float("nan")])
def test_invalid_parameters_are_rejected(bad):
    with pytest.raises(ValueError):
        ConstantVelocity(dt_s=bad, accel_std_mps2=1.0)
    with pytest.raises(ValueError):
        PositionMeasurement(noise_std_m=bad)
    if bad != 0.0:
        with pytest.raises(ValueError):
            ConstantVelocity(dt_s=2.0, accel_std_mps2=bad)
