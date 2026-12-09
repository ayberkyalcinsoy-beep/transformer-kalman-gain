"""Latitude and longitude to local east-north coordinates in metres.

The tracking is two-dimensional (PLAN.md, Faz 1): every point is placed on the WGS 84
ellipsoid (height 0) and expressed in the east-north-up frame of a reference point; the up
part is dropped. Over a 300 s segment (at most about 80 km) the east-north plane differs from
the ellipsoid by far less than the ADS-B position error.
"""

import numpy as np
import numpy.typing as npt

from kalman_tracking.types import FloatArray

WGS84_A_M = 6378137.0
WGS84_F = 1.0 / 298.257223563
WGS84_E2 = WGS84_F * (2.0 - WGS84_F)


def _ecef(latitude_rad: FloatArray, longitude_rad: FloatArray) -> tuple[FloatArray, ...]:
    """Earth-centred coordinates of points on the ellipsoid."""
    sin_lat = np.sin(latitude_rad)
    normal = WGS84_A_M / np.sqrt(1.0 - WGS84_E2 * sin_lat**2)
    return (
        normal * np.cos(latitude_rad) * np.cos(longitude_rad),
        normal * np.cos(latitude_rad) * np.sin(longitude_rad),
        normal * (1.0 - WGS84_E2) * sin_lat,
    )


def geodetic_to_east_north(
    latitude_deg: npt.ArrayLike,
    longitude_deg: npt.ArrayLike,
    reference_latitude_deg: float,
    reference_longitude_deg: float,
) -> FloatArray:
    """East and north offsets in metres from the reference point, shape (..., 2)."""
    latitude, longitude = np.radians(latitude_deg), np.radians(longitude_deg)
    lat0, lon0 = np.radians(reference_latitude_deg), np.radians(reference_longitude_deg)
    x, y, z = _ecef(latitude, longitude)
    x0, y0, z0 = _ecef(np.asarray(lat0), np.asarray(lon0))
    dx, dy, dz = x - x0, y - y0, z - z0
    east = -np.sin(lon0) * dx + np.cos(lon0) * dy
    north = -np.sin(lat0) * np.cos(lon0) * dx - np.sin(lat0) * np.sin(lon0) * dy + np.cos(lat0) * dz
    return np.stack([east, north], axis=-1)
