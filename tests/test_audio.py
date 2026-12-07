import numpy as np
import pytest

from robot_audio_localization.data.audio import AudioData


def test_audio_data():
    audio = AudioData(
        signals=np.zeros((4, 16000)),
        sample_rate=16000,
        channel_names=("M0", "M1", "M2", "M3"),
    )

    assert audio.num_mics == 4
    assert audio.num_samples == 16000
    assert audio.duration == 1.0


def test_invalid_audio():
    with pytest.raises(ValueError):
        AudioData(
            signals=np.zeros(16000),
            sample_rate=16000,
            channel_names=("M0", "M1", "M2", "M3"),
        )