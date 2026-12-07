import numpy as np

from robot_audio_localization.geometry.microphone_array import MicrophoneArray
from robot_audio_localization.data.audio import AudioData
from robot_audio_localization.baselines.pyroomacoustics_estimator import (
    PyroomacousticsDOAEstimator,
)
from experiments.phase1_baseline.visual import plot_doa_2d

# Example geometry for testing only.
# Replace with verified ReSpeaker microphone coordinates later.
mic_positions = np.array([
    [0.035, 0.0, -0.035, 0.0],
    [0.0, 0.035, 0.0, -0.035],
    [0.0, 0.0, 0.0, 0.0],
], dtype=np.float32)

microphone_array = MicrophoneArray(
    positions=mic_positions,
    channel_names=("M0", "M1", "M2", "M3"),
    sample_rate=16000,
)

estimator = PyroomacousticsDOAEstimator(
    microphone_array=microphone_array,
    nfft=512,
    algorithm="MUSIC", #SRP, NORMMUSIC
)

# signals must have shape (4, n_samples).
signals = np.random.randn(4, 16000).astype(np.float32)

audio = AudioData(
    signals=signals,
    sample_rate=16000,
    channel_names=("M0", "M1", "M2", "M3"),
)

result = estimator.estimate(audio)

print("Estimated azimuth:", result.azimuth_deg)
print("Algorithm:", result.algorithm)
print("Runtime:", result.runtime_ms, "ms")

plot_doa_2d(
    mic_positions=microphone_array.positions,
    results=[
        (0.0, result.azimuth_deg),
    ],
)