import csv
import math
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pyroomacoustics as pra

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
from robot_audio_localization.geometry.coordinates import angular_error
from robot_audio_localization.geometry.microphone_array import MicrophoneArray
from robot_audio_localization.simulation.doa_simulator import DOASimulator
from robot_audio_localization.simulation.source import SoundSource


SAMPLE_RATE = 16000
SOUND_SPEED = 343.0
RANDOM_SEED = 42
SOURCE_WALL_CLEARANCE_M = 0.5
WARMUP_RUNS = 1
TIMED_RUNS = 5

MICROPHONE_POSITIONS = np.array(
    [
        [0.035, 0.0, -0.035, 0.0],
        [0.0, 0.035, 0.0, -0.035],
        [0.0, 0.0, 0.0, 0.0],
    ],
    dtype=np.float32,
)
CHANNEL_NAMES = ("M0", "M1", "M2", "M3")
ALGORITHM_ORDER = ("GCC-PHAT", "SRP-PHAT", "MUSIC", "NORMMUSIC")


@dataclass(frozen=True)
class Case:
    case_id: str
    group: str
    room_type: str
    room_size_m: tuple[float, float, float]
    rt60_s: float
    snr_db: float
    target_azimuth_deg: float
    target_distance_m: float
    noise_azimuth_deg: float
    noise_distance_m: float


def build_cases() -> list[Case]:
    living_room = (6.0, 4.5, 3.0)
    cases = []

    for snr_db in (-10, -5, 0, 5, 10, 15):
        cases.append(
            Case(
                case_id=f"snr_{snr_db:+d}dB",
                group="Quét SNR",
                room_type="Phòng khách",
                room_size_m=living_room,
                rt60_s=0.4,
                snr_db=float(snr_db),
                target_azimuth_deg=60.0,
                target_distance_m=1.5,
                noise_azimuth_deg=150.0,
                noise_distance_m=2.0,
            )
        )

    for rt60_s in (0.25, 0.60, 0.80):
        cases.append(
            Case(
                case_id=f"rt60_{rt60_s:.2f}s",
                group="Quét RT60",
                room_type="Phòng khách",
                room_size_m=living_room,
                rt60_s=rt60_s,
                snr_db=5.0,
                target_azimuth_deg=60.0,
                target_distance_m=1.5,
                noise_azimuth_deg=150.0,
                noise_distance_m=2.0,
            )
        )

    for separation_deg, noise_azimuth_deg in (
        (15.0, 75.0),
        (45.0, 105.0),
        (180.0, 240.0),
    ):
        cases.append(
            Case(
                case_id=f"separation_{separation_deg:.0f}deg",
                group="Quét góc tách",
                room_type="Phòng khách",
                room_size_m=living_room,
                rt60_s=0.4,
                snr_db=5.0,
                target_azimuth_deg=60.0,
                target_distance_m=1.5,
                noise_azimuth_deg=noise_azimuth_deg,
                noise_distance_m=2.0,
            )
        )

    for case_id, room_type, room_size in (
        ("room_bedroom", "Phòng ngủ/trọ", (4.0, 3.5, 2.8)),
        ("room_meeting", "Phòng họp/lớp", (8.0, 6.0, 3.0)),
        ("room_hallway", "Phòng dài/hành lang rộng", (10.0, 3.5, 3.2)),
    ):
        cases.append(
            Case(
                case_id=case_id,
                group="Đổi phòng",
                room_type=room_type,
                room_size_m=room_size,
                rt60_s=0.4,
                snr_db=5.0,
                target_azimuth_deg=60.0,
                target_distance_m=1.5,
                noise_azimuth_deg=150.0,
                noise_distance_m=2.0,
            )
        )

    if len(cases) != 15:
        raise RuntimeError(f"Expected 15 cases, constructed {len(cases)}")
    return cases


def create_microphone_array() -> MicrophoneArray:
    return MicrophoneArray(
        positions=MICROPHONE_POSITIONS,
        channel_names=CHANNEL_NAMES,
        sample_rate=SAMPLE_RATE,
    )


