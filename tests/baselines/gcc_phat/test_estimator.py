
import numpy as np
import pytest

from robot_audio_localization.geometry.microphone_array import MicrophoneArray
from robot_audio_localization.data.audio import AudioData
from robot_audio_localization.baselines.gcc_phat.estimator import (
    GCCPHATDOAEstimator,
)

def test_estimator_returns_valid_doa():
    positions = np.array([
        [-0.03, 0.03, 0.03, -0.03],
        [-0.03, -0.03, 0.03, 0.03],
        [0.00, 0.00, 0.00, 0.00],
    ])

    channels = ("M0", "M1", "M2", "M3")

    microphone_array = MicrophoneArray(
        positions=positions,
        channel_names=channels,
        sample_rate=16000,
    )

    sample_rate = 16000
    signals = np.random.default_rng(42).standard_normal(
        (4, 2048)
    ).astype(np.float32)

    audio = AudioData(
        signals=signals,
        sample_rate=sample_rate,
        channel_names=channels,
    )

    estimator = GCCPHATDOAEstimator(microphone_array)

    result = estimator.estimate(audio)

    assert np.isfinite(result.azimuth_deg)
    assert 0 <= result.azimuth_deg < 360
    assert result.algorithm == "GCC-PHAT"
    assert result.runtime_ms >= 0
