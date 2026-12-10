import numpy as np
import pytest

from robot_audio_localization.features.spatial import extract_ipd_covariance


def test_extract_ipd_covariance_shapes_and_hermitian_covariance():
    rng = np.random.default_rng(42)
    signals = rng.normal(size=(4, 1024)).astype(np.float32)

    features = extract_ipd_covariance(signals, sample_rate=16000, nfft=128)

    assert features.ipd_cos_sin.shape == (6, 2, 65, 17)
    assert features.covariance_real_imag.shape == (2, 65, 4, 4)
    assert features.frequencies_hz.shape == (65,)
    assert features.microphone_pairs == (
        (0, 1),
        (0, 2),
        (0, 3),
        (1, 2),
        (1, 3),
        (2, 3),
    )

    covariance = (
        features.covariance_real_imag[0]
        + 1j * features.covariance_real_imag[1]
    )
    np.testing.assert_allclose(
        covariance,
        covariance.conj().transpose(0, 2, 1),
        atol=1e-6,
    )


def test_ipd_encodes_phase_i_minus_phase_j_as_cosine_and_sine():
    nfft = 128
    sample_count = 512
    phase_offset = np.pi / 3
    time = np.arange(sample_count)
    phase = 2 * np.pi * 8 * time / nfft
    signals = np.stack(
        (
            np.cos(phase),
            np.cos(phase + phase_offset),
            np.cos(phase),
            np.cos(phase),
        )
    )

    features = extract_ipd_covariance(signals, sample_rate=16000, nfft=nfft)
    pair_index = features.microphone_pairs.index((0, 1))

    np.testing.assert_allclose(
        features.ipd_cos_sin[pair_index, :, 8, 3],
        [np.cos(phase_offset), -np.sin(phase_offset)],
        atol=1e-5,
    )


def test_zero_audio_has_finite_zero_features():
    features = extract_ipd_covariance(
        np.zeros((4, 512), dtype=np.float32),
        sample_rate=16000,
        nfft=128,
    )

    assert np.all(np.isfinite(features.ipd_cos_sin))
    assert np.all(np.isfinite(features.covariance_real_imag))
    assert np.count_nonzero(features.ipd_cos_sin) == 0
    assert np.count_nonzero(features.covariance_real_imag) == 0


@pytest.mark.parametrize(
    ("signals", "sample_rate", "nfft", "message"),
    [
        (np.zeros(512), 16000, 128, "shape"),
        (np.zeros((1, 512)), 16000, 128, "at least two mics"),
        (np.zeros((4, 64)), 16000, 128, "shorter than nfft"),
        (np.zeros((4, 512)), 0, 128, "sample_rate"),
        (np.zeros((4, 512)), 16000, 127, "nfft"),
    ],
)
def test_extract_ipd_covariance_rejects_invalid_input(
    signals,
    sample_rate,
    nfft,
    message,
):
    with pytest.raises(ValueError, match=message):
        extract_ipd_covariance(signals, sample_rate, nfft)
