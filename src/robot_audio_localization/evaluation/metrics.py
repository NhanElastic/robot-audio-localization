
import numpy as np

from robot_audio_localization.geometry.coordinates import angular_error


def circular_mae(
    predictions: list[float],
    ground_truths: list[float],
) -> float:
    """Mean absolute circular angular error."""
    errors = _get_errors(predictions, ground_truths)
    return float(np.mean(errors))


def circular_rmse(
    predictions: list[float],
    ground_truths: list[float],
) -> float:
    """Root mean squared circular angular error."""
    errors = _get_errors(predictions, ground_truths)
    return float(np.sqrt(np.mean(errors ** 2)))


def accuracy_within(
    predictions: list[float],
    ground_truths: list[float],
    threshold_deg: float = 5.0,
) -> float:
    """Percentage of predictions within angular threshold."""
    errors = _get_errors(predictions, ground_truths)
    return float(np.mean(errors <= threshold_deg) * 100.0)


def _get_errors(
    predictions: list[float],
    ground_truths: list[float],
) -> np.ndarray:
    if len(predictions) != len(ground_truths):
        raise ValueError(
            "predictions and ground_truths must have equal length"
        )

    if len(predictions) == 0:
        raise ValueError("Input lists cannot be empty")

    return np.asarray(
        [
            angular_error(pred, target)
            for pred, target in zip(predictions, ground_truths)
        ],
        dtype=np.float64,
    )
