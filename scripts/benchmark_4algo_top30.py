import csv
import math
import time
from collections import OrderedDict
from pathlib import Path

import numpy as np
from scipy.signal import istft, stft

from robot_audio_localization.baselines.gcc_phat.estimator import (
    GCCPHATDOAEstimator,
)
from robot_audio_localization.baselines.music.estimator import MUSICDOAEstimator
from robot_audio_localization.baselines.norm_music.estimator import (
    NormMUSICDOAEstimator,
)
from robot_audio_localization.baselines.srp_phat.estimator import (
    SRPPHATDOAEstimator,
)
from robot_audio_localization.data.audio import AudioData
from robot_audio_localization.data.audio_io import load_mono_wav
from robot_audio_localization.geometry.coordinates import (
    angular_error,
    normalize_azimuth,
)
from robot_audio_localization.geometry.microphone_array import MicrophoneArray
from robot_audio_localization.baselines.gcc_phat.tdoa_to_doa import (
    estimate_azimuth_from_tdoas,
)
from robot_audio_localization.simulation.doa_simulator import DOASimulator
from robot_audio_localization.simulation.source import SoundSource


SAMPLE_RATE = 16000
NFFT = 512
HOP_LENGTH = NFFT // 2
FREQ_RANGE_HZ = (300.0, 2500.0)
TOP_FRAME_FRACTION = 0.30
RANDOM_SEED = 42
WARMUP_RUNS = 1
TIMED_RUNS = 5

ALGORITHMS = ("GCC-PHAT", "SRP-PHAT", "MUSIC", "NORMMUSIC")
MICROPHONE_POSITIONS = np.array(
    [
        [0.035, 0.0, -0.035, 0.0],
        [0.0, 0.035, 0.0, -0.035],
        [0.0, 0.0, 0.0, 0.0],
    ],
    dtype=np.float32,
)
CHANNEL_NAMES = ("M0", "M1", "M2", "M3")

OLD_CSV = Path("raw_csv") / "doa_4algo_results.csv"
NEW_CSV = Path("raw_csv") / "doa_4algo_top30_results.csv"
NEW_REPORT = Path("reports") / "doa_4algo_top30_report.md"


def create_microphone_array() -> MicrophoneArray:
    return MicrophoneArray(
        positions=MICROPHONE_POSITIONS,
        channel_names=CHANNEL_NAMES,
        sample_rate=SAMPLE_RATE,
    )


