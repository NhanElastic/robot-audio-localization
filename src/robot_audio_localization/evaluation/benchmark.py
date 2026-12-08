
import csv
import time

from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Sequence

import numpy as np

from robot_audio_localization.baselines.base import BaseDOAEstimator
from robot_audio_localization.data.audio import AudioData
from robot_audio_localization.data.ground_truth import GroundTruth
from robot_audio_localization.geometry.coordinates import angular_error

@dataclass
class BenchmarkSample:
    sample_id: str
    audio: AudioData
    ground_truth: GroundTruth
    condition: str = "clean"
    snr_db: float | None = None

@dataclass
class BenchmarkResult:
    algorithm: str
    condition: str
    snr_db: float | None

    num_samples: int
    num_success: int
    failure_rate: float

    mae_deg: float | None
    rmse_deg: float | None
    accuracy_5deg: float | None

    mean_runtime_ms: float | None

def run_benchmark(
    estimators: Mapping[str, BaseDOAEstimator],
    samples: Sequence[BenchmarkSample],
) -> list[BenchmarkResult]:

    if not estimators:
        raise ValueError("At least one estimator is required.")

    if not samples:
        raise ValueError("At least one benchmark sample is required.")

    # Group measurements by condition and SNR.
    measurements = defaultdict(list)

    for algorithm, estimator in estimators.items():
        for sample in samples:
            start_time = time.perf_counter()

            try:
                result = estimator.estimate(sample.audio)

                runtime_ms = (
                    time.perf_counter() - start_time
                ) * 1000.0

                error = angular_error(
                    result.azimuth_deg,
                    sample.ground_truth.azimuth_deg,
                )

                measurements[
                    (algorithm, sample.condition, sample.snr_db)
                ].append({
                    "error": error,
                    "runtime_ms": runtime_ms,
                    "success": True,
                })

            except Exception:
                runtime_ms = (
                    time.perf_counter() - start_time
                ) * 1000.0

                measurements[
                    (algorithm, sample.condition, sample.snr_db)
                ].append({
                    "error": None,
                    "runtime_ms": runtime_ms,
                    "success": False,
                })

    benchmark_results = []

    for (algorithm, condition, snr_db), records in measurements.items():

        successful = [
            record for record in records
            if record["success"]
        ]

        errors = np.array(
            [record["error"] for record in successful],
            dtype=np.float64,
        )

        runtimes = np.array(
            [record["runtime_ms"] for record in records],
            dtype=np.float64,
        )

        num_samples = len(records)
        num_success = len(successful)

        if num_success > 0:
            mae = float(np.mean(np.abs(errors)))

            rmse = float(np.sqrt(np.mean(errors ** 2)))

            accuracy = float(
                np.mean(errors <= 5.0) * 100.0
            )
        else:
            mae = None
            rmse = None
            accuracy = None

        benchmark_results.append(
            BenchmarkResult(
                algorithm=algorithm,
                condition=condition,
                snr_db=snr_db,
                num_samples=num_samples,
                num_success=num_success,
                failure_rate=(
                    (num_samples - num_success)
                    / num_samples
                ),
                mae_deg=mae,
                rmse_deg=rmse,
                accuracy_5deg=accuracy,
                mean_runtime_ms=float(np.mean(runtimes)),
            )
        )

    return benchmark_results


def save_results_csv(
    results: Sequence[BenchmarkResult],
    output_path: str | Path,
) -> None:

    if not results:
        raise ValueError("No benchmark results to save.")

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = list(BenchmarkResult.__dataclass_fields__)

    with output_path.open(
        "w",
        newline="",
        encoding="utf-8",
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames,
        )

        writer.writeheader()

        for result in results:
            writer.writerow({
                field: getattr(result, field)
                for field in fieldnames
            })
