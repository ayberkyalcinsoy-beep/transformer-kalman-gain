"""The learned filter of the range and bearing stage (PLAN.md, Faz 7, design 4).

It is `LearnedGainFilter` with the measurement function h(x) of a radar at the origin in
place of the matrix H:

    prediction   x-_k = F x_{k-1}
    measurement  h(x-_k) = (r^, theta^), the range and the bearing of the prediction
    innovation   nu_k = (z_r - r^, wrap(z_theta - theta^)), in metres along the line of
                 sight and across it: (nu_r, r^ nu_theta)
    gain         K_k = K0(r^) + dK_k, in the frame turned to the radar
    update       x_k = x-_k + turn(K_k nu_k), turned back to east and north

K0(r^) is the range-scaled gain of `filters.range_scaled`: the settled alpha-beta gain of
each axis of that frame for the predicted distance. The network's last layer starts at
zero, so before training this filter is `RangeScaledGainFilter`. As in the first stage, the
velocity rows of dK are the network's outputs divided by T.

The network gets the features of KalmanNet, taken in the frame turned to the radar and in
metres, scaled as in the first stage (`RangeBearingFeatures`), and the predicted distance,
because the error of a bearing in metres grows with it.

Near the radar (PLAN.md, Faz 7, design 4, changed on 9 Dec 2026). About 1 % of the
training tracks pass within 5 km of the radar. There a position error of a few hundred
metres turns the predicted bearing by tens of degrees, and K0 is close to the edge of
stability (the cross-range noise r^ sigma_theta is a few metres). The first trainings
diverged on such pieces, even with features in metres. So dK fades out near the radar,

    dK_k = g(r^) dK_net,    g(r^) = r^2 / (r^2 + r0^2),

with r0 = `fade_distance_m` (5 km: g is 0.5 there, 0.94 at 20 km, 0.99 at 50 km): close
to the radar the filter is K0, which tracks those pieces without diverging.

The tracks are not moved to local frames (`local_frame` is False): a range and a bearing
are measured from the radar and do not move with the track. In float32 a position of 200 km
is kept to 0.016 m, far below the noise.
"""

import math
from dataclasses import dataclass

import numpy as np
import torch
from torch import Tensor, nn

from kalman_tracking.filters.range_scaled import MIN_NOISE_STD_M, alpha_beta_gains
from kalman_tracking.learned.features import FeatureScales
from kalman_tracking.learned.filter import FilterOutput
from kalman_tracking.learned.networks import GainNetwork
from kalman_tracking.state import STATE_DIM, VELOCITY
from kalman_tracking.types import FloatArray

MEASUREMENT_DIM = 2  # range, bearing


def wrap(angles: Tensor) -> Tensor:
    """Angles in radians taken to [-pi, pi) (`models.wrap_angle` for tensors)."""
    return torch.remainder(angles + math.pi, 2.0 * math.pi) - math.pi


def observe(states: Tensor) -> Tensor:
    """Range and bearing (..., 2) of states (..., 4) seen from the radar at the origin."""
    east, north = states[..., 0], states[..., 1]
    return torch.stack([torch.hypot(east, north), torch.atan2(north, east)], dim=-1)


def residual(measurements: Tensor, predicted: Tensor) -> Tensor:
    """z - h(x) with the bearing difference wrapped."""
    difference = measurements - predicted
    return torch.stack([difference[..., 0], wrap(difference[..., 1])], dim=-1)


def rotation(cos: Tensor, sin: Tensor) -> Tensor:
    """R (..., 2, 2) for bearings of this cosine and sine (...): R v gives the (radial,
    cross-range) components of an (east, north) vector v, and R^T turns them back. On rows
    of pairs, `rows @ R^T` turns to the radar and `rows @ R` back."""
    return torch.stack([cos, sin, -sin, cos], dim=-1).unflatten(-1, (2, 2))


@dataclass(frozen=True)
class RangeBearingScales:
    """What the features of the range and bearing stage are divided by: the scales of the
    first stage (positions and measurements in metres by `state.position_m`, velocities by
    `state.velocity_mps`) and a distance scale (PLAN.md: 100 km)."""

    state: FeatureScales
    distance_m: float

    def __post_init__(self) -> None:
        if not (math.isfinite(self.distance_m) and self.distance_m > 0.0):
            raise ValueError(f"feature scale 'distance_m' must be positive, got {self.distance_m}")


