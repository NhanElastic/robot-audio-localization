from robot_audio_localization.evaluation.metrics import (
    circular_mae,
    circular_rmse,
    accuracy_within,
)


def test_metrics():
    predictions = [5, 90, 185]
    targets = [355, 90, 180]

    assert abs(circular_mae(predictions, targets) - 5.0) < 1e-6

    assert abs(
        circular_rmse(predictions, targets)
        - (125 / 3) ** 0.5
    ) < 1e-6

    assert abs(
        accuracy_within(
            predictions,
            targets,
            threshold_deg=5.0,
        ) - 200 / 3
    ) < 1e-6