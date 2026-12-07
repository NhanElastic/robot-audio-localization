
from abc import ABC, abstractmethod
import numpy as np

from robot_audio_localization.geometry.microphone_array import MicrophoneArray
from robot_audio_localization.data.audio import AudioData
from robot_audio_localization.data.ground_truth import GroundTruth


class BaseDOASimulator(ABC):
    """
    Abstract interface for DOA audio simulation.
    """

    def __init__(self, microphone_array: MicrophoneArray):
        self.microphone_array = microphone_array

    @abstractmethod
    def generate(
        self,
        source_signal: np.ndarray,
        azimuth_deg: float,
        distance_m: float,
    ) -> tuple[AudioData, GroundTruth]:
        """
        Generate multichannel audio for one source.

        Args:
            source_signal:
                Mono signal, shape (n_samples,).
            azimuth_deg:
                Source azimuth in degrees.
            distance_m:
                Source distance from array center in meters.

        Returns:
            AudioData:
                Simulated multichannel audio.
            GroundTruth:
                Ground-truth source information.
        """
        raise NotImplementedError