class RangeBearingFeatures:
    """The features of a step: 2 + 2 + 4 + 4 + 1 = 13 numbers.

        z_k - z_{k-1}        range, and wrapped bearing x r^_k: metres along and across the
                             line of sight, / position_m
        nu_k                 the same
        x_{k-1} - x_{k-2}    in the frame turned to the radar, positions / position_m and
                             velocities / velocity_mps, as in the first stage
        x_{k-1} - x-_{k-1}   the same
        r^_k                 the predicted distance / distance_m

    So the measurement components are in metres, as in the first stage. Divided by the
    bearing noise instead (the design of 9 Dec 2026, before the change), the bearing
    difference of a track 400 m from the radar reached 846 against 30 elsewhere.
    """

    n_features = 13

    def __init__(self, scales: RangeBearingScales) -> None:
        self._scales = scales

    @property
    def scales(self) -> RangeBearingScales:
        return self._scales

    def inverse_scales(self) -> FloatArray:
        """What the 13 numbers are multiplied by, in their order, once the bearings are in
        metres."""
        state = self._scales.state
        positions, velocities = 1.0 / state.position_m, 1.0 / state.velocity_mps
        one_state = [positions, positions, velocities, velocities]
        return np.array([*[positions] * 4, *one_state, *one_state, 1.0 / self._scales.distance_m])

    def __call__(
        self,
        measurement_difference: Tensor,
        innovation: Tensor,
        estimate_difference: Tensor,
        update: Tensor,
        distance: Tensor,
        inverse_scales: Tensor | None = None,
    ) -> Tensor:
        """Features (..., 13) from the two measurement differences (..., 2: range in m,
        wrapped bearing in rad), the two state differences in the turned frame (..., 4) and
        the predicted distance (...), which turns the bearings to metres.

        `inverse_scales` is `inverse_scales()` as a tensor where the features are; the filter
        keeps one, so that no tensor is made at every step.
        """
        in_metres = [
            torch.stack([pair[..., 0], pair[..., 1] * distance], dim=-1)
            for pair in (measurement_difference, innovation)
        ]
        values = torch.cat(
            [*in_metres, estimate_difference, update, distance.unsqueeze(-1)],
            dim=-1,
        )
        if inverse_scales is None:
            inverse_scales = values.new_tensor(self.inverse_scales())
        return values * inverse_scales


