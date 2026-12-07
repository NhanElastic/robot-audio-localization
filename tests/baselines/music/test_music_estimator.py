import numpy as np
import pytest

from robot_audio_localization.baselines.base import BaseDOAEstimator
from robot_audio_localization.baselines.music.estimator import MUSICDOAEstimator
from robot_audio_localization.data.doa_result import DOAResult
from robot_audio_localization.geometry.coordinates import angular_error


@pytest.mark.parametrize(
    "azimuth_deg",
    [0.0, 45.0, 90.0, 135.0, 180.0, 225.0, 270.0, 315.0],
)
def test_music_estimator_localizes_plane_wave(
    microphone_array,
    plane_wave_audio_factory,
    azimuth_deg,
):
    audio, expected_azimuth = plane_wave_audio_factory(azimuth_deg)
    estimator = MUSICDOAEstimator(microphone_array, n_grids=360)

    assert isinstance(estimator, BaseDOAEstimator)
    result = estimator.estimate(audio)

    assert isinstance(result, DOAResult)
    assert result.algorithm == "MUSIC"
    assert 0 <= result.azimuth_deg < 360
    assert result.runtime_ms >= 0
    assert angular_error(result.azimuth_deg, expected_azimuth) <= 3.0


def test_default_frequency_range_respects_spatial_aliasing_limit(microphone_array):
    estimator = MUSICDOAEstimator(microphone_array)

    assert estimator.freq_range_hz[1] == pytest.approx(
        min(
            microphone_array.sample_rate / 2,
            estimator.heuristic_spatial_aliasing_limit_hz,
        )
    )
    assert estimator.freq_range_hz[1] < 4000.0
    assert (
        estimator.spatial_aliasing_limit_hz
        == estimator.heuristic_spatial_aliasing_limit_hz
    )


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"sound_speed": np.nan}, "finite and positive"),
        ({"sound_speed": np.inf}, "finite and positive"),
        ({"n_grids": 0}, "positive integer"),
        ({"n_grids": 360.5}, "positive integer"),
        ({"freq_range_hz": (300.0,)}, "two low and high"),
        ({"freq_range_hz": (300.0, np.inf)}, "must be finite"),
        ({"freq_range_hz": (300.0, 9000.0)}, "configured sample rate"),
    ],
)
def test_music_validates_configuration(microphone_array, kwargs, message):
    with pytest.raises(ValueError, match=message):
        MUSICDOAEstimator(microphone_array, **kwargs)


def test_music_rejects_spectrum_without_finite_values(
    microphone_array,
    plane_wave_audio,
    monkeypatch,
):
    audio, _ = plane_wave_audio
    estimator = MUSICDOAEstimator(microphone_array)

    def return_partially_nonfinite_spectrum(frequencies, frequency_spectra):
        assert frequencies.size > 0
        assert frequency_spectra.size > 0
        spectrum = np.ones(estimator.n_grids)
        spectrum[0] = np.nan
        return spectrum

    monkeypatch.setattr(
        estimator,
        "_spatial_spectrum",
        return_partially_nonfinite_spectrum,
    )

    with pytest.raises(RuntimeError, match="non-finite spectrum"):
        estimator.estimate(audio)


def test_music_frequency_spectrum_is_valid_and_non_degenerate(
    microphone_array,
):
    from robot_audio_localization.baselines.music.spectrum import (
        music_frequency_spectrum,
    )

    estimator = MUSICDOAEstimator(microphone_array, n_grids=360)
    expected_azimuth = 45.0
    steering_vectors = estimator._steering_vectors(900.0)
    source_index = int(expected_azimuth)
    source_steering = steering_vectors[:, source_index]
    covariance = (
        np.outer(source_steering, source_steering.conj())
        + 0.1 * np.eye(microphone_array.num_mics)
    )

    spectrum = music_frequency_spectrum(covariance, steering_vectors)

    assert spectrum.shape == (estimator.n_grids,)
    assert np.all(np.isfinite(spectrum))
    assert np.all(spectrum >= 0.0)
    assert np.ptp(spectrum) > 0.0
    assert angular_error(
        float(np.argmax(spectrum)),
        expected_azimuth,
    ) <= 1.0
