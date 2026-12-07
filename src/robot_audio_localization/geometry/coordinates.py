
import numpy as np


def normalize_azimuth(angle_deg: float) -> float:
    """Normalize azimuth to [0, 360)."""
    return float(angle_deg % 360.0)


def azimuth_to_direction(azimuth_deg: float) -> np.ndarray:
    """
    Convert azimuth to a 3D unit direction vector.

    Convention:
        0 degree: +X
        90 degree: +Y
        180 degree: -X
        270 degree: -Y
    """
    angle_rad = np.deg2rad(azimuth_deg)

    return np.array(
        [
            np.cos(angle_rad),
            np.sin(angle_rad),
            0.0,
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
