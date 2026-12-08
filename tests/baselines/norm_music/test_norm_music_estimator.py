import pytest

from robot_audio_localization.baselines.norm_music.estimator import (
    NormMUSICDOAEstimator,
)
from robot_audio_localization.geometry.coordinates import angular_error


@pytest.mark.parametrize(
    "azimuth_deg",
    [0.0, 45.0, 90.0, 135.0, 180.0, 225.0, 270.0, 315.0],
)
def test_norm_music_estimator_localizes_plane_wave(
    microphone_array,
    plane_wave_audio_factory,
    azimuth_deg,
):
    audio, expected_azimuth = plane_wave_audio_factory(azimuth_deg)
    estimator = NormMUSICDOAEstimator(microphone_array, n_grids=360)

    result = estimator.estimate(audio)

    assert result.algorithm == "NORMMUSIC"
    assert 0 <= result.azimuth_deg < 360
    assert result.runtime_ms >= 0
    assert angular_error(result.azimuth_deg, expected_azimuth) <= 3.0
