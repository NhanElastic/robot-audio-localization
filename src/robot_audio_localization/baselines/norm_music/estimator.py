import numpy as np

from robot_audio_localization.baselines._frequency_domain import (
    FrequencyDomainDOAEstimator,
)
from robot_audio_localization.baselines.music.spectrum import (
    music_frequency_spectrum,
)


class NormMUSICDOAEstimator(FrequencyDomainDOAEstimator):
    """Estimate azimuth by normalizing each frequency's MUSIC spectrum."""

    @property
    def algorithm_name(self) -> str:
        return "NORMMUSIC"

    def _spatial_spectrum(
        self,
        frequencies: np.ndarray,
        frequency_spectra: np.ndarray,
    ) -> np.ndarray:
        spectrum = np.zeros(self.n_grids, dtype=np.float64)
        covariance_matrices = self._covariance_matrices(frequency_spectra)
        for frequency, covariance in zip(frequencies, covariance_matrices):
            steering = self._steering_vectors(float(frequency))
            frequency_spectrum = music_frequency_spectrum(covariance, steering)
            peak = float(np.max(frequency_spectrum))
            if peak > 0:
                spectrum += frequency_spectrum / peak
        return spectrum
