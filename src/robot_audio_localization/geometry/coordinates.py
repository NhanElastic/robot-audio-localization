
import numpy as np


def normalize_azimuth(angle_deg: float) -> float:
    """Normalize azimuth to [0, 360)."""
    return float(angle_deg % 360.0)


def azimuth_to_direction(azimuth_deg: float) -> np.ndarray:
    """
    Convert azimuth in degrees to a 3D unit direction vector in the XY plane.

    Convention:
        0 degree: +X
        90 degree: +Y
        180 degree: -X
        270 degree: -Y
    """
    return azimuth_elevation_to_direction(azimuth_deg, 0.0)


def azimuth_elevation_to_direction(
    azimuth_deg: float,
    elevation_deg: float,
) -> np.ndarray:
    """Đổi azimuth và elevation theo độ thành vector hướng 3D đơn vị."""
    azimuth_rad = np.deg2rad(normalize_azimuth(azimuth_deg))
    elevation_rad = np.deg2rad(elevation_deg)

    return np.array(
        [
            np.cos(elevation_rad) * np.cos(azimuth_rad),
            np.cos(elevation_rad) * np.sin(azimuth_rad),
            np.sin(elevation_rad),
        ],
        dtype=np.float32,
    )


def angular_error(
    estimated_deg: float,
    target_deg: float,
) -> float:
    """Return the smallest absolute angular difference in degrees."""
    return float(
        abs((estimated_deg - target_deg + 180.0) % 360.0 - 180.0)
    )
