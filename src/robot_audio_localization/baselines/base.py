
from abc import ABC, abstractmethod

from robot_audio_localization.geometry.microphone_array import MicrophoneArray
from robot_audio_localization.data.audio import AudioData
from robot_audio_localization.data.doa_result import DOAResult


class BaseDOAEstimator(ABC):
    """
    Abstract interface for DOA estimation algorithms.
    """

    def __init__(self, microphone_array: MicrophoneArray):
        self.microphone_array = microphone_array

    @abstractmethod
    def estimate(self, audio: AudioData) -> DOAResult:
        """
        Estimate source azimuth from multichannel audio.

        Args:
            audio:
                Multichannel audio with shape (n_mics, n_samples).

        Returns:
            DOAResult:
                Estimated azimuth and metadata.
        """
        raise NotImplementedError