def read_reference_rows(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open("r", newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        fieldnames = reader.fieldnames
        rows = list(reader)
    if not fieldnames or not rows:
        raise ValueError(f"Reference CSV is empty: {path}")

    cases: OrderedDict[str, list[dict[str, str]]] = OrderedDict()
    for row in rows:
        cases.setdefault(row["case_id"], []).append(row)
    if len(cases) != 15:
        raise ValueError(f"Expected 15 reference cases, found {len(cases)}")

    for case_id, case_rows in cases.items():
        algorithms = [row["algorithm"] for row in case_rows]
        if len(case_rows) != 4 or set(algorithms) != set(ALGORITHMS):
            raise ValueError(
                f"Reference case {case_id} must have one row per algorithm"
            )
        reference = case_rows[0]
        for row in case_rows[1:]:
            for key in fieldnames:
                if key not in {
                    "algorithm",
                    "estimated_azimuth_deg",
                    "angular_error_deg",
                    "runtime_mean_ms",
                    "warmup_runs",
                    "timed_runs",
                } and row[key] != reference[key]:
                    raise ValueError(
                        f"Inconsistent {key} metadata in reference case {case_id}"
                    )
    return fieldnames, rows


def read_audio_pair(
    project_root: Path,
    reference: dict[str, str],
) -> tuple[np.ndarray, np.ndarray]:
    speech_path = project_root / "datasets" / "speech" / reference["speech_file"]
    noise_path = project_root / "datasets" / "noise" / reference["noise_file"]
    speech = load_mono_wav(speech_path, SAMPLE_RATE)
    noise = load_mono_wav(noise_path, SAMPLE_RATE)
    if noise.size < speech.size:
        raise ValueError(
            f"{noise_path.name} is shorter than {speech_path.name} after resampling"
        )
    return speech, noise[: speech.size]


def simulate_case(
    microphone_array: MicrophoneArray,
    reference: dict[str, str],
    speech: np.ndarray,
    noise: np.ndarray,
) -> AudioData:
    room_size = (
        float(reference["room_x_m"]),
        float(reference["room_y_m"]),
        float(reference["room_z_m"]),
    )
    simulator = DOASimulator(
        microphone_array=microphone_array,
        room_size=room_size,
        max_order=int(reference["max_order"]),
        energy_absorption=float(reference["energy_absorption"]),
    )
    signals = simulator.simulate(
        target_source=SoundSource(
            signal=speech,
            azimuth_deg=float(reference["target_azimuth_deg"]),
            distance_m=float(reference["target_distance_actual_m"]),
        ),
        interference_sources=[
            SoundSource(
                signal=noise,
                azimuth_deg=float(reference["noise_azimuth_deg"]),
                distance_m=float(reference["noise_distance_actual_m"]),
            )
        ],
        snr_db=float(reference["snr_db"]),
    )
    return AudioData(
        signals=signals,
        sample_rate=SAMPLE_RATE,
        channel_names=microphone_array.channel_names,
    )


def selected_stft(
    audio: AudioData,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, int, int]:
    spectra = np.stack(
        [
            stft(
                signal.astype(np.float64, copy=False),
                fs=audio.sample_rate,
                window="hann",
                nperseg=NFFT,
                noverlap=HOP_LENGTH,
                boundary="zeros",
                padded=True,
            )[2]
            for signal in audio.signals
        ]
    )
    frequencies = np.fft.rfftfreq(NFFT, d=1 / audio.sample_rate)
    band_mask = (
        (frequencies >= FREQ_RANGE_HZ[0])
        & (frequencies <= FREQ_RANGE_HZ[1])
    )
    band_spectra = spectra[:, band_mask, :]
    powers = np.sum(np.abs(band_spectra) ** 2, axis=(0, 2))
    max_power = float(np.max(powers))
    if max_power <= np.finfo(np.float64).tiny:
        raise ValueError("Cannot estimate DOA from silent audio")

    usable_bins = powers > max_power * 1e-12
    usable_spectra = band_spectra[:, usable_bins, :]
    usable_frequencies = frequencies[band_mask][usable_bins]
    frames_total = usable_spectra.shape[-1]
    frames_kept = max(1, math.ceil(TOP_FRAME_FRACTION * frames_total))
    frame_energy = np.sum(np.abs(usable_spectra) ** 2, axis=(0, 1))
    frame_indices = np.argpartition(
        frame_energy,
        frames_total - frames_kept,
    )[-frames_kept:]
    frame_indices.sort()
    return (
        spectra,
        band_mask,
        usable_bins,
        usable_frequencies,
        usable_spectra[:, :, frame_indices],
        frame_indices,
    )


def estimate_frequency_domain(
    estimator: SRPPHATDOAEstimator | MUSICDOAEstimator | NormMUSICDOAEstimator,
    audio: AudioData,
) -> tuple[float, float, int, int, str]:
    start = time.perf_counter()
    estimator._validate_audio(audio)
    (
        spectra,
        _,
        _,
        frequencies,
        frame_spectra,
        frame_indices,
    ) = selected_stft(audio)
    spectrum = estimator._spatial_spectrum(frequencies, frame_spectra)
    if spectrum.ndim != 1 or spectrum.size != estimator.n_grids:
        raise RuntimeError(
            f"{estimator.algorithm_name} produced a spectrum with an invalid shape"
        )
    if not np.all(np.isfinite(spectrum)):
        raise RuntimeError(
            f"{estimator.algorithm_name} produced a non-finite spectrum"
        )
    azimuth = normalize_azimuth(
        float(estimator.azimuth_grid_deg[int(np.argmax(spectrum))])
    )
    elapsed_ms = (time.perf_counter() - start) * 1000.0
    frames_total = spectra.shape[-1]
    return (
        azimuth,
        elapsed_ms,
        len(frame_indices),
        frames_total,
        "STFT selected frames",
    )


def compact_gcc_azimuth(
    estimator: GCCPHATDOAEstimator,
    audio: AudioData,
    spectra: np.ndarray,
    band_mask: np.ndarray,
    usable_bins: np.ndarray,
    frame_indices: np.ndarray,
) -> float:
    bin_indices = np.flatnonzero(band_mask)[usable_bins]
    compact_spectra = np.zeros(
        (audio.num_mics, NFFT // 2 + 1, len(frame_indices)),
        dtype=spectra.dtype,
    )
    compact_spectra[:, bin_indices, :] = spectra[
        :, bin_indices, :
    ][:, :, frame_indices]
    reconstructed = []
    for microphone_spectrum in compact_spectra:
        _, signal = istft(
            microphone_spectrum,
            fs=audio.sample_rate,
            window="hann",
            nperseg=NFFT,
            noverlap=HOP_LENGTH,
            input_onesided=True,
            boundary=True,
        )
        reconstructed.append(signal)
    filtered_audio = AudioData(
        signals=np.asarray(reconstructed),
        sample_rate=audio.sample_rate,
        channel_names=audio.channel_names,
    )
    return estimator.estimate(filtered_audio).azimuth_deg


def estimate_gcc_phat(
    estimator: GCCPHATDOAEstimator,
    audio: AudioData,
) -> tuple[float, float, int, int, str]:
    start = time.perf_counter()
    if audio.num_mics != estimator.microphone_array.num_mics:
        raise ValueError("Audio microphone count does not match microphone array")
    if audio.sample_rate != estimator.microphone_array.sample_rate:
        raise ValueError("Audio sample rate does not match microphone array")
    if tuple(audio.channel_names) != tuple(estimator.microphone_array.channel_names):
        raise ValueError("Audio channel order does not match microphone array")

    (
        spectra,
        band_mask,
        usable_bins,
        _,
        selected_spectra,
        frame_indices,
    ) = selected_stft(audio)
    frames_total = spectra.shape[-1]
    frequency_bin_indices = np.flatnonzero(band_mask)[usable_bins]
    microphone_count = audio.num_mics
    tdoas = np.zeros((microphone_count, microphone_count), dtype=np.float64)
    microphone_positions = estimator.microphone_array.positions
    max_distance = float(
        np.max(
            np.linalg.norm(
                microphone_positions[:, :, None]
                - microphone_positions[:, None, :],
                axis=0,
            )
        )
    )
    max_tau = max_distance / estimator.speed_of_sound
    max_lag = min(
        int(np.floor(max_tau * audio.sample_rate)),
        NFFT // 2 - 1,
    )
    lags = np.arange(-max_lag, max_lag + 1)
    correlation_indices = np.mod(lags, NFFT)
    epsilon = np.finfo(np.float64).eps
    for first in range(microphone_count):
        for second in range(first + 1, microphone_count):
            cross_spectra = (
                selected_spectra[first]
                * selected_spectra[second].conj()
            )
            phat_spectra = cross_spectra / np.maximum(
                np.abs(cross_spectra),
                epsilon,
            )
            mean_phat = np.mean(phat_spectra, axis=-1)
            full_phat = np.zeros(NFFT // 2 + 1, dtype=np.complex128)
            full_phat[frequency_bin_indices] = mean_phat
            correlation = np.fft.irfft(full_phat, n=NFFT)
            lag = int(
                lags[
                    np.argmax(
                        np.abs(correlation[correlation_indices])
                    )
                ]
            )
            tdoas[first, second] = lag / audio.sample_rate
            tdoas[second, first] = -tdoas[first, second]

    try:
        azimuth = estimate_azimuth_from_tdoas(
            tdoas,
            estimator.microphone_array,
            estimator.speed_of_sound,
        )
        method = "Framewise STFT GCC-PHAT"
    except ValueError as error:
        if str(error) != "Cannot determine azimuth from the given TDOAs":
            raise
        azimuth = compact_gcc_azimuth(
            estimator,
            audio,
            spectra,
            band_mask,
            usable_bins,
            frame_indices,
        )
        method = (
            "Framewise STFT GCC-PHAT; compact inverse-STFT GCC fallback "
            "(zero TDOA direction)"
        )
    elapsed_ms = (time.perf_counter() - start) * 1000.0
    return azimuth, elapsed_ms, len(frame_indices), frames_total, method


def create_estimators(
    microphone_array: MicrophoneArray,
) -> dict[str, object]:
    return {
        "GCC-PHAT": GCCPHATDOAEstimator(microphone_array),
        "SRP-PHAT": SRPPHATDOAEstimator(
            microphone_array,
            freq_range_hz=FREQ_RANGE_HZ,
        ),
        "MUSIC": MUSICDOAEstimator(
            microphone_array,
            freq_range_hz=FREQ_RANGE_HZ,
        ),
        "NORMMUSIC": NormMUSICDOAEstimator(
            microphone_array,
            freq_range_hz=FREQ_RANGE_HZ,
        ),
    }


def benchmark_case(
    reference_rows: list[dict[str, str]],
    microphone_array: MicrophoneArray,
    audio: AudioData,
) -> list[dict[str, object]]:
    rows_by_algorithm = {row["algorithm"]: row for row in reference_rows}
    estimators = create_estimators(microphone_array)
    results = []
    for algorithm in ALGORITHMS:
        estimator = estimators[algorithm]
        estimate = (
            estimate_gcc_phat
            if algorithm == "GCC-PHAT"
            else estimate_frequency_domain
        )
        warmup = estimate(estimator, audio)
        measured = [estimate(estimator, audio) for _ in range(TIMED_RUNS)]
        azimuth, _, frames_kept, frames_total, method = measured[-1]
        reference = rows_by_algorithm[algorithm]
        errors = [
            angular_error(run[0], float(reference["target_azimuth_deg"]))
            for run in measured
        ]
        if any(
            count != frames_kept
            or total != frames_total
            or run_method != method
            for _, _, count, total, run_method in [warmup, *measured]
        ):
            raise RuntimeError(f"Frame selection changed between runs for {algorithm}")
        old_fields = {
            "estimated_azimuth_deg",
            "angular_error_deg",
            "runtime_mean_ms",
            "warmup_runs",
            "timed_runs",
        }
        row = {
            key: value
            for key, value in reference.items()
            if key not in old_fields
        }
        row.update(
            {
                "freq_range_low_hz": FREQ_RANGE_HZ[0],
                "freq_range_high_hz": FREQ_RANGE_HZ[1],
                "top_frame_fraction": TOP_FRAME_FRACTION,
                "frames_kept": frames_kept,
                "frames_total": frames_total,
                "frame_selection_method": method,
                "estimated_azimuth_deg": azimuth,
                "angular_error_deg": errors[-1],
                "runtime_mean_ms": float(np.mean([run[1] for run in measured])),
                "warmup_runs": WARMUP_RUNS,
                "timed_runs": TIMED_RUNS,
                "old_estimated_azimuth_deg": float(
                    reference["estimated_azimuth_deg"]
                ),
                "old_angular_error_deg": float(reference["angular_error_deg"]),
                "old_runtime_mean_ms": float(reference["runtime_mean_ms"]),
            }
        )
        results.append(row)
    return results


def metric_summary(rows: list[dict[str, object]], old: bool = False) -> dict[str, dict[str, float]]:
    error_key = "old_angular_error_deg" if old else "angular_error_deg"
    runtime_key = "old_runtime_mean_ms" if old else "runtime_mean_ms"
    metrics = {}
    for algorithm in ALGORITHMS:
        selected = [row for row in rows if row["algorithm"] == algorithm]
        errors = np.asarray([float(row[error_key]) for row in selected])
        runtimes = np.asarray([float(row[runtime_key]) for row in selected])
        metrics[algorithm] = {
            "median": float(np.median(errors)),
            "mae": float(np.mean(errors)),
            "max": float(np.max(errors)),
            "within_10": float(np.mean(errors <= 10.0) * 100.0),
            "within_20": float(np.mean(errors <= 20.0) * 100.0),
            "runtime": float(np.mean(runtimes)),
        }
    return metrics


def table(headers: list[str], rows: list[list[object]]) -> str:
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    lines.extend("| " + " | ".join(str(cell) for cell in row) + " |" for row in rows)
    return "\n".join(lines)


def transition(old: float, new: float, digits: int = 2, percent: bool = False) -> str:
    suffix = " pp" if percent else ""
    unit = "%" if percent else ""
    return (
        f"{old:.{digits}f}{unit} → {new:.{digits}f}{unit} "
        f"({new - old:+.{digits}f}{suffix})"
    )


def generate_report(
    old_rows: list[dict[str, str]],
    new_rows: list[dict[str, object]],
    output_path: Path,
) -> None:
    old_by_key = {
        (row["case_id"], row["algorithm"]): row
        for row in old_rows
    }
    new_by_key = {
        (str(row["case_id"]), str(row["algorithm"])): row
        for row in new_rows
    }
    old_metrics = metric_summary(new_rows, old=True)
    new_metrics = metric_summary(new_rows)

    overview = []
    for algorithm in ALGORITHMS:
        old = old_metrics[algorithm]
        new = new_metrics[algorithm]
        overview.append(
            [
                algorithm,
                transition(old["median"], new["median"]),
                transition(old["mae"], new["mae"]),
                transition(old["max"], new["max"]),
                transition(old["within_10"], new["within_10"], 1, True),
                transition(old["within_20"], new["within_20"], 1, True),
                transition(old["runtime"], new["runtime"]),
            ]
        )

    conclusion_rows = []
    for algorithm in ALGORITHMS:
        pairs = [
            (
                float(old_by_key[(case_id, algorithm)]["angular_error_deg"]),
                float(new_by_key[(case_id, algorithm)]["angular_error_deg"]),
                case_id,
            )
            for case_id in dict.fromkeys(row["case_id"] for row in old_rows)
        ]
        improved = sum(new < old for old, new, _ in pairs)
        worsened = sum(new > old for old, new, _ in pairs)
        old_mae = old_metrics[algorithm]["mae"]
        new_mae = new_metrics[algorithm]["mae"]
        if new_mae < old_mae:
            highlight = f"MAE giảm; sai số giảm ở {improved}/15 ca."
        elif new_mae > old_mae:
            highlight = f"MAE tăng dù sai số giảm ở {improved}/15 ca."
        else:
            highlight = f"MAE gần như không đổi; {improved} ca tốt hơn, {worsened} ca tệ hơn."

        worst = max(
            (
                (float(row["angular_error_deg"]), str(row["case_id"]))
                for row in new_rows
                if row["algorithm"] == algorithm
            ),
            key=lambda item: item[0],
        )
        over_20 = sum(
            float(row["angular_error_deg"]) > 20.0
            for row in new_rows
            if row["algorithm"] == algorithm
        )
        issue = (
            f"Còn {over_20} ca >20°; lớn nhất ở `{worst[1]}`."
            if over_20
            else f"Không còn ca >20°; lỗi lớn nhất ở `{worst[1]}`."
        )
        conclusion_rows.append([algorithm, highlight, issue])

    case_ids = list(dict.fromkeys(row["case_id"] for row in old_rows))
    snr_sweep = {
        case_id: next(row for row in old_rows if row["case_id"] == case_id)
        for case_id in case_ids
    }
    snr_groups = [
        (
            "SNR ≤0 dB",
            [
                case_id
                for case_id in case_ids
                if snr_sweep[case_id]["group"] == "Quét SNR"
                and float(snr_sweep[case_id]["snr_db"]) <= 0
            ],
        ),
        (
            "SNR ≥5 dB",
            [
                case_id
                for case_id in case_ids
                if snr_sweep[case_id]["group"] == "Quét SNR"
                and float(snr_sweep[case_id]["snr_db"]) >= 5
            ],
        ),
    ]
    snr_table_rows = []
    for algorithm in ALGORITHMS:
        cells: list[object] = [algorithm]
        for _, group_case_ids in snr_groups:
            old_errors = [
                float(old_by_key[(case_id, algorithm)]["angular_error_deg"])
                for case_id in group_case_ids
            ]
            new_errors = [
                float(new_by_key[(case_id, algorithm)]["angular_error_deg"])
                for case_id in group_case_ids
            ]
            cells.append(
                transition(float(np.mean(old_errors)), float(np.mean(new_errors)))
            )
        snr_table_rows.append(cells)

    rt60_groups = [
        ("0.25 s", ["rt60_0.25s"]),
        ("0.40 s", ["snr_+5dB"]),
        ("0.60 s", ["rt60_0.60s"]),
        ("0.80 s", ["rt60_0.80s"]),
    ]
    rt60_table_rows = []
    for algorithm in ALGORITHMS:
        cells = [algorithm]
        for _, group_case_ids in rt60_groups:
            old_errors = [
                float(old_by_key[(case_id, algorithm)]["angular_error_deg"])
                for case_id in group_case_ids
            ]
            new_errors = [
                float(new_by_key[(case_id, algorithm)]["angular_error_deg"])
                for case_id in group_case_ids
            ]
            cells.append(
                transition(float(np.mean(old_errors)), float(np.mean(new_errors)))
            )
        rt60_table_rows.append(cells)

    case_table_rows = []
    for case_id in case_ids:
        reference = snr_sweep[case_id]
        case_table_rows.append(
            [
                case_id,
                f"{float(reference['snr_db']):+.0f}",
                f"{float(reference['rt60_target_s']):.2f}",
                f"{reference['speech_file']} / {reference['noise_file']}",
                *[
                    transition(
                        float(old_by_key[(case_id, algorithm)]["angular_error_deg"]),
                        float(new_by_key[(case_id, algorithm)]["angular_error_deg"]),
                    )
                    .replace(" (", " (")
                    .split(" (", 1)[0]
                    for algorithm in ALGORITHMS
                ],
            ]
        )

    srp_speech_1111_old = [
        float(row["angular_error_deg"])
        for row in old_rows
        if row["algorithm"] == "SRP-PHAT" and row["speech_file"] == "1111.wav"
    ]
    srp_speech_1111_new = [
        float(row["angular_error_deg"])
        for row in new_rows
        if row["algorithm"] == "SRP-PHAT" and row["speech_file"] == "1111.wav"
    ]
    old_heavy = sum(error > 100.0 for error in srp_speech_1111_old)
    new_heavy = sum(error > 100.0 for error in srp_speech_1111_new)
    srp_note = (
        f"Với speech `1111.wav`, SRP-PHAT còn lỗi >100° ở "
        f"{new_heavy}/{len(srp_speech_1111_new)} ca "
        f"(bản cũ: {old_heavy}/{len(srp_speech_1111_old)})."
    )

    content = [
        "# Benchmark 4 thuật toán — Top 30% STFT",
        "",
        "## 1. Bảng so sánh tổng quan: Cũ (gốc) vs Mới (Top 30% + 300–2500 Hz)",
        "",
        "Δ = mới − cũ; với tỷ lệ phần trăm, Δ tính theo điểm phần trăm.",
        "",
        table(
            [
                "Thuật toán",
                "Median° (cũ → mới; Δ)",
                "MAE° (cũ → mới; Δ)",
                "Max° (cũ → mới; Δ)",
                "≤10° % (cũ → mới; Δ)",
                "≤20° % (cũ → mới; Δ)",
                "Runtime TB ms (cũ → mới; Δ)",
            ],
            overview,
        ),
        "",
        "## 2. Kết luận & vấn đề còn lại",
        "",
        table(
            [
                "Thuật toán",
                "Thay đổi nổi bật (tốt hơn / tệ hơn)",
                "Vấn đề còn tồn tại",
            ],
            conclusion_rows,
        ),
        "",
        "## 3. So sánh nhanh theo nhóm yếu tố",
        "",
        "### (a) Nhóm SNR trong 6 ca quét",
        "",
        table(
            [
                "Thuật toán",
                "SNR ≤0 dB: MAE cũ → mới (°)",
                "SNR ≥5 dB: MAE cũ → mới (°)",
            ],
            snr_table_rows,
        ),
        "",
        "### (b) Theo RT60",
        "",
        "RT60=0.40 s dùng ca `snr_+5dB`, cùng quy ước với báo cáo cũ.",
        "",
        table(
            [
                "Thuật toán",
                "0.25 s: MAE cũ → mới (°)",
                "0.40 s: MAE cũ → mới (°)",
                "0.60 s: MAE cũ → mới (°)",
                "0.80 s: MAE cũ → mới (°)",
            ],
            rt60_table_rows,
        ),
        "",
        "## 4. Ghi chú ngắn",
        "",
        "- Bản cũ dùng dải tần mặc định và không lọc khung; bản mới dùng 300–2500 Hz và giữ Top 30% khung STFT.",
        "- SRP-PHAT, MUSIC và NORMMUSIC nhận phổ STFT trong dải đã chọn, chỉ giữ các khung được xếp hạng năng lượng cao nhất.",
        "- GCC-PHAT tính framewise trên cùng chỉ số STFT; nếu TDOA không xác định, dùng nhánh dự phòng nối khung đã chọn bằng inverse STFT rồi chạy estimator miền thời gian.",
        f"- Dùng lại 15 cặp file/thông số trong CSV cũ (seed chọn cặp: {RANDOM_SEED}); runtime mới gồm tiền xử lý, 1 warm-up + 5 lần đo. {srp_note}",
        "",
        "## 5. Bảng đối chiếu 15 ca (gọn)",
        "",
        table(
            [
                "Ca",
                "SNR",
                "RT60",
                "Speech/Noise",
                "GCC-PHAT (cũ→mới°)",
                "SRP-PHAT (cũ→mới°)",
                "MUSIC (cũ→mới°)",
                "NORMMUSIC (cũ→mới°)",
            ],
            case_table_rows,
        ),
        "",
        f"Chi tiết từng estimator/ca: [`raw_csv/doa_4algo_top30_results.csv`](../raw_csv/doa_4algo_top30_results.csv).",
        "",
    ]
    with output_path.open("x", encoding="utf-8", newline="") as file:
        file.write("\n".join(content))


def write_csv(rows: list[dict[str, object]], output_path: Path) -> None:
    if not rows:
        raise ValueError("No benchmark results to write")
    with output_path.open("x", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    project_root = Path(__file__).resolve().parents[1]
    old_csv_path = project_root / OLD_CSV
    new_csv_path = project_root / NEW_CSV
    report_path = project_root / NEW_REPORT
    if not old_csv_path.is_file():
        raise FileNotFoundError(f"Reference results not found: {old_csv_path}")
    if new_csv_path.exists() or report_path.exists():
        raise FileExistsError(
            "Refusing to overwrite an existing Top 30% CSV or report"
        )

    _, old_rows = read_reference_rows(old_csv_path)
    rows_by_case: OrderedDict[str, list[dict[str, str]]] = OrderedDict()
    for row in old_rows:
        rows_by_case.setdefault(row["case_id"], []).append(row)

    microphone_array = create_microphone_array()
    new_rows: list[dict[str, object]] = []
    for case_id, reference_rows in rows_by_case.items():
        reference = reference_rows[0]
        speech, noise = read_audio_pair(project_root, reference)
        audio = simulate_case(microphone_array, reference, speech, noise)
        case_results = benchmark_case(
            reference_rows,
            microphone_array,
            audio,
        )
        new_rows.extend(case_results)
        print(
            f"{case_id}: {reference['speech_file']} + {reference['noise_file']} "
            f"({len(case_results)} algorithms)",
            flush=True,
        )

    if len(new_rows) != 60:
        raise RuntimeError(f"Expected 60 new estimator results, got {len(new_rows)}")
    new_csv_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    write_csv(new_rows, new_csv_path)
    generate_report(old_rows, new_rows, report_path)
    print(f"CSV: {new_csv_path}")
    print(f"Report: {report_path}")


if __name__ == "__main__":
    main()
