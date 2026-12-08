import numpy as np
import pytest

from robot_audio_localization.geometry.microphone_array import MicrophoneArray
from robot_audio_localization.geometry.coordinates import (
    normalize_azimuth,
    azimuth_to_direction,
    azimuth_elevation_to_direction,
    angular_error,
)


def test_microphone_array():
    positions = np.zeros((3, 4))

    array = MicrophoneArray(
        positions=positions,
        channel_names=("M0", "M1", "M2", "M3"),
    )

    assert array.num_mics == 4
    assert array.positions.shape == (3, 4)


def test_invalid_geometry():
    with pytest.raises(ValueError):
        MicrophoneArray(
            positions=np.zeros((2, 4)),
            channel_names=("M0", "M1", "M2", "M3"),
        )


def test_azimuth_convention():
    np.testing.assert_allclose(
        azimuth_to_direction(0),
        [1, 0, 0],
        atol=1e-6,
    )

    np.testing.assert_allclose(
        azimuth_to_direction(90),
        [0, 1, 0],
        atol=1e-6,
    )
    np.testing.assert_allclose(
        azimuth_to_direction(180),
        [-1, 0, 0],
        atol=1e-6,
    )
    np.testing.assert_allclose(
        azimuth_to_direction(270),
        [0, -1, 0],
        atol=1e-6,
    )
    np.testing.assert_allclose(
        azimuth_elevation_to_direction(450, 0),
        [0, 1, 0],
        atol=1e-6,
    )
    np.testing.assert_allclose(
        azimuth_elevation_to_direction(0, 90),
        [0, 0, 1],
        atol=1e-6,
    )


def test_normalize_azimuth():
    assert normalize_azimuth(360) == 0
    assert normalize_azimuth(-90) == 270


def test_angular_error():
    assert angular_error(5, 355) == 10
    assert angular_error(180, 0) == 180