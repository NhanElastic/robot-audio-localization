import numpy as np
import pytest

from robot_audio_localization.data.audio import AudioData
from robot_audio_localization.geometry.microphone_array import MicrophoneArray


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
def plane_wave_audio_factory(microphone_array):
    sample_rate = microphone_array.sample_rate
    n_samples = 4096
    source = np.random.default_rng(42).standard_normal(n_samples)
    frequencies = np.fft.rfftfreq(n_samples, d=1 / sample_rate)
    source_spectrum = np.fft.rfft(source)

    def create_plane_wave(azimuth_deg):
        direction = np.array([
            np.cos(np.deg2rad(azimuth_deg)),
            np.sin(np.deg2rad(azimuth_deg)),
        ])
        delays = microphone_array.positions[:2].T @ direction / 343.0
        signals = []
        for delay in delays:
            delay_samples = delay * sample_rate
            phase = np.exp(2j * np.pi * frequencies * delay)
            phase[0] = 1.0
            if n_samples % 2 == 0:
                phase[-1] = np.cos(np.pi * delay_samples)
            signals.append(
                np.fft.irfft(
                    source_spectrum * phase,
                    n=n_samples,
                )
            )

        audio = AudioData(
            signals=np.stack(signals).astype(np.float32),
            sample_rate=sample_rate,
            channel_names=microphone_array.channel_names,
        )
        return audio, azimuth_deg

    return create_plane_wave


@pytest.fixture
def plane_wave_audio(plane_wave_audio_factory):
    return plane_wave_audio_factory(135.0)
