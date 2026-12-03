"""Mode switching of the IMM: transition matrices from mean sojourn times."""

import math

import numpy as np
import pytest

from kalman_tracking.filters import sojourn_transition_matrix, stationary_distribution

# Straight flight exits to either turn; a turn always ends in straight flight.
TO_STRAIGHT = [[0, 0.5, 0.5], [1, 0, 0], [1, 0, 0]]


def test_rows_are_probabilities():
    matrix = sojourn_transition_matrix([60.0, 20.0, 20.0], 2.0, TO_STRAIGHT)
    assert np.all(matrix >= 0.0)
    np.testing.assert_allclose(matrix.sum(axis=1), 1.0)


def test_two_modes_match_the_closed_form():
    a, b, t = 1 / 50.0, 1 / 20.0, 2.0  # exit rates of the two modes
    matrix = sojourn_transition_matrix([50.0, 20.0], t)
    total = a + b
    np.testing.assert_allclose(matrix[0, 1], a / total * (1 - math.exp(-total * t)), rtol=1e-12)
    np.testing.assert_allclose(matrix[1, 0], b / total * (1 - math.exp(-total * t)), rtol=1e-12)


def test_one_chain_for_every_sampling_interval():
    sojourn = [80.0, 15.0, 15.0, 30.0, 30.0]
    two = sojourn_transition_matrix(sojourn, 2.0)
    four = sojourn_transition_matrix(sojourn, 4.0)
    np.testing.assert_allclose(four, two @ two, atol=1e-12)


def test_short_steps_follow_the_sojourn_and_exit_probabilities():
    exits = [[0.0, 0.25, 0.75], [1.0, 0.0, 0.0], [0.6, 0.4, 0.0]]
    matrix = sojourn_transition_matrix([40.0, 10.0, 20.0], 0.001, exits)
    rates = (matrix - np.eye(3)) / 0.001  # approaches the generator
    np.testing.assert_allclose(np.diag(rates), [-1 / 40, -1 / 10, -1 / 20], rtol=1e-3)
    np.testing.assert_allclose(rates[0, 1:] * 40, [0.25, 0.75], rtol=1e-3)
    np.testing.assert_allclose(rates[2, :2] * 20, [0.6, 0.4], rtol=1e-3)


def test_default_exits_are_uniform():
    matrix = sojourn_transition_matrix([30.0, 30.0, 30.0], 2.0)
    off_diagonal = matrix[~np.eye(3, dtype=bool)]
    np.testing.assert_allclose(off_diagonal, off_diagonal[0])


def test_single_mode_never_switches():
    np.testing.assert_array_equal(sojourn_transition_matrix([25.0], 2.0), [[1.0]])


@pytest.mark.parametrize(
    "sojourn, exits",
    [
        ([0.0, 10.0], None),
        ([10.0, math.inf], None),
        ([10.0, 10.0], [[0.5, 0.5], [1.0, 0.0]]),  # exit to itself
        ([10.0, 10.0, 10.0], [[0, 0.5, 0.4], [1, 0, 0], [1, 0, 0]]),  # row does not sum to 1
        ([10.0, 10.0], [[0, 1, 0], [1, 0, 0]]),  # wrong shape
        ([10.0], [[0.0]]),
    ],
)
def test_invalid_chains_are_refused(sojourn, exits):
    with pytest.raises(ValueError):
        sojourn_transition_matrix(sojourn, 2.0, exits)


@pytest.mark.parametrize(
    "sojourn, dt_s",
    [([], 2.0), ([[10.0, 20.0]], 2.0), ([10.0, 20.0], 0.0), ([10.0, 20.0], math.nan)],
)
def test_sojourn_list_and_sampling_interval_are_checked(sojourn, dt_s):
    with pytest.raises(ValueError):
        sojourn_transition_matrix(sojourn, dt_s)


def test_stationary_distribution():
    matrix = np.array([[0.98, 0.02], [0.05, 0.95]])
    stationary = stationary_distribution(matrix)
    np.testing.assert_allclose(stationary, [5 / 7, 2 / 7])
    np.testing.assert_allclose(stationary @ matrix, stationary)
    chain = sojourn_transition_matrix([60.0, 20.0, 20.0], 2.0, TO_STRAIGHT)
    # Alternating straight (60 s) and turns (20 s): 3/4 of the time straight.
    np.testing.assert_allclose(stationary_distribution(chain), [0.75, 0.125, 0.125], atol=1e-12)
