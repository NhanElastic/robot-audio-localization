
import numpy as np
import pytest

from robot_audio_localization.geometry.microphone_array import MicrophoneArray
from robot_audio_localization.baselines.gcc_phat.tdoa_to_doa import (
    estimate_azimuth_from_tdoas,
)

@pytest.fixture
def microphone_array():
    positions = np.array([
        [-0.03, 0.03, 0.03, -0.03],
        [-0.03, -0.03, 0.03, 0.03],
        [0.00, 0.00, 0.00, 0.00],
    ])

    return MicrophoneArray(
        positions=positions,
        channel_names=("M0", "M1", "M2", "M3"),
        sample_rate=16000,
    )


@pytest.mark.parametrize(
    "target_azimuth",
    [0, 45, 90, 135, 180, 225, 270, 315],
)
def test_tdoa_to_doa_known_azimuth(
    microphone_array,
    target_azimuth,
):
    speed_of_sound = 343.0
    angle = np.deg2rad(target_azimuth)

    direction = np.array([
        np.cos(angle),
        np.sin(angle),
    ])

    positions = microphone_array.positions
    n_mics = microphone_array.num_mics

    tdoas = np.zeros((n_mics, n_mics))

    for i in range(n_mics):
        for j in range(i + 1, n_mics):
            delta_position = positions[:2, j] - positions[:2, i]

            tdoa = (
                np.dot(delta_position, direction)
                / speed_of_sound
            )

            tdoas[i, j] = tdoa
            tdoas[j, i] = -tdoa

    estimated = estimate_azimuth_from_tdoas(
        tdoas,
        microphone_array,
        speed_of_sound,
    )

    assert estimated == pytest.approx(
        target_azimuth,
        abs=1e-6,
    )


def test_invalid_tdoa_shape(microphone_array):
    tdoas = np.zeros((3, 3))

    with pytest.raises(ValueError):
        estimate_azimuth_from_tdoas(tdoas, microphone_array)