def create_estimators(
    microphone_array: MicrophoneArray,
) -> dict[str, object]:
    return {
        "GCC-PHAT": GCCPHATDOAEstimator(microphone_array),
        "SRP-PHAT": SRPPHATDOAEstimator(microphone_array),
        "MUSIC": MUSICDOAEstimator(microphone_array),
        "NORMMUSIC": NormMUSICDOAEstimator(microphone_array),
    }


def balanced_file_choices(
    files: list[Path],
    count: int,
    rng: np.random.Generator,
) -> list[Path]:
    if not files:
        raise FileNotFoundError("No WAV files found for audio selection")
    if len(files) > count:
        raise ValueError(
            f"Cannot guarantee every one of {len(files)} files is used "
            f"in only {count} cases"
        )

    choices = [files[index % len(files)] for index in range(count)]
    rng.shuffle(choices)
    if set(choices) != set(files):
        raise RuntimeError("Balanced random selection omitted an audio file")
    return choices


def source_distance_with_wall_clearance(
    room_size_m: tuple[float, float, float],
    azimuth_deg: float,
    requested_distance_m: float,
) -> float:
    half_x, half_y, half_z = (dimension / 2 for dimension in room_size_m)
    available = (
        half_x - SOURCE_WALL_CLEARANCE_M,
        half_y - SOURCE_WALL_CLEARANCE_M,
        half_z - SOURCE_WALL_CLEARANCE_M,
    )
    if min(available) <= 0:
        raise ValueError(
            f"Room {room_size_m} cannot keep sources "
            f"{SOURCE_WALL_CLEARANCE_M} m from every wall"
        )

    angle = math.radians(azimuth_deg)
    direction = (math.cos(angle), math.sin(angle), 0.0)
    limits = [
        available[index] / abs(component)
        for index, component in enumerate(direction)
        if abs(component) > 1e-12
    ]
    max_distance = min(limits)
    return min(requested_distance_m, max_distance)


def source_position(
    room_size_m: tuple[float, float, float],
    azimuth_deg: float,
    distance_m: float,
) -> np.ndarray:
    angle = math.radians(azimuth_deg)
    center = np.asarray(room_size_m, dtype=np.float64) / 2
    direction = np.array([math.cos(angle), math.sin(angle), 0.0])
    return center + distance_m * direction


def source_wall_clearance(
    position: np.ndarray,
    room_size_m: tuple[float, float, float],
) -> float:
    room_size = np.asarray(room_size_m, dtype=np.float64)
    return float(np.min(np.concatenate((position, room_size - position))))


def measure_t30_estimate(
    microphone_array: MicrophoneArray,
    case: Case,
    max_order: int,
    energy_absorption: float,
    target_distance_m: float,
) -> float | None:
    room = pra.ShoeBox(
        case.room_size_m,
        fs=SAMPLE_RATE,
        max_order=max_order,
        materials=pra.Material(energy_absorption=energy_absorption),
    )
    room.add_source(
        source_position(
            case.room_size_m,
            case.target_azimuth_deg,
            target_distance_m,
        )
    )
    room_center = np.asarray(case.room_size_m, dtype=np.float64)[:, np.newaxis] / 2
    room.add_microphone_array(room_center + microphone_array.positions)
    room.compute_rir()

    measured = float(
        pra.experimental.measure_rt60(
            room.rir[0][0],
            fs=SAMPLE_RATE,
            decay_db=30,
        )
    )
    if not np.isfinite(measured) or measured <= 0:
        print(f"WARNING: T30 estimate unavailable for {case.case_id}")
        return None
    return measured


def circular_separation(case: Case) -> float:
    return float(
        abs(
            (case.noise_azimuth_deg - case.target_azimuth_deg + 180.0)
            % 360.0
            - 180.0
        )
    )


