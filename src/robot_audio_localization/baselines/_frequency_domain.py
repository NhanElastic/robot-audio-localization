import time
from abc import ABC, abstractmethod

import numpy as np
from scipy.signal import stft

from robot_audio_localization.baselines.base import BaseDOAEstimator
from robot_audio_localization.data.audio import AudioData
from robot_audio_localization.data.doa_result import DOAResult
from robot_audio_localization.geometry.coordinates import normalize_azimuth
from robot_audio_localization.geometry.microphone_array import MicrophoneArray


class FrequencyDomainDOAEstimator(BaseDOAEstimator, ABC):
    """Shared 2D frequency-domain estimator for planar microphone arrays.

    If no frequency range is supplied, the upper limit is the lower of the
    sample-rate Nyquist frequency and a heuristic spatial-aliasing estimate
    based on the largest nearest-neighbor microphone spacing. This estimate
    does not guarantee an alias-free range for arbitrary array geometries.
    """

    def __init__(
        self,
        microphone_array: MicrophoneArray,
        nfft: int = 512,
        n_grids: int = 360,
        freq_range_hz: tuple[float, float] | None = None,
        sound_speed: float = 343.0,
    ):
        super().__init__(microphone_array)
        self.nfft = nfft
        self.n_grids = n_grids
        self.sound_speed = sound_speed

        if (
            isinstance(self.nfft, bool)
            or not isinstance(self.nfft, (int, np.integer))
            or self.nfft <= 0
            or self.nfft % 2
        ):
            raise ValueError("nfft must be a positive even number")
        if (
            isinstance(self.n_grids, bool)
            or not isinstance(self.n_grids, (int, np.integer))
            or self.n_grids <= 0
        ):
            raise ValueError("n_grids must be a positive integer")
        if not np.isfinite(self.sound_speed) or self.sound_speed <= 0:
            raise ValueError("sound_speed must be finite and positive")
        if microphone_array.num_mics < 2:
            raise ValueError("DOA estimation requires at least two microphones")
        if not np.allclose(
            microphone_array.positions[2],
            microphone_array.positions[2, 0],
        ):
            raise ValueError("2D DOA estimation requires a planar microphone array")

        nyquist = microphone_array.sample_rate / 2
        positions = microphone_array.positions[:2].astype(np.float64)
        pairwise_distances = np.linalg.norm(
            positions[:, :, np.newaxis] - positions[:, np.newaxis, :],
            axis=0,
        )
        np.fill_diagonal(pairwise_distances, np.inf)
        largest_nearest_spacing = float(np.max(np.min(pairwise_distances, axis=1)))
        if not np.isfinite(largest_nearest_spacing) or largest_nearest_spacing <= 0:
            raise ValueError("Microphone positions must not all be identical")
        self.heuristic_spatial_aliasing_limit_hz = (
            self.sound_speed / (2.0 * largest_nearest_spacing)
        )
        self.spatial_aliasing_limit_hz = self.heuristic_spatial_aliasing_limit_hz

        if freq_range_hz is None:
            self.freq_range_hz = (
                300.0,
                min(nyquist, self.heuristic_spatial_aliasing_limit_hz),
            )
        else:
            try:
                frequency_bounds = np.asarray(freq_range_hz, dtype=np.float64)
            except (TypeError, ValueError) as error:
                raise ValueError(
                    "freq_range_hz must contain two finite values"
                ) from error
            if frequency_bounds.shape != (2,):
                raise ValueError(
                    "freq_range_hz must contain two low and high frequencies"
                )
            if not np.all(np.isfinite(frequency_bounds)):
                raise ValueError("freq_range_hz values must be finite")
            self.freq_range_hz = (
                float(frequency_bounds[0]),
                float(frequency_bounds[1]),
            )

        low_freq, high_freq = self.freq_range_hz
        if not (0 < low_freq < high_freq <= nyquist):
            raise ValueError(
                "Invalid frequency range for the configured sample rate"
            )

        self.azimuth_grid_deg = np.arange(self.n_grids) * (360.0 / self.n_grids)
        azimuth_rad = np.deg2rad(self.azimuth_grid_deg)
        self._directions = np.vstack((np.cos(azimuth_rad), np.sin(azimuth_rad)))

        frequencies = np.fft.rfftfreq(
            self.nfft,
            d=1 / microphone_array.sample_rate,
        )
        self._frequency_mask = (
            (frequencies >= low_freq) & (frequencies <= high_freq)
        )
        if not np.any(self._frequency_mask):
            raise ValueError("freq_range_hz contains no nfft frequency bins")

    @property
    @abstractmethod
    def algorithm_name(self) -> str:
        raise NotImplementedError

    @abstractmethod
    def _spatial_spectrum(
        self,
        frequencies: np.ndarray,
        frequency_spectra: np.ndarray,
    ) -> np.ndarray:
        raise NotImplementedError

    def estimate(self, audio: AudioData) -> DOAResult:
        start_time = time.perf_counter()
        self._validate_audio(audio)
        frequencies, frequency_spectra = self._frequency_spectra(audio)
        spectrum = self._spatial_spectrum(frequencies, frequency_spectra)

        if spectrum.ndim != 1 or spectrum.size != self.n_grids:
            raise RuntimeError(
                f"{self.algorithm_name} produced a spectrum with an invalid shape"
            )
        if not np.all(np.isfinite(spectrum)):
            raise RuntimeError(
                f"{self.algorithm_name} produced a non-finite spectrum"
            )

        azimuth = normalize_azimuth(
            float(self.azimuth_grid_deg[int(np.argmax(spectrum))])
        )
        runtime_ms = (time.perf_counter() - start_time) * 1000.0
        return DOAResult(
            azimuth_deg=azimuth,
            algorithm=self.algorithm_name,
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
        if tuple(audio.channel_names) != tuple(self.microphone_array.channel_names):
            raise ValueError("Audio channel order does not match microphone array")
        if audio.num_samples < self.nfft:
            raise ValueError("Audio signal is shorter than nfft")

    def _frequency_spectra(
        self,
        audio: AudioData,
    ) -> tuple[np.ndarray, np.ndarray]:
        spectra = np.stack(
            [
                stft(
                    signal.astype(np.float64, copy=False),
                    fs=audio.sample_rate,
                    window="hann",
                    nperseg=self.nfft,
                    noverlap=self.nfft // 2,
                    boundary="zeros",
                    padded=True,
                )[2]
                for signal in audio.signals
            ]
        )
        frequencies = np.fft.rfftfreq(
            self.nfft,
            d=1 / audio.sample_rate,
        )[self._frequency_mask]
        selected_spectra = spectra[:, self._frequency_mask, :]
        powers = np.sum(np.abs(selected_spectra) ** 2, axis=(0, 2))
        max_power = float(np.max(powers))
        if max_power <= np.finfo(np.float64).tiny:
            raise ValueError("Cannot estimate DOA from silent audio")

        usable_bins = powers > max_power * 1e-12
        return frequencies[usable_bins], selected_spectra[:, usable_bins, :]

    @staticmethod
    def _covariance_matrices(frequency_spectra: np.ndarray) -> np.ndarray:
        return np.einsum(
            "mft,nft->fmn",
            frequency_spectra,
            frequency_spectra.conj(),
            optimize=True,
        ) / frequency_spectra.shape[2]

    def _steering_vectors(self, frequency: float) -> np.ndarray:
        positions = self.microphone_array.positions[:2].astype(np.float64)
        delays = positions.T @ self._directions / self.sound_speed
        return np.exp(2j * np.pi * frequency * delays)
