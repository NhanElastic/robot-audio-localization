import numpy as np

def gcc_phat(
    signal_i: np.ndarray,
    signal_j: np.ndarray,
    sample_rate: int,
    max_tau: float | None = None,
) -> float:
    signal_i = np.asarray(signal_i, dtype=np.float64)
    signal_j = np.asarray(signal_j, dtype=np.float64)

    if signal_i.ndim != 1 or signal_j.ndim != 1:
        raise ValueError("Input signals must be 1D arrays")
    if signal_i.size != signal_j.size or signal_i.size < 2:
        raise ValueError("Input signals must have the same length of at least 2 samples")
    if not np.isfinite(sample_rate) or sample_rate <= 0:
        raise ValueError("sample_rate must be finite and positive")
    if not np.all(np.isfinite(signal_i)) or not np.all(np.isfinite(signal_j)):
        raise ValueError("Input signals must contain finite values")
    if max_tau is not None:
        if not np.isfinite(max_tau) or max_tau < 0:
            raise ValueError("max_tau must be finite and non-negative")

    signal_i = signal_i - np.mean(signal_i)
    signal_j = signal_j - np.mean(signal_j)

    if not np.any(signal_i) or not np.any(signal_j):
        raise ValueError("Input signals must contain non-zero variation")

    n = signal_i.size
    nfft = 1 << (2 * n - 2).bit_length()
    X_i = np.fft.rfft(signal_i, n=nfft)
    X_j = np.fft.rfft(signal_j, n=nfft)
    cross_spectrum = X_i * np.conj(X_j)
    epsilon = np.finfo(np.float64).eps
    cross_spectrum /= np.maximum(
        np.abs(cross_spectrum),
        epsilon,
    )
    cross_correlation = np.fft.irfft(
        cross_spectrum,
        n=nfft,
    )
    cross_correlation = np.concatenate(
        (
            cross_correlation[-(n - 1):],
            cross_correlation[:n],
        )
    )
    lags = np.arange(-(n - 1), n)
    if max_tau is not None:
        max_lag = min(
            int(np.floor(max_tau * sample_rate)),
            n - 1,
        )
    else:
        max_lag = n - 1

    valid_indices = np.where(np.abs(lags) <= max_lag)[0]

    if valid_indices.size == 0:
        raise ValueError("No valid lag candidates")

    peak_index = valid_indices[
        np.argmax(np.abs(cross_correlation[valid_indices]))
    ]
    estimated_lag = lags[peak_index]
    tdoa = estimated_lag / sample_rate

    return float(tdoa)


def estimate_tdoas(
    signals: np.ndarray,
    sample_rate: int,
    max_tau: float | None = None,
) -> np.ndarray:
    signals = np.asarray(signals, dtype=np.float64)

    if signals.ndim != 2:
        raise ValueError("Input signals must have shape (n_mics, n_samples)")
    if signals.shape[0] < 2:
        raise ValueError("At least two microphones are required")
    if signals.shape[1] < 2:
        raise ValueError("Each microphone must have at least 2 samples")
    if not np.isfinite(sample_rate) or sample_rate <= 0:
        raise ValueError("sample_rate must be finite and positive")
    if not np.all(np.isfinite(signals)):
        raise ValueError("Input signals must contain finite values")
    if max_tau is not None:
        if not np.isfinite(max_tau) or max_tau < 0:
            raise ValueError("max_tau must be finite and non-negative")

    n_mics = signals.shape[0]
    tdoas = np.zeros((n_mics, n_mics), dtype=np.float64)

    for i in range(n_mics):
        for j in range(i + 1, n_mics):
            tdoa = gcc_phat(
                signals[i],
                signals[j],
                sample_rate,
                max_tau=max_tau,
            )
            tdoas[i, j] = tdoa
            tdoas[j, i] = -tdoa

    return tdoas