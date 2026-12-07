
import time
import numpy as np
import pyroomacoustics as pra

from robot_audio_localization.geometry.microphone_array import MicrophoneArray
from robot_audio_localization.geometry.coordinates import normalize_azimuth
from robot_audio_localization.data.audio import AudioData
from robot_audio_localization.data.doa_result import DOAResult
from robot_audio_localization.baselines.base import BaseDOAEstimator


DOA_ALGORITHMS = {
    "MUSIC": pra.doa.MUSIC,
    "SRP": pra.doa.SRP,
    "NORMMUSIC": pra.doa.NormMUSIC,
}


class PyroomacousticsDOAEstimator(BaseDOAEstimator):
    """
    DOA estimator using Pyroomacoustics.

    Phase 1:
        - Single source
        - 2D azimuth estimation
        - Planar microphone array
    """

    def __init__(
        self,
        microphone_array: MicrophoneArray,
        nfft: int = 512,
        algorithm: str = "MUSIC",
        n_grids: int = 600,
        freq_range_hz: tuple[float, float] = (300.0, 4000.0),
        sound_speed: float = 343.0,
    ):
        super().__init__(microphone_array)

        self.nfft = nfft
        self.algorithm = algorithm.upper()
        self.n_grids = n_grids
        self.freq_range_hz = freq_range_hz
        self.sound_speed = sound_speed

        if self.algorithm not in DOA_ALGORITHMS:
            raise ValueError(
                f"Unsupported DOA algorithm: {self.algorithm}"
            )

        if self.nfft <= 0 or self.nfft % 2 != 0:
            raise ValueError("nfft must be a positive even number")

        if self.n_grids <= 0:
            raise ValueError("n_grids must be positive")

        if self.sound_speed <= 0:
            raise ValueError("sound_speed must be positive")

        low_freq, high_freq = self.freq_range_hz
        nyquist = microphone_array.sample_rate / 2

        if not (0 < low_freq < high_freq <= nyquist):
            raise ValueError(
                "Invalid frequency range for the configured sample rate"
            )

        # Phase 1 uses 2D localization.
        # All microphones must lie on the same XY plane.
        positions = microphone_array.positions

        if not np.allclose(positions[2], positions[2, 0]):
            raise ValueError(
                "2D DOA estimation requires a planar array "
                "with all microphones at the same Z coordinate"
            )

        # Pyroomacoustics 2D geometry: shape (2, n_mics).
        self.mic_positions_2d = positions[:2, :]

    def estimate(self, audio: AudioData) -> DOAResult:
        start_time = time.perf_counter()

        self._validate_audio(audio)

        signals = audio.signals

        # STFT for each microphone.
        # Expected shape: (n_mics, n_freq_bins, n_frames).
        microphone_stft = np.stack([
            pra.transform.stft.analysis(
                signal.astype(np.float64, copy=False),
                self.nfft,
                self.nfft // 2,
            ).T
            for signal in signals
        ])

        doa_algorithm = self._create_doa_algorithm()

        doa_algorithm.locate_sources(
            microphone_stft,
            num_src=1,
            freq_range=list(self.freq_range_hz),
        )

        if len(doa_algorithm.azimuth_recon) == 0:
            raise RuntimeError("DOA estimator did not return an azimuth")

        # Pyroomacoustics returns azimuth in radians.
        estimated_azimuth_rad = float(
            doa_algorithm.azimuth_recon[0]
        )

        estimated_azimuth_deg = normalize_azimuth(
            np.rad2deg(estimated_azimuth_rad)
        )

        runtime_ms = (
            time.perf_counter() - start_time
        ) * 1000.0

        return DOAResult(
            azimuth_deg=estimated_azimuth_deg,
            algorithm=self.algorithm,
            runtime_ms=runtime_ms,
        )

    def _validate_audio(self, audio: AudioData) -> None:
        if audio.sample_rate != self.microphone_array.sample_rate:
            raise ValueError(
                "Audio sample rate does not match microphone array sample rate"
            )

        if audio.num_mics != self.microphone_array.num_mics:
            raise ValueError(
                "Audio channel count does not match microphone array"
            )

        if audio.channel_names != self.microphone_array.channel_names:
            raise ValueError(
                "Audio channel order does not match microphone array"
            )

        if audio.num_samples < self.nfft:
            raise ValueError(
                "Audio signal is shorter than nfft"
            )

    def _create_doa_algorithm(self):
        algorithm_class = DOA_ALGORITHMS[self.algorithm]

        return algorithm_class(
            self.mic_positions_2d,
            self.microphone_array.sample_rate,
            self.nfft,
            c=self.sound_speed,
            dim=2,
            n_grids=self.n_grids,
        )
