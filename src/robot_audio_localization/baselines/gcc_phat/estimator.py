import numpy as np
import time

from robot_audio_localization.baselines.base import BaseDOAEstimator
from robot_audio_localization.baselines.gcc_phat.gcc_phat import estimate_tdoas
from robot_audio_localization.baselines.gcc_phat.tdoa_to_doa import (
    estimate_azimuth_from_tdoas,
)
from robot_audio_localization.data.audio import AudioData
from robot_audio_localization.data.doa_result import DOAResult


class GCCPHATDOAEstimator(BaseDOAEstimator):
    def __init__(
        self,
        microphone_array,
        speed_of_sound: float = 343.0,
    ):
        super().__init__(microphone_array)
        self.speed_of_sound = speed_of_sound
        if self.speed_of_sound <= 0:
            raise ValueError("speed_of_sound must be positive")

    def estimate(self, audio: AudioData) -> DOAResult:
        start_time = time.perf_counter()
        if audio.num_mics != self.microphone_array.num_mics:
            raise ValueError("Audio microphone count does not match microphone array")

        if audio.sample_rate != self.microphone_array.sample_rate:
            raise ValueError("Audio sample rate does not match microphone array")

        if tuple(audio.channel_names) != tuple(self.microphone_array.channel_names):
            raise ValueError("Audio channel order does not match microphone array")

        max_distance = np.max(
            np.linalg.norm(
                self.microphone_array.positions[:, :, None]
                - self.microphone_array.positions[:, None, :],
                axis=0,
            )
        )

        max_tau = max_distance / self.speed_of_sound
        tdoas = estimate_tdoas(
            audio.signals,
            audio.sample_rate,
            max_tau=max_tau,
        )
        azimuth = estimate_azimuth_from_tdoas(
            tdoas,
            self.microphone_array,
            self.speed_of_sound,
        )

        runtime_ms = (time.perf_counter() - start_time) * 1000

        return DOAResult(
            azimuth_deg=azimuth,
            algorithm="GCC-PHAT",
            runtime_ms=runtime_ms,
        )
