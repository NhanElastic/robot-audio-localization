
from dataclasses import dataclass
import numpy as np


@dataclass
class MicrophoneArray:
    """
    Microphone array geometry.

    Attributes:
        positions: Microphone coordinates, shape (3, n_mics), in meters.
        channel_names: Names corresponding to audio channel order.
        sample_rate: Audio sample rate in Hz.
        name: Array identifier.
    """

    positions: np.ndarray
    channel_names: tuple[str, ...]
    sample_rate: int = 16000
    name: str = "respeaker_v2"

    def __post_init__(self):
        self.positions = np.asarray(
            self.positions,
            dtype=np.float32,
        )

        if self.positions.ndim != 2 or self.positions.shape[0] != 3:
            raise ValueError(
                "positions must have shape (3, n_mics)"
            )

        if self.positions.shape[1] == 0:
            raise ValueError("Microphone array cannot be empty")

        if len(self.channel_names) != self.positions.shape[1]:
            raise ValueError(
                "Number of channel names must match number of microphones"
            )

        if len(set(self.channel_names)) != len(self.channel_names):
            raise ValueError("Channel names must be unique")

        if not np.all(np.isfinite(self.positions)):
            raise ValueError("Microphone positions must be finite")

        if self.sample_rate <= 0:
            raise ValueError("sample_rate must be positive")

    @property
    def num_mics(self) -> int:
        return self.positions.shape[1]
