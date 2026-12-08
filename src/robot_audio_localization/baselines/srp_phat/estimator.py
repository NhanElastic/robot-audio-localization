import numpy as np

from robot_audio_localization.baselines._frequency_domain import (
    FrequencyDomainDOAEstimator,
)


def _framewise_phat_covariance(frame_spectra: np.ndarray) -> np.ndarray:
    cross_spectra = (
        frame_spectra[:, np.newaxis, :]
        * frame_spectra.conj()[np.newaxis, :, :]
    )
    magnitudes = np.abs(cross_spectra)
    phat_spectra = np.divide(
        cross_spectra,
        magnitudes,
        out=np.zeros_like(cross_spectra),
        where=magnitudes > 0,
    )
    phat_covariance = np.mean(phat_spectra, axis=-1)
    np.fill_diagonal(phat_covariance, 0.0)
    return phat_covariance


class SRPPHATDOAEstimator(FrequencyDomainDOAEstimator):
    """Estimate azimuth by summing PHAT-weighted spatial response power."""

    @property
    def algorithm_name(self) -> str:
        return "SRP-PHAT"

    def _spatial_spectrum(
        self,
        frequencies: np.ndarray,
        frequency_spectra: np.ndarray,
    ) -> np.ndarray:
        spectrum = np.zeros(self.n_grids, dtype=np.float64)
        for index, frequency in enumerate(frequencies):
            phat_covariance = _framewise_phat_covariance(
                frequency_spectra[:, index, :]
            )
            steering = self._steering_vectors(float(frequency))
            response = np.einsum(
                "ig,ij,jg->g",
                steering.conj(),
                phat_covariance,
                steering,
                optimize=True,
            )
            spectrum += response.real
        return spectrum
