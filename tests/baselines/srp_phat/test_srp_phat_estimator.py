import numpy as np
import pytest

from robot_audio_localization.baselines._frequency_domain import (
    FrequencyDomainDOAEstimator,
)
from robot_audio_localization.baselines.srp_phat.estimator import (
    SRPPHATDOAEstimator,
    _framewise_phat_covariance,
)
from robot_audio_localization.geometry.coordinates import angular_error


def test_phat_normalization_is_applied_per_frame():
    frame_spectra = np.array([
        [1.0, 10.0],
        [1.0, -10.0],
    ], dtype=np.complex128)

    phat_covariance = _framewise_phat_covariance(frame_spectra)

    assert phat_covariance[0, 1] == 0.0
    assert np.all(np.isfinite(phat_covariance))
    assert np.all(np.diag(phat_covariance) == 0.0)


def test_phat_covariance_handles_zero_spectra():
    frame_spectra = np.zeros((3, 4), dtype=np.complex128)

    result = _framewise_phat_covariance(frame_spectra)

    assert np.all(np.isfinite(result))
    assert np.all(result == 0.0)


def test_srp_phat_framewise_covariance_is_hermitian():
    frame_spectra = np.array([
        [1.0, 10.0, 2.0],
        [1.0, -10.0, 1j],
        [2j, 3.0, -4.0],
    ], dtype=np.complex128)

    phat_covariance = _framewise_phat_covariance(frame_spectra)

    assert np.all(np.isfinite(phat_covariance))
    assert np.allclose(
        phat_covariance,
        phat_covariance.conj().T,
        atol=1e-10,
    )
    assert np.all(np.diag(phat_covariance) == 0.0)


def test_frequency_spectra_covariance_is_hermitian(
    microphone_array,
    plane_wave_audio,
):
    audio, _ = plane_wave_audio
    estimator = SRPPHATDOAEstimator(microphone_array)
    _, frequency_spectra = estimator._frequency_spectra(audio)
    covariance_matrices = FrequencyDomainDOAEstimator._covariance_matrices(
        frequency_spectra
    )

    assert np.allclose(
        covariance_matrices,
        covariance_matrices.conj().transpose(0, 2, 1),
        atol=1e-10,
    )


@pytest.mark.parametrize(
    "azimuth_deg",
    [0.0, 45.0, 90.0, 135.0, 180.0, 225.0, 270.0, 315.0],
)
def test_srp_phat_estimator_localizes_plane_wave(
    microphone_array,
    plane_wave_audio_factory,
    azimuth_deg,
):
    audio, expected_azimuth = plane_wave_audio_factory(azimuth_deg)
    estimator = SRPPHATDOAEstimator(microphone_array, n_grids=360)

    result = estimator.estimate(audio)

    assert result.algorithm == "SRP-PHAT"
    assert 0 <= result.azimuth_deg < 360
    assert result.runtime_ms >= 0
    assert angular_error(result.azimuth_deg, expected_azimuth) <= 3.0
