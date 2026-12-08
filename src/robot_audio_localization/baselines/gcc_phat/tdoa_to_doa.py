
import numpy as np

from robot_audio_localization.geometry.microphone_array import MicrophoneArray
from robot_audio_localization.geometry.coordinates import normalize_azimuth


def estimate_azimuth_from_tdoas(
    tdoas: np.ndarray,
    microphone_array: MicrophoneArray,
    speed_of_sound: float = 343.0,
) -> float:
    tdoas = np.asarray(tdoas, dtype=np.float64)
    positions = np.asarray(
        microphone_array.positions,
        dtype=np.float64,
    )

    n_mics = microphone_array.num_mics

    if tdoas.shape != (n_mics, n_mics):
        raise ValueError("TDOA matrix shape must match the number of microphones")
    if not np.all(np.isfinite(tdoas)):
        raise ValueError("TDOA matrix must contain finite values")
    if not np.allclose(tdoas, -tdoas.T, atol=1e-9):
        raise ValueError("TDOA matrix must be antisymmetric")
    if not np.allclose(np.diag(tdoas), 0.0, atol=1e-9):
        raise ValueError("TDOA matrix diagonal must be zero")
    if not np.isfinite(speed_of_sound) or speed_of_sound <= 0:
        raise ValueError("speed_of_sound must be finite and positive")

    pairs = [
        (i, j)
        for i in range(n_mics)
        for j in range(i + 1, n_mics)
    ]

    A = np.zeros((len(pairs), 2), dtype=np.float64)
    b = np.zeros(len(pairs), dtype=np.float64)

    for k, (i, j) in enumerate(pairs):
        A[k] = positions[:2, j] - positions[:2, i]
        b[k] = speed_of_sound * tdoas[i, j]

    if np.linalg.matrix_rank(A) < 2:
        raise ValueError("Microphone geometry must span two dimensions")

    direction, _, _, _ = np.linalg.lstsq(A, b, rcond=None)

    if not np.all(np.isfinite(direction)):
        raise ValueError("Least squares produced an invalid direction")

    if np.linalg.norm(direction) < 1e-10:
        raise ValueError("Cannot determine azimuth from the given TDOAs")

    azimuth_rad = np.arctan2(direction[1], direction[0])
    azimuth_deg = np.rad2deg(azimuth_rad)

    return normalize_azimuth(azimuth_deg)
