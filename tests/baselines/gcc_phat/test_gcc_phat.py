import numpy as np
import pytest

from robot_audio_localization.baselines.gcc_phat.gcc_phat import gcc_phat

def test_gcc_phat_positive_delay():
    rng = np.random.default_rng(42)

    sample_rate = 16000
    delay_samples = 5

    signal_j = rng.standard_normal(2048)
    signal_i = np.concatenate([
        np.zeros(delay_samples),
        signal_j[:-delay_samples],
    ])

    tdoa = gcc_phat(signal_i, signal_j, sample_rate)

    expected = delay_samples / sample_rate

    assert tdoa == pytest.approx(expected, abs=1 / sample_rate)


def test_gcc_phat_negative_delay():
    rng = np.random.default_rng(42)

    sample_rate = 16000
    delay_samples = 5

    signal_j = rng.standard_normal(2048)
    signal_i = np.concatenate([
        np.zeros(delay_samples),
        signal_j[:-delay_samples],
    ])

    tdoa = gcc_phat(signal_j, signal_i, sample_rate)

    expected = -delay_samples / sample_rate

    assert tdoa == pytest.approx(expected, abs=1 / sample_rate)

def estimate_tdoas(signals: np.ndarray, sample_rate: int, max_tau: float | None = None) -> np.ndarray:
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

def test_estimate_tdoas_matrix_properties():
    rng = np.random.default_rng(42)
    signals = rng.standard_normal((4, 2048))

    tdoas = estimate_tdoas(signals, sample_rate=16000)

    assert tdoas.shape == (4, 4)
    assert np.allclose(tdoas, -tdoas.T)
    assert np.allclose(np.diag(tdoas), 0)
    assert np.all(np.isfinite(tdoas))