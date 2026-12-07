
from dataclasses import dataclass
import numpy as np


@dataclass
class AudioData:
    """
    Multichannel audio data.

    signals:
        Shape (n_mics, n_samples), dtype float32.
    """

    signals: np.ndarray
    sample_rate: int
    channel_names: tuple[str, ...]

    def __post_init__(self):
        self.signals = np.asarray(
            self.signals,
            dtype=np.float32,
        )

        if self.signals.ndim != 2:
            raise ValueError(
                "signals must have shape (n_mics, n_samples)"
            )

        if self.signals.shape[0] != len(self.channel_names):
            raise ValueError(
                "Audio channel count does not match channel_names"
            )

        if self.signals.shape[0] == 0 or self.signals.shape[1] == 0:
            raise ValueError("Audio signals cannot be empty")

        if self.sample_rate <= 0:
            raise ValueError("sample_rate must be positive")

        if not np.all(np.isfinite(self.signals)):
            raise ValueError("Audio signals must contain finite values")

    @property
    def num_mics(self) -> int:
        return self.signals.shape[0]

    @property
    def num_samples(self) -> int:
        return self.signals.shape[1]

    @property
    def duration(self) -> float:
        return self.num_samples / self.sample_rate