class RangeBearingGainFilter(nn.Module):
    """The learned filter of the module docstring.

    Args:
        transition: F of the constant-velocity model, (4, 4).
        accel_std_mps2: its process noise, the q of K0 (PLAN.md: the EKF's best q).
        dt_s: sampling interval T.
        range_std_m, bearing_std_rad: the measurement noise the filters assume, for K0.
        features: turns the filter's differences into the network's input.
        network: gives dK from the features; it needs 8 outputs.
        fade_distance_m: r0 of the fade of dK near the radar (module docstring).

    As in `LearnedGainFilter`, F, K0 and T are rebuilt from the configuration and not saved
    with the weights.
    """

    local_frame = False  # the tracks stay where they are (module docstring)

    def __init__(
        self,
        transition: FloatArray,
        accel_std_mps2: float,
        dt_s: float,
        range_std_m: float,
        bearing_std_rad: float,
        features: RangeBearingFeatures,
        network: GainNetwork,
        fade_distance_m: float,
    ) -> None:
        super().__init__()
        transition = np.asarray(transition, dtype=float)
        if transition.shape != (STATE_DIM, STATE_DIM):
            raise ValueError(f"F must have shape {(STATE_DIM, STATE_DIM)}, got {transition.shape}")
        for name, value in (
            ("sampling interval", dt_s),
            ("acceleration std", accel_std_mps2),
            ("range std", range_std_m),
            ("bearing std", bearing_std_rad),
            ("fade distance", fade_distance_m),
        ):
            if not (math.isfinite(value) and value > 0.0):
                raise ValueError(f"{name} must be positive, got {value}")
        row_scale = np.ones(STATE_DIM)
        row_scale[VELOCITY] = 1.0 / dt_s
        dtype = torch.get_default_dtype()
        self.transition: Tensor
        self.row_scale: Tensor
        self.feature_scale: Tensor
        self.register_buffer("transition", torch.tensor(transition, dtype=dtype), persistent=False)
        self.register_buffer("row_scale", torch.tensor(row_scale, dtype=dtype), persistent=False)
        self.register_buffer(
            "feature_scale", torch.tensor(features.inverse_scales(), dtype=dtype), persistent=False
        )
        self.dt_s = float(dt_s)
        self.accel_std_mps2 = float(accel_std_mps2)
        self.range_std_m = float(range_std_m)
        self.bearing_std_rad = float(bearing_std_rad)
        self.fade_distance_m = float(fade_distance_m)
        # the range noise is the same at every distance, so the radial gains are numbers
        alpha, beta = alpha_beta_gains(self.accel_std_mps2 * self.dt_s**2 / self.range_std_m)
        self._radial_gains = (float(alpha), float(beta) / self.dt_s)
        self.features = features
        self.network = network

    @property
    def dtype(self) -> torch.dtype:
        return self.transition.dtype

    def _cross_gains(self, distance: Tensor) -> tuple[Tensor, Tensor]:
        """The cross-range gains (alpha, beta / T) of K0 for predicted distances (...), in the
        closed form of `filters.range_scaled.alpha_beta_gains`."""
        noise = (distance * self.bearing_std_rad).clamp_min(MIN_NOISE_STD_M)
        index = (self.accel_std_mps2 * self.dt_s**2) / noise
        root = torch.sqrt(index * (index + 8.0))
        share = index / (root + index) ** 2
        return 4.0 * root * share, (8.0 / self.dt_s) * index * share

    def fade(self, distance: Tensor) -> Tensor:
        """g(r^) = r^2 / (r^2 + r0^2), what dK is multiplied by at predicted distances (...)."""
        square = distance.square()
        return square / (square + self.fade_distance_m**2)

    def base_gain(self, distance: Tensor) -> Tensor:
        """K0 in the turned frame, (..., 4, 2), for predicted distances (...): the alpha-beta
        gain of each axis (`filters.range_scaled.range_scaled_gain`)."""
        alpha, beta = self._cross_gains(distance)
        radial_alpha, radial_beta = (torch.full_like(distance, g) for g in self._radial_gains)
        zero = torch.zeros_like(distance)
        rows = [radial_alpha, zero, zero, alpha, radial_beta, zero, zero, beta]
        return torch.stack(rows, dim=-1).unflatten(-1, (STATE_DIM, MEASUREMENT_DIM))

    def forward(
        self, measurements: Tensor, initial: Tensor, keep_gains: bool = False
    ) -> FilterOutput:
        """Filter measurements (batch, n_steps, 2) of range and bearing from the estimates
        `initial` (batch, 4) of the step before the first measurement.

        At the first step the previous measurement is taken as h of the initial estimate
        (with the two-point start, the measurement before), and the two state differences
        as zero. The gains kept are those of the turned frame, K0 + g dK.
        """
        if (
            measurements.ndim != 3
            or measurements.shape[-1] != MEASUREMENT_DIM
            or initial.ndim != 2
            or initial.shape != (measurements.shape[0], STATE_DIM)
        ):
            raise ValueError(
                f"expected measurements (batch, n_steps, 2) and initial (batch, 4), "
                f"got {tuple(measurements.shape)} and {tuple(initial.shape)}"
            )
        batch, n_steps, _ = measurements.shape
        transition_t = self.transition.T
        row_scale = self.row_scale[:, None]
        radial_alpha, radial_beta = self._radial_gains
        memory = self.network.start(batch, measurements)
        # z_k - z_{k-1} does not depend on the estimates: every step at once
        before = torch.cat([observe(initial).unsqueeze(1), measurements], dim=1)[:, :n_steps]
        measurement_differences = residual(measurements, before)
        estimate = initial
        # x_{k-1} - x_{k-2} and x_{k-1} - x-_{k-1}, the update
        changes = initial.new_zeros((batch, 2, STATE_DIM))
        estimates: list[Tensor] = []
        gains: list[Tensor] = []
        for step in range(n_steps):
            prior = estimate @ transition_t
            predicted = observe(prior)
            distance, bearing = predicted[:, 0], predicted[:, 1]
            turn = rotation(torch.cos(bearing), torch.sin(bearing))
            innovation = residual(measurements[:, step], predicted)
            # both state differences turned to the radar at once, as rows of pairs
            local_changes = (changes.view(batch, STATE_DIM, 2) @ turn.transpose(-1, -2)).view(
                batch, 2, STATE_DIM
            )
            features = self.features(
                measurement_differences[:, step],
                innovation,
                local_changes[:, 0],
                local_changes[:, 1],
                distance,
                self.feature_scale,
            )
            correction, memory = self.network.step(features, memory)
            correction = correction.reshape(batch, STATE_DIM, MEASUREMENT_DIM) * row_scale
            correction = correction * self.fade(distance)[:, None, None]
            radial, cross = innovation[:, 0], distance * innovation[:, 1]  # in metres
            cross_alpha, cross_beta = self._cross_gains(distance)
            # K0 nu without the zeros of K0, then dK nu
            local = torch.stack(
                [radial_alpha * radial, cross_alpha * cross, radial_beta * radial, cross_beta * cross],
                dim=-1,
            ) + (correction @ torch.stack([radial, cross], dim=-1).unsqueeze(-1)).squeeze(-1)
            update = (local.view(batch, 2, 2) @ turn).view(batch, STATE_DIM)
            posterior = prior + update
            changes = torch.stack([posterior - estimate, update], dim=1)
            estimate = posterior
            estimates.append(posterior)
            if keep_gains:
                gains.append(self.base_gain(distance) + correction)
        if not estimates:
            empty = measurements.new_zeros((batch, 0, STATE_DIM))
            no_gains = measurements.new_zeros((batch, 0, STATE_DIM, MEASUREMENT_DIM))
            return FilterOutput(empty, no_gains if keep_gains else None)
        return FilterOutput(
            torch.stack(estimates, dim=1), torch.stack(gains, dim=1) if keep_gains else None
        )
