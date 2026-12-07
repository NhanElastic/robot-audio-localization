import numpy as np
import pytest

from robot_audio_localization.geometry.microphone_array import MicrophoneArray
from robot_audio_localization.data.audio import AudioData
from robot_audio_localization.baselines.pyroomacoustics_estimator import (
    PyroomacousticsDOAEstimator,
)


@pytest.fixture
def microphone_array():
    positions = np.array([
        [0.035, 0.0, -0.035, 0.0],
        [0.0, 0.035, 0.0, -0.035],
        [0.0, 0.0, 0.0, 0.0],
    ])

    return MicrophoneArray(
        positions=positions,
        channel_names=("M0", "M1", "M2", "M3"),
        sample_rate=16000,
    )


@pytest.fixture
def estimator(microphone_array):
    return PyroomacousticsDOAEstimator(
        microphone_array=microphone_array,
        algorithm="MUSIC",
        nfft=512,
    )


def test_estimator_initialization(estimator):
    assert estimator.algorithm == "MUSIC"
    assert estimator.nfft == 512


def test_unsupported_algorithm(microphone_array):
    with pytest.raises(ValueError):
        PyroomacousticsDOAEstimator(
            microphone_array=microphone_array,
            algorithm="INVALID",
        )


def test_sample_rate_mismatch(estimator):
    audio = AudioData(
        signals=np.zeros((4, 16000)),
        sample_rate=44100,
        channel_names=("M0", "M1", "M2", "M3"),
    )

    with pytest.raises(ValueError, match="sample rate"):
        estimator.estimate(audio)


def test_channel_count_mismatch(estimator):
    audio = AudioData(
        signals=np.zeros((3, 16000)),
        sample_rate=16000,
        channel_names=("M0", "M1", "M2"),
    )

    with pytest.raises(ValueError, match="channel count"):
        estimator.estimate(audio)


def test_channel_order_mismatch(estimator):
    audio = AudioData(
        signals=np.zeros((4, 16000)),
        sample_rate=16000,
        channel_names=("M1", "M0", "M2", "M3"),
    )

    with pytest.raises(ValueError, match="channel order"):
        estimator.estimate(audio)


def test_audio_too_short(estimator):
    audio = AudioData(
        signals=np.zeros((4, 256)),
        sample_rate=16000,
        channel_names=("M0", "M1", "M2", "M3"),
    )

    with pytest.raises(ValueError, match="shorter than nfft"):
        estimator.estimate(audio)