def run_case(
    case: Case,
    speech_path: Path,
    noise_path: Path,
    speech_signal: np.ndarray,
    noise_signal: np.ndarray,
    microphone_array: MicrophoneArray,
    estimators: dict[str, object],
) -> list[dict[str, object]]:
    target_distance_m = source_distance_with_wall_clearance(
        case.room_size_m,
        case.target_azimuth_deg,
        case.target_distance_m,
    )
    noise_distance_m = source_distance_with_wall_clearance(
        case.room_size_m,
        case.noise_azimuth_deg,
        case.noise_distance_m,
    )
    if noise_signal.size < speech_signal.size:
        raise ValueError(
            f"{noise_path.name} is shorter than {speech_path.name} "
            "after resampling"
        )
    noise_signal = noise_signal[: speech_signal.size]

    energy_absorption, max_order = pra.inverse_sabine(
        case.rt60_s,
        case.room_size_m,
    )
    simulator = DOASimulator(
        microphone_array=microphone_array,
        room_size=case.room_size_m,
        max_order=max_order,
        energy_absorption=energy_absorption,
    )
    signals = simulator.simulate(
        target_source=SoundSource(
            signal=speech_signal,
            azimuth_deg=case.target_azimuth_deg,
            distance_m=target_distance_m,
        ),
        interference_sources=[
            SoundSource(
                signal=noise_signal,
                azimuth_deg=case.noise_azimuth_deg,
                distance_m=noise_distance_m,
            )
        ],
        snr_db=case.snr_db,
    )
    audio = AudioData(
        signals=signals,
        sample_rate=SAMPLE_RATE,
        channel_names=microphone_array.channel_names,
    )
    t30_estimate_s = measure_t30_estimate(
        microphone_array,
        case,
        int(max_order),
        float(energy_absorption),
        target_distance_m,
    )

    target_clearance_m = source_wall_clearance(
        source_position(
            case.room_size_m,
            case.target_azimuth_deg,
            target_distance_m,
        ),
        case.room_size_m,
    )
    noise_clearance_m = source_wall_clearance(
        source_position(
            case.room_size_m,
            case.noise_azimuth_deg,
            noise_distance_m,
        ),
        case.room_size_m,
    )
    distance_notes = []
    if target_distance_m < case.target_distance_m - 1e-9:
        distance_notes.append(
            f"target {case.target_distance_m:.3f}->{target_distance_m:.3f} m"
        )
    if noise_distance_m < case.noise_distance_m - 1e-9:
        distance_notes.append(
            f"noise {case.noise_distance_m:.3f}->{noise_distance_m:.3f} m"
        )

    results = []
    for algorithm in ALGORITHM_ORDER:
        estimator = estimators[algorithm]
        estimator.estimate(audio)
        runtimes_ms = []
        estimate = None
        for _ in range(TIMED_RUNS):
            start = time.perf_counter()
            estimate = estimator.estimate(audio)
            runtimes_ms.append((time.perf_counter() - start) * 1000.0)
        if estimate is None:
            raise RuntimeError(f"{algorithm} produced no estimate for {case.case_id}")

        results.append(
            {
                "case_id": case.case_id,
                "group": case.group,
                "room_type": case.room_type,
                "algorithm": algorithm,
                "speech_file": speech_path.name,
                "noise_file": noise_path.name,
                "room_x_m": case.room_size_m[0],
                "room_y_m": case.room_size_m[1],
                "room_z_m": case.room_size_m[2],
                "rt60_target_s": case.rt60_s,
                "snr_db": case.snr_db,
                "target_azimuth_deg": case.target_azimuth_deg,
                "target_distance_requested_m": case.target_distance_m,
                "target_distance_actual_m": target_distance_m,
                "target_wall_clearance_m": target_clearance_m,
                "noise_azimuth_deg": case.noise_azimuth_deg,
                "noise_distance_requested_m": case.noise_distance_m,
                "noise_distance_actual_m": noise_distance_m,
                "noise_wall_clearance_m": noise_clearance_m,
                "distance_adjustment": "; ".join(distance_notes),
                "angular_separation_deg": circular_separation(case),
                "energy_absorption": float(energy_absorption),
                "max_order": int(max_order),
                "t30_estimate_s": t30_estimate_s,
                "estimated_azimuth_deg": float(estimate.azimuth_deg),
                "angular_error_deg": float(
                    angular_error(
                        estimate.azimuth_deg,
                        case.target_azimuth_deg,
                    )
                ),
                "runtime_mean_ms": float(np.mean(runtimes_ms)),
                "warmup_runs": WARMUP_RUNS,
                "timed_runs": TIMED_RUNS,
            }
        )

    adjustment_text = "; ".join(distance_notes) if distance_notes else "none"
    print(
        f"{case.case_id}: speech={speech_path.name}, noise={noise_path.name}, "
        f"alpha={energy_absorption:.4f}, max_order={max_order}, "
        f"distance_adjustment={adjustment_text}"
    )
    return results


