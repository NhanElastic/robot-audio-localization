from collections.abc import Sequence

import numpy as np


def mix_target_with_interference(
    target_recording: np.ndarray,
    interference_recordings: Sequence[np.ndarray],
    snr_db: float | None,
    background_noise: np.ndarray | None = None,
) -> np.ndarray:
    """Trộn nguồn cần tìm với nhiễu có hướng và nhiễu nền tại mic."""
    noise_components = list(interference_recordings)
    if background_noise is not None:
        noise_components.append(background_noise)

    if not noise_components:
        if snr_db is not None:
            raise ValueError("SNR requires at least one interference signal")
        return target_recording.copy()
    if snr_db is not None and not np.isfinite(snr_db):
        raise ValueError("snr_db must be finite")

    interference_recording = _sum_recordings(noise_components)
    target_recording, interference_recording = _pad_recordings(
        [target_recording, interference_recording]
    )

    if snr_db is not None:
        target_power = float(np.mean(target_recording ** 2))
        interference_power = float(np.mean(interference_recording ** 2))
        if (
            not np.isfinite(target_power)
            or not np.isfinite(interference_power)
            or target_power <= 0
            or interference_power <= 0
        ):
            raise ValueError(
                "SNR requires finite, non-zero target and interference power"
            )

        log_snr_ratio = snr_db * (np.log(10.0) / 10.0)
        max_log = np.log(np.finfo(np.float64).max)
        min_log = np.log(np.finfo(np.float64).tiny)
        if not min_log <= log_snr_ratio <= max_log:
            raise ValueError("snr_db is outside the supported numeric range")

        log_interference_scale = 0.5 * (
            np.log(target_power)
            - np.log(interference_power)
            - log_snr_ratio
        )
        if not min_log <= log_interference_scale <= max_log:
            raise ValueError("snr_db produces an invalid interference scale")
        interference_recording *= np.exp(log_interference_scale)

    return target_recording + interference_recording


def _pad_recordings(recordings: Sequence[np.ndarray]) -> list[np.ndarray]:
    if not recordings:
        raise ValueError("At least one recording is required")
    if any(recording.ndim != 2 for recording in recordings):
        raise ValueError("All recordings must be two-dimensional")

    channel_count = recordings[0].shape[0]
    if any(recording.shape[0] != channel_count for recording in recordings):
        raise ValueError("All recordings must have the same channel count")

    max_samples = max(recording.shape[1] for recording in recordings)
    return [
        np.pad(recording, ((0, 0), (0, max_samples - recording.shape[1])))
        for recording in recordings
    ]


def _sum_recordings(recordings: Sequence[np.ndarray]) -> np.ndarray:
    aligned_recordings = _pad_recordings(recordings)
    return np.sum(np.stack(aligned_recordings), axis=0)
