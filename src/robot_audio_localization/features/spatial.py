from dataclasses import dataclass
from itertools import combinations

import numpy as np
from scipy.signal import stft


@dataclass(frozen=True)
class SpatialFeatures:
    """CNN-ready phase and covariance features for one multichannel recording."""

    ipd_cos_sin: np.ndarray
    covariance_real_imag: np.ndarray
    frequencies_hz: np.ndarray
    microphone_pairs: tuple[tuple[int, int], ...]


def extract_ipd_covariance(
    signals: np.ndarray,
    sample_rate: int,
    nfft: int = 512,
) -> SpatialFeatures:
    """Extract pairwise IPD and time-averaged spatial covariance features.

    Args:
        signals: Multichannel audio with shape ``(n_mics, n_samples)``.
        sample_rate: Audio sample rate in Hz.
        nfft: Even STFT window size; the hop size is ``nfft // 2``.

    Returns:
        IPD cosine/sine features with shape
        ``(n_pairs, 2, n_frequencies, n_frames)`` and covariance real/imaginary
        features with shape ``(2, n_frequencies, n_mics, n_mics)``.
        The IPD channels represent ``phase_i - phase_j`` for each pair
        ``(i, j)`` in lexicographic order. Covariance is averaged over frames.
    """
    signals = np.asarray(signals)
    if signals.ndim != 2:
        raise ValueError("signals must have shape (n_mics, n_samples)")
    if (
        isinstance(sample_rate, bool)
        or not isinstance(sample_rate, (int, np.integer))
        or sample_rate <= 0
    ):
        raise ValueError("sample_rate must be a positive integer")
    if (
        isinstance(nfft, bool)
        or not isinstance(nfft, (int, np.integer))
        or nfft <= 0
        or nfft % 2
    ):
        raise ValueError("nfft must be a positive even integer")
    if signals.shape[0] < 2:
        raise ValueError("IPD and covariance features require at least two mics")
    if signals.shape[1] < nfft:
        raise ValueError("Audio signal is shorter than nfft")
    if not np.all(np.isfinite(signals)):
        raise ValueError("signals must contain only finite values")

    signals = signals.astype(np.float64, copy=False)
    spectra = np.stack(
        [
            stft(
                signal,
                fs=sample_rate,
                window="hann",
                nperseg=nfft,
                noverlap=nfft // 2,
                boundary="zeros",
                padded=True,
            )[2]
            for signal in signals
        ]
    )
    if not np.all(np.isfinite(spectra)):
        raise ValueError("STFT produced non-finite values")

    microphone_pairs = tuple(combinations(range(signals.shape[0]), 2))
    ipd_cos_sin = np.zeros(
        (len(microphone_pairs), 2, spectra.shape[1], spectra.shape[2]),
        dtype=np.float32,
    )
    for pair_index, (mic_i, mic_j) in enumerate(microphone_pairs):
        cross_spectrum = spectra[mic_i] * spectra[mic_j].conj()
        magnitude = np.abs(cross_spectrum)
        unit_cross_spectrum = np.zeros_like(cross_spectrum)
        np.divide(
            cross_spectrum,
            magnitude,
            out=unit_cross_spectrum,
            where=magnitude > 0,
        )
        ipd_cos_sin[pair_index, 0] = unit_cross_spectrum.real
        ipd_cos_sin[pair_index, 1] = unit_cross_spectrum.imag

    covariance = np.einsum(
        "mft,nft->fmn",
        spectra,
        spectra.conj(),
        optimize=True,
    ) / spectra.shape[2]
    covariance_real_imag = np.stack(
        (covariance.real, covariance.imag),
    ).astype(np.float32)
    frequencies_hz = np.fft.rfftfreq(
        nfft,
        d=1 / sample_rate,
    ).astype(np.float32)

    if not (
        np.all(np.isfinite(ipd_cos_sin))
        and np.all(np.isfinite(covariance_real_imag))
    ):
        raise ValueError("Feature extraction produced non-finite values")

    return SpatialFeatures(
        ipd_cos_sin=ipd_cos_sin,
        covariance_real_imag=covariance_real_imag,
        frequencies_hz=frequencies_hz,
        microphone_pairs=microphone_pairs,
    )