def write_csv(rows: list[dict[str, object]], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def metric_rows(rows: list[dict[str, object]]) -> dict[str, dict[str, float]]:
    metrics = {}
    for algorithm in ALGORITHM_ORDER:
        selected = [
            row for row in rows if row["algorithm"] == algorithm
        ]
        errors = np.asarray(
            [float(row["angular_error_deg"]) for row in selected],
            dtype=np.float64,
        )
        runtimes = np.asarray(
            [float(row["runtime_mean_ms"]) for row in selected],
            dtype=np.float64,
        )
        metrics[algorithm] = {
            "median": float(np.median(errors)),
            "mae": float(np.mean(errors)),
            "max": float(np.max(errors)),
            "within_10": float(np.mean(errors <= 10.0) * 100.0),
            "within_20": float(np.mean(errors <= 20.0) * 100.0),
            "runtime": float(np.mean(runtimes)),
        }
    return metrics


def fmt(value: object, digits: int = 2) -> str:
    if value is None:
        return "n/a"
    return f"{float(value):.{digits}f}"


def markdown_table(headers: list[str], rows: list[list[object]]) -> str:
    output = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    output.extend(
        "| " + " | ".join(str(cell) for cell in row) + " |"
        for row in rows
    )
    return "\n".join(output)


def factor_table(
    all_rows: list[dict[str, object]],
    selected_cases: list[Case],
    factor_name: str,
    value_for_case,
) -> str:
    def sort_key(value: object) -> tuple[int, object]:
        try:
            return (0, float(value))
        except (TypeError, ValueError):
            return (1, str(value))

    factor_values = sorted(
        {value_for_case(case) for case in selected_cases},
        key=sort_key,
    )
    table_rows = []
    for value in factor_values:
        selected_ids = {
            case.case_id
            for case in selected_cases
            if value_for_case(case) == value
        }
        for algorithm in ALGORITHM_ORDER:
            selected = [
                row
                for row in all_rows
                if row["case_id"] in selected_ids
                and row["algorithm"] == algorithm
            ]
            errors = np.asarray(
                [float(row["angular_error_deg"]) for row in selected],
                dtype=np.float64,
            )
            table_rows.append(
                [
                    value,
                    algorithm,
                    len(selected),
                    fmt(np.median(errors)),
                    fmt(np.mean(errors)),
                    fmt(np.max(errors)),
                    fmt(np.mean(errors <= 10.0) * 100.0),
                    fmt(np.mean([float(r["runtime_mean_ms"]) for r in selected])),
                ]
            )

    return markdown_table(
        [factor_name, "Thuật toán", "N", "Median°", "MAE°", "Max°", "≤10° %", "Runtime ms"],
        table_rows,
    )


def case_lookup(cases: list[Case]) -> dict[str, Case]:
    return {case.case_id: case for case in cases}


def algorithm_conclusions(
    rows: list[dict[str, object]],
    cases: list[Case],
    metrics: dict[str, dict[str, float]],
) -> list[str]:
    by_case = case_lookup(cases)
    conclusions = []
    for algorithm in ALGORITHM_ORDER:
        selected = [row for row in rows if row["algorithm"] == algorithm]
        worst = max(selected, key=lambda row: float(row["angular_error_deg"]))
        worst_case = by_case[str(worst["case_id"])]

        low_snr = [
            row for row in selected
            if by_case[str(row["case_id"])].group == "Quét SNR"
            and by_case[str(row["case_id"])].snr_db <= 0
        ]
        high_rt60 = [
            row for row in selected
            if by_case[str(row["case_id"])].group == "Quét RT60"
            and by_case[str(row["case_id"])].rt60_s == 0.8
        ]
        close_sources = [
            row for row in selected
            if by_case[str(row["case_id"])].group == "Quét góc tách"
            and circular_separation(by_case[str(row["case_id"])]) == 15.0
        ]
        narrow_rooms = [
            row for row in selected
            if by_case[str(row["case_id"])].room_type
            in ("Phòng ngủ/trọ", "Phòng dài/hành lang rộng")
        ]

        statement = (
            f"- **{algorithm}:** Median error {metrics[algorithm]['median']:.2f}°, "
            f"MAE {metrics[algorithm]['mae']:.2f}°, max {metrics[algorithm]['max']:.2f}°; "
            f"{metrics[algorithm]['within_10']:.1f}% ca ≤10° và "
            f"{metrics[algorithm]['within_20']:.1f}% ca ≤20°. "
            f"Sai số lớn nhất ở `{worst_case.case_id}` "
            f"({float(worst['angular_error_deg']):.2f}°)."
        )
        statement += (
            f" MAE ở 3 ca SNR ≤0 dB: {np.mean([r['angular_error_deg'] for r in low_snr]):.2f}°;"
            f" ca RT60=0.80 s: {float(high_rt60[0]['angular_error_deg']):.2f}°;"
            f" ca tách 15°: {float(close_sources[0]['angular_error_deg']):.2f}°;"
            f" MAE ở phòng ngủ/trọ và hành lang: "
            f"{np.mean([r['angular_error_deg'] for r in narrow_rooms]):.2f}°."
        )
        if algorithm == "NORMMUSIC":
            music_errors = {
                str(row["case_id"]): float(row["angular_error_deg"])
                for row in rows
                if row["algorithm"] == "MUSIC"
            }
            norm_errors = {
                str(row["case_id"]): float(row["angular_error_deg"])
                for row in selected
            }
            differences = [
                norm_errors[case_id] - music_errors[case_id]
                for case_id in norm_errors
            ]
            better = sum(difference < -1e-9 for difference in differences)
            worse = sum(difference > 1e-9 for difference in differences)
            tied = len(differences) - better - worse
            changed_cases = [
                f"`{case_id}` ({difference:+.2f}°)"
                for case_id, difference in zip(norm_errors, differences)
                if abs(difference) > 1e-9
            ]
            changed_text = (
                ", ".join(changed_cases)
                if changed_cases
                else "không có ca nào"
            )
            statement += (
                f" So với MUSIC: NORMMUSIC sai số thấp hơn ở {better}/15 ca, "
                f"cao hơn ở {worse}/15 ca, bằng nhau ở {tied}/15 ca; "
                f"MAE chênh {np.mean(differences):+.2f}° "
                f"(NORMMUSIC trừ MUSIC). Ca có sai số khác nhau: {changed_text}."
            )
        conclusions.append(statement)
    return conclusions


def generate_report(
    rows: list[dict[str, object]],
    cases: list[Case],
    output_path: Path,
) -> None:
    metrics = metric_rows(rows)
    summary = []
    for algorithm in ALGORITHM_ORDER:
        values = metrics[algorithm]
        summary.append(
            [
                algorithm,
                fmt(values["median"]),
                fmt(values["mae"]),
                fmt(values["max"]),
                fmt(values["within_10"], 1),
                fmt(values["within_20"], 1),
                fmt(values["runtime"], 3),
            ]
        )

    base_case = next(case for case in cases if case.case_id == "snr_+5dB")
    rt60_cases = [
        base_case,
        *[case for case in cases if case.group == "Quét RT60"],
    ]
    separation_cases = [
        base_case,
        *[case for case in cases if case.group == "Quét góc tách"],
    ]
    room_cases = [
        base_case,
        *[case for case in cases if case.group == "Đổi phòng"],
    ]
    snr_cases = [case for case in cases if case.group == "Quét SNR"]

    adjustments = [
        row
        for row in rows
        if row["algorithm"] == ALGORITHM_ORDER[0]
        and row["distance_adjustment"]
    ]
    adjustment_text = (
        "; ".join(
            f"`{row['case_id']}`: {row['distance_adjustment']}"
            for row in adjustments
        )
        if adjustments
        else "Không có nguồn nào cần thu gọn khoảng cách."
    )

    content = [
        "# Báo cáo Phase 2 — benchmark 4 thuật toán DOA",
        "",
        "## Bảng tổng hợp",
        "",
        markdown_table(
            [
                "Thuật toán",
                "Median error °",
                "MAE °",
                "Max error °",
                "Ca ≤10° %",
                "Ca ≤20° %",
                "Runtime TB ms",
            ],
            summary,
        ),
        "",
        f"Số liệu gồm {len(cases)} ca chung cho cả 4 thuật toán. "
        "Runtime là trung bình 5 lần đo sau 1 lần warm-up cho mỗi estimator/ca.",
        "",
        "## Kết luận và vấn đề theo thuật toán",
        "",
        *algorithm_conclusions(rows, cases, metrics),
        "",
        "## Theo từng yếu tố",
        "",
        "### SNR",
        "",
        factor_table(
            rows,
            snr_cases,
            "SNR dB",
            lambda case: f"{case.snr_db:+.0f}",
        ),
        "",
        "### RT60",
        "",
        "Mức 0.40 s dùng lại ca SNR=5 dB ở nhóm SNR; ba mức còn lại là các ca mới.",
        "",
        factor_table(
            rows,
            rt60_cases,
            "RT60 s",
            lambda case: f"{case.rt60_s:.2f}",
        ),
        "",
        "### Góc tách hai nguồn",
        "",
        "Góc tách 90° dùng lại ca SNR=5 dB ở nhóm SNR.",
        "",
        factor_table(
            rows,
            separation_cases,
            "Góc tách °",
            lambda case: f"{circular_separation(case):.0f}",
        ),
        "",
        "### Loại phòng",
        "",
        "Bảng dùng ca SNR=5 dB làm phòng khách đối chứng và 3 ca đổi phòng.",
        "",
        factor_table(
            rows,
            room_cases,
            "Loại phòng",
            lambda case: case.room_type,
        ),
        "",
        "## Thiết lập đo",
        "",
        "- Audio được quét từ `datasets/speech/*.wav` và `datasets/noise/*.wav`, "
        "nạp bằng `load_mono_wav`, downmix mono/resample 16 kHz; noise được cắt "
        "theo độ dài speech.",
        "- Seed chọn cặp audio: 42. Lựa chọn được cân bằng để mọi file WAV "
        "được dùng ít nhất một lần; cùng cặp audio và cùng tín hiệu 4 kênh "
        "được đưa cho cả bốn thuật toán trong mỗi ca.",
        "- Mảng 4-mic được đặt ở tâm phòng. Mỗi nguồn được giữ cách tường "
        "ít nhất 0.50 m. Điều chỉnh khoảng cách đã áp dụng: "
        f"{adjustment_text}",
        "- `energy_absorption` và `max_order` lấy từ `pra.inverse_sabine` "
        "cho RT60 và kích thước của từng ca.",
        "- T30 là kết quả `pra.experimental.measure_rt60(..., decay_db=30)` "
        "trên RIR từ nguồn target đến microphone M0; hàm trả về RT60 ngoại suy "
        "từ đoạn suy giảm 30 dB.",
        "- Runtime là trung bình 5 lần đo sau 1 lần warm-up. Sai số là góc "
        "vòng 360° trong khoảng 0–180°.",
        "",
        "## Phụ lục — 15 ca chi tiết",
        "",
        "Khoảng cách nguồn dưới đây là khoảng cách thực tế sau khi áp dụng "
        "điều kiện cách tường ít nhất 0.50 m.",
        "",
    ]

    rows_by_case = {
        case.case_id: {
            str(row["algorithm"]): row
            for row in rows
            if row["case_id"] == case.case_id
        }
        for case in cases
    }
    appendix_rows = []
    for case in cases:
        result_set = rows_by_case[case.case_id]
        reference = result_set[ALGORITHM_ORDER[0]]
        appendix_rows.append(
            [
                case.case_id,
                case.group,
                case.room_type,
                f"{case.room_size_m[0]:g}×{case.room_size_m[1]:g}×{case.room_size_m[2]:g}",
                fmt(case.rt60_s),
                fmt(case.snr_db, 0),
                fmt(circular_separation(case), 0),
                f"{case.target_azimuth_deg:.0f}°/{reference['target_distance_actual_m']:.3f}m",
                f"{case.noise_azimuth_deg:.0f}°/{reference['noise_distance_actual_m']:.3f}m",
                fmt(reference["energy_absorption"], 4),
                reference["max_order"],
                fmt(reference["t30_estimate_s"]),
                str(reference["speech_file"]),
                str(reference["noise_file"]),
                *[
                    (
                        f"{float(result_set[algorithm]['estimated_azimuth_deg']):.0f}° "
                        f"(err {float(result_set[algorithm]['angular_error_deg']):.2f}°, "
                        f"{float(result_set[algorithm]['runtime_mean_ms']):.3f} ms)"
                    )
                    for algorithm in ALGORITHM_ORDER
                ],
            ]
        )
    content.extend(
        [
            markdown_table(
                [
                    "Ca",
                    "Nhóm",
                    "Phòng",
                    "Kích thước m",
                    "RT60 s",
                    "SNR dB",
                    "Tách °",
                    "Target az/r",
                    "Noise az/r",
                    "Absorption",
                    "max_order",
                    "T30 s",
                    "Speech",
                    "Noise",
                    *[
                        f"{algorithm}: azimuth (error, runtime)"
                        for algorithm in ALGORITHM_ORDER
                    ],
                ],
                appendix_rows,
            ),
            "",
            f"Chi tiết đầy đủ: `raw_csv/doa_4algo_results.csv` "
            f"({len(rows)} dòng kết quả estimator/ca).",
            "",
        ]
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(content), encoding="utf-8")


def main() -> None:
    project_root = Path(__file__).resolve().parents[1]
    speech_dir = project_root / "datasets" / "speech"
    noise_dir = project_root / "datasets" / "noise"
    speech_files = sorted(speech_dir.glob("*.wav"))
    noise_files = sorted(noise_dir.glob("*.wav"))
    cases = build_cases()

    rng = np.random.default_rng(RANDOM_SEED)
    speech_choices = balanced_file_choices(speech_files, len(cases), rng)
    noise_choices = balanced_file_choices(noise_files, len(cases), rng)
    speech_audio = {
        path: load_mono_wav(path, SAMPLE_RATE)
        for path in speech_files
    }
    noise_audio = {
        path: load_mono_wav(path, SAMPLE_RATE)
        for path in noise_files
    }

    microphone_array = create_microphone_array()
    estimators = create_estimators(microphone_array)
    all_rows = []

    for case, speech_path, noise_path in zip(
        cases,
        speech_choices,
        noise_choices,
    ):
        all_rows.extend(
            run_case(
                case,
                speech_path,
                noise_path,
                speech_audio[speech_path],
                noise_audio[noise_path],
                microphone_array,
                estimators,
            )
        )

    csv_path = project_root / "raw_csv" / "doa_4algo_results.csv"
    report_path = project_root / "reports" / "doa_4algo_report.md"
    write_csv(all_rows, csv_path)
    generate_report(all_rows, cases, report_path)

    print(f"\nCSV saved to: {csv_path}")
    print(f"Report saved to: {report_path}")


if __name__ == "__main__":
    main()
