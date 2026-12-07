
import sys
from pathlib import Path

import numpy as np

from robot_audio_localization.baselines.gcc_phat.estimator import (
    GCCPHATDOAEstimator,
)
from robot_audio_localization.baselines.music.estimator import (
    MUSICDOAEstimator,
)
from robot_audio_localization.baselines.norm_music.estimator import (
    NormMUSICDOAEstimator,
)
from robot_audio_localization.baselines.srp_phat.estimator import (
    SRPPHATDOAEstimator,
)

from robot_audio_localization.data.audio import AudioData
from robot_audio_localization.data.ground_truth import GroundTruth
from robot_audio_localization.geometry.microphone_array import MicrophoneArray
from robot_audio_localization.evaluation.benchmark import (
    BenchmarkSample,
    run_benchmark,
    save_results_csv,
)


SAMPLE_RATE = 16000
SOUND_SPEED = 343.0
DURATION_SEC = 2.0
NUM_SAMPLES = int(SAMPLE_RATE * DURATION_SEC)

# Hypothetical 4-microphone planar array.
# This geometry is for pipeline validation, not verified hardware geometry.
MICROPHONE_POSITIONS = np.array(
    [
        [0.035, 0.0, -0.035, 0.0],
        [0.0, 0.035, 0.0, -0.035],
        [0.0, 0.0, 0.0, 0.0],
    ],
    dtype=np.float32,
)

CHANNEL_NAMES = ("M0", "M1", "M2", "M3")


def create_microphone_array() -> MicrophoneArray:
    return MicrophoneArray(
        positions=MICROPHONE_POSITIONS,
        channel_names=CHANNEL_NAMES,
        sample_rate=SAMPLE_RATE,
    )



def generate_plane_wave_audio(
    microphone_array: MicrophoneArray,
    azimuth_deg: float,
    rng: np.random.Generator,
) -> AudioData:

    sample_rate = microphone_array.sample_rate
    n_samples = 4096

    source = rng.standard_normal(n_samples)

    frequencies = np.fft.rfftfreq(
        n_samples,
        d=1 / sample_rate,
    )

    source_spectrum = np.fft.rfft(source)

    direction = np.array([
        np.cos(np.deg2rad(azimuth_deg)),
        np.sin(np.deg2rad(azimuth_deg)),
    ])

    delays = (
        microphone_array.positions[:2].T @ direction
        / SOUND_SPEED
    )

    signals = []

    for delay in delays:
        delay_samples = delay * sample_rate

        phase = np.exp(
            2j * np.pi * frequencies * delay
        )

        phase[0] = 1.0

        if n_samples % 2 == 0:
            phase[-1] = np.cos(
                np.pi * delay_samples
            )

        signals.append(
            np.fft.irfft(
                source_spectrum * phase,
                n=n_samples,
            )
        )

    return AudioData(
        signals=np.stack(signals).astype(np.float32),
        sample_rate=sample_rate,
        channel_names=microphone_array.channel_names,
    )

def create_benchmark_samples(
    microphone_array: MicrophoneArray,
) -> list[BenchmarkSample]:

    rng = np.random.default_rng(seed=42)

    azimuths = [
        0.0,
        45.0,
        90.0,
        135.0,
        180.0,
        225.0,
        270.0,
        315.0,
    ]

    samples = []

    for index, azimuth in enumerate(azimuths):
        audio = generate_plane_wave_audio(
            microphone_array=microphone_array,
            azimuth_deg=azimuth,
            rng=rng,
        )

        angle_rad = np.deg2rad(azimuth)

        # Ground-truth source position is illustrative.
        distance_m = 2.0
        source_position = np.array(
            [
                distance_m * np.cos(angle_rad),
                distance_m * np.sin(angle_rad),
                0.0,
            ],
            dtype=np.float32,
        )

        ground_truth = GroundTruth(
            azimuth_deg=azimuth,
            distance_m=distance_m,
            source_position_m=source_position,
        )

        samples.append(
            BenchmarkSample(
                sample_id=f"sample_{index:03d}",
                audio=audio,
                ground_truth=ground_truth,
                condition="clean_synthetic",
                snr_db=None,
            )
        )

    return samples


def create_estimators(
    microphone_array: MicrophoneArray,
) -> dict:

    return {
        "gcc_phat": GCCPHATDOAEstimator(microphone_array),
        "music": MUSICDOAEstimator(microphone_array),
        "norm_music": NormMUSICDOAEstimator(microphone_array),
        "srp_phat": SRPPHATDOAEstimator(microphone_array),
    }


def main() -> None:

    microphone_array = create_microphone_array()

    estimators = create_estimators(microphone_array)

    samples = create_benchmark_samples(microphone_array)

    print(f"Number of estimators: {len(estimators)}")
    print(f"Number of samples: {len(samples)}")
    print("Running benchmark...")

    results = run_benchmark(
        estimators=estimators,
        samples=samples,
    )

    output_path = (
        Path(__file__).resolve().parents[1]
        / "results"
        / "baseline_benchmark.csv"
    )

    save_results_csv(
        results=results,
        output_path=output_path,
    )

    print("\nBenchmark results:")

    for result in results:
        print(
            f"{result.algorithm:12s} | "
            f"MAE: {result.mae_deg!s:>8s} | "
            f"RMSE: {result.rmse_deg!s:>8s} | "
            f"Accuracy@5: {result.accuracy_5deg!s:>8s}% | "
            f"Runtime: {result.mean_runtime_ms:.3f} ms"
        )

    print(f"\nCSV saved to: {output_path}")


if __name__ == "__main__":
    main()
