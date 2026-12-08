import numpy as np
import pytest

from robot_audio_localization.baselines.music.estimator import MUSICDOAEstimator
from robot_audio_localization.geometry.microphone_array import MicrophoneArray


def test_frequency_spectra_shape(microphone_array, plane_wave_audio):
    audio, _ = plane_wave_audio
    estimator = MUSICDOAEstimator(microphone_array)

    frequencies, frequency_spectra = estimator._frequency_spectra(audio)

    assert frequencies.ndim == 1
    assert frequency_spectra.shape[0] == microphone_array.num_mics
    assert frequency_spectra.shape[1] == frequencies.size
    assert frequency_spectra.shape[2] > 0


def test_covariance_matrices_are_hermitian(microphone_array, plane_wave_audio):
    audio, _ = plane_wave_audio
    estimator = MUSICDOAEstimator(microphone_array)
    frequencies, frequency_spectra = estimator._frequency_spectra(audio)

    covariance_matrices = estimator._covariance_matrices(frequency_spectra)

    assert covariance_matrices.shape == (
        frequencies.size,
        microphone_array.num_mics,
        microphone_array.num_mics,
    )
    assert np.allclose(
        covariance_matrices,
        covariance_matrices.conj().transpose(0, 2, 1),
        atol=1e-10,
    )


def test_steering_vector_shape(microphone_array):
    estimator = MUSICDOAEstimator(microphone_array)

    steering_vectors = estimator._steering_vectors(1000.0)

    assert steering_vectors.shape == (
        microphone_array.num_mics,
        estimator.n_grids,
    )


@pytest.mark.parametrize(
    "positions",
    [
        np.array([
            [0.0, 0.1, 0.0],
            [0.0, 0.0, 0.1],
            [0.0, 0.0, 0.01],
        ]),
        np.zeros((3, 3)),
    ],
)
def test_rejects_invalid_microphone_geometry(positions):
    microphone_array = MicrophoneArray(
        positions=positions,
        channel_names=tuple(f"M{i}" for i in range(positions.shape[1])),
    )

    with pytest.raises(ValueError):
        MUSICDOAEstimator(microphone_array)
