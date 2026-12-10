import csv
import json
import math
import random
import tempfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy.io import wavfile

from robot_audio_localization.data.audio_io import load_mono_wav
from robot_audio_localization.geometry.config_loader import load_microphone_array
from robot_audio_localization.simulation.doa_simulator import DOASimulator
from robot_audio_localization.simulation.source import SoundSource

_SPLITS = ("train", "val", "test")
_SOURCE_COLUMNS = {"audio_path", "split", "speaker_id", "utterance_id"}
_MANIFEST_COLUMNS = [
    "sample_id",
    "source_id",
    "speaker_id",
    "utterance_id",
    "audio_path",
    "azimuth_deg",
    "distance_m",
    "snr_db",
    "rt60_s",
    "condition",
    "sample_rate",
    "num_channels",
    "split",
    "source_split",
    "global_peak_scale",
]


@dataclass(frozen=True)
class SourceUtterance:
    audio_path: Path
    split: str
    speaker_id: str
    utterance_id: str
    source_split: str


def _resolve_path(path: str | Path, project_root: Path) -> Path:
    resolved = Path(path)
    if not resolved.is_absolute():
        resolved = project_root / resolved
    return resolved.resolve()


def _read_source_manifest(
    manifest_path: Path,
    project_root: Path,
) -> list[SourceUtterance]:
    if not manifest_path.is_file():
        raise FileNotFoundError(
            f"VIVOS source manifest not found: {manifest_path}"
        )

    with manifest_path.open(
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as manifest_file:
        reader = csv.DictReader(manifest_file)
        fieldnames = reader.fieldnames
        if fieldnames is None:
            raise ValueError("VIVOS source manifest is empty")
        if len(fieldnames) != len(set(fieldnames)):
            raise ValueError("VIVOS source manifest has duplicate columns")

        missing_columns = _SOURCE_COLUMNS.difference(fieldnames)
        if missing_columns:
            missing = ", ".join(sorted(missing_columns))
            raise ValueError(
                f"VIVOS source manifest is missing columns: {missing}"
            )

        utterances: list[SourceUtterance] = []
        seen_utterances: set[str] = set()
        speaker_splits: dict[str, str] = {}
        for row_number, row in enumerate(reader, start=2):
            if None in row:
                raise ValueError(
                    f"VIVOS manifest row {row_number} has more values "
                    "than columns"
                )

            values = {
                column: (row.get(column) or "").strip()
                for column in _SOURCE_COLUMNS
            }
            if any(not value for value in values.values()):
                raise ValueError(
                    f"VIVOS manifest row {row_number} has an empty "
                    "required value"
                )

            split = values["split"]
            if split not in _SPLITS:
                raise ValueError(
                    f"Unsupported split {split!r} in VIVOS manifest "
                    f"row {row_number}"
                )

            utterance_id = values["utterance_id"]
            if utterance_id in seen_utterances:
                raise ValueError(
                    f"Duplicate utterance_id {utterance_id!r} "
                    f"in VIVOS manifest row {row_number}"
                )
            seen_utterances.add(utterance_id)

            speaker_id = values["speaker_id"]
            previous_split = speaker_splits.setdefault(speaker_id, split)
            if previous_split != split:
                raise ValueError(
                    f"Speaker {speaker_id!r} appears in both "
                    f"{previous_split!r} and {split!r} splits"
                )

            audio_path = _resolve_path(values["audio_path"], project_root)
            source_split = (row.get("source_split") or "").strip()
            utterances.append(
                SourceUtterance(
                    audio_path=audio_path,
                    split=split,
                    speaker_id=speaker_id,
                    utterance_id=utterance_id,
                    source_split=source_split,
                )
            )

    if not utterances:
        raise ValueError("VIVOS source manifest contains no utterances")
    return utterances


def _select_source_utterances(
    utterances: list[SourceUtterance],
    utterances_per_speaker: int,
    seed: int,
) -> dict[str, list[SourceUtterance]]:
    if (
        isinstance(utterances_per_speaker, bool)
        or not isinstance(utterances_per_speaker, int)
        or utterances_per_speaker <= 0
    ):
        raise ValueError("utterances_per_speaker must be a positive integer")
    if isinstance(seed, bool) or not isinstance(seed, int) or seed < 0:
        raise ValueError("seed must be a non-negative integer")

    grouped: dict[str, dict[str, list[SourceUtterance]]] = {
        split: {} for split in _SPLITS
    }
    for utterance in utterances:
        grouped[utterance.split].setdefault(
            utterance.speaker_id,
            [],
        ).append(utterance)

    missing_splits = [split for split in _SPLITS if not grouped[split]]
    if missing_splits:
        raise ValueError(
            "VIVOS manifest must contain train, val, and test splits; "
            f"missing {', '.join(missing_splits)}"
        )

    rng = random.Random(seed)
    selected: dict[str, list[SourceUtterance]] = {}
    for split in _SPLITS:
        selected[split] = []
        for speaker_id in sorted(grouped[split]):
            speaker_utterances = sorted(
                grouped[split][speaker_id],
                key=lambda utterance: utterance.utterance_id,
            )
            if len(speaker_utterances) < utterances_per_speaker:
                raise ValueError(
                    f"Speaker {speaker_id!r} in {split!r} has only "
                    f"{len(speaker_utterances)} utterances; requested "
                    f"{utterances_per_speaker}"
                )
            selected[split].extend(
                rng.sample(speaker_utterances, utterances_per_speaker)
            )
    return selected


def _to_pcm16(
    signals: np.ndarray,
    num_channels: int,
) -> tuple[np.ndarray, float]:
    signals = np.asarray(signals, dtype=np.float64)
    if signals.ndim != 2 or signals.shape[0] != num_channels:
        raise ValueError(
            f"Simulated signals must have shape ({num_channels}, n_samples)"
        )
    if signals.shape[1] == 0:
        raise ValueError("Simulated signals cannot be empty")
    if not np.all(np.isfinite(signals)):
        raise ValueError("Simulated signals must contain finite values")

    peak = float(np.max(np.abs(signals)))
    peak_scale = 1.0 if peak <= 0.999 else 0.999 / peak
    pcm = np.rint(
        np.clip(signals * peak_scale, -1.0, 1.0).T * 32767.0
    ).astype(np.int16)
    return pcm, peak_scale


def generate_synthetic_dataset(
    source_manifest: str | Path,
    array_config: str | Path,
    output_dir: str | Path,
    project_root: str | Path,
    utterances_per_speaker: int = 1,
    azimuth_step_deg: int = 10,
    distance_m: float = 1.5,
    seed: int = 42,
) -> dict[str, int]:
    """Generate a deterministic, clean, speaker-independent DOA pilot set."""
    project_root = Path(project_root).resolve()
    source_manifest = _resolve_path(source_manifest, project_root)
    array_config = _resolve_path(array_config, project_root)
    output_dir = _resolve_path(output_dir, project_root)

    try:
        output_relative_path = output_dir.relative_to(project_root)
    except ValueError as error:
        raise ValueError("output_dir must be inside project_root") from error

    if output_dir.exists():
        raise FileExistsError(
            f"Output directory already exists; choose a new path: {output_dir}"
        )
    if (
        isinstance(azimuth_step_deg, bool)
        or not isinstance(azimuth_step_deg, int)
        or azimuth_step_deg <= 0
        or 360 % azimuth_step_deg
    ):
        raise ValueError(
            "azimuth_step_deg must be a positive integer divisor of 360"
        )
    if not math.isfinite(distance_m) or distance_m <= 0:
        raise ValueError("distance_m must be finite and positive")

    source_utterances = _read_source_manifest(
        source_manifest,
        project_root,
    )
    selected = _select_source_utterances(
        source_utterances,
        utterances_per_speaker,
        seed,
    )
    for split_utterances in selected.values():
        for utterance in split_utterances:
            if not utterance.audio_path.is_file():
                raise FileNotFoundError(
                    f"VIVOS audio not found: {utterance.audio_path}"
                )

    microphone_array = load_microphone_array(
        array_config,
        expected_array_id="respeaker_mic_array_v2",
    )
    if microphone_array.num_mics != 4:
        raise ValueError("Synthetic DOA generation requires exactly 4 mics")

    azimuths = list(range(0, 360, azimuth_step_deg))
    room_size_m = (8.0, 6.0, 3.0)
    simulator = DOASimulator(
        microphone_array=microphone_array,
        room_size=room_size_m,
        max_order=0,
        energy_absorption=1.0,
    )

    output_dir.parent.mkdir(parents=True, exist_ok=True)
    sample_counts: dict[str, int] = {}
    with tempfile.TemporaryDirectory(
        prefix=f".{output_dir.name}.tmp-",
        dir=output_dir.parent,
    ) as temporary_directory:
        staging_dir = Path(temporary_directory)
        for split in _SPLITS:
            audio_dir = staging_dir / "audio" / split
            audio_dir.mkdir(parents=True)
            manifest_rows: list[dict[str, str | int | float]] = []

            for utterance in selected[split]:
                source_signal = load_mono_wav(
                    utterance.audio_path,
                    microphone_array.sample_rate,
                )
                for azimuth_deg in azimuths:
                    sample_id = (
                        f"{utterance.utterance_id}_az{azimuth_deg:03d}"
                    )
                    signals = simulator.simulate(
                        target_source=SoundSource(
                            signal=source_signal,
                            azimuth_deg=float(azimuth_deg),
                            distance_m=distance_m,
                        )
                    )
                    pcm, peak_scale = _to_pcm16(
                        signals,
                        microphone_array.num_mics,
                    )
                    wavfile.write(
                        audio_dir / f"{sample_id}.wav",
                        microphone_array.sample_rate,
                        pcm,
                    )
                    manifest_rows.append(
                        {
                            "sample_id": sample_id,
                            "source_id": utterance.utterance_id,
                            "speaker_id": utterance.speaker_id,
                            "utterance_id": utterance.utterance_id,
                            "audio_path": (
                                output_relative_path
                                / "audio"
                                / split
                                / f"{sample_id}.wav"
                            ).as_posix(),
                            "azimuth_deg": azimuth_deg,
                            "distance_m": distance_m,
                            "snr_db": "",
                            "rt60_s": "",
                            "condition": "clean",
                            "sample_rate": microphone_array.sample_rate,
                            "num_channels": microphone_array.num_mics,
                            "split": split,
                            "source_split": utterance.source_split,
                            "global_peak_scale": peak_scale,
                        }
                    )

            manifest_dir = staging_dir / "manifests"
            manifest_dir.mkdir(exist_ok=True)
            with (manifest_dir / f"{split}.csv").open(
                "w",
                encoding="utf-8-sig",
                newline="",
            ) as manifest_file:
                writer = csv.DictWriter(
                    manifest_file,
                    fieldnames=_MANIFEST_COLUMNS,
                )
                writer.writeheader()
                writer.writerows(manifest_rows)
            sample_counts[split] = len(manifest_rows)

        generation_config = {
            "source_manifest": source_manifest.relative_to(
                project_root
            ).as_posix(),
            "array_config": array_config.relative_to(project_root).as_posix(),
            "seed": seed,
            "utterances_per_speaker": utterances_per_speaker,
            "azimuth_degrees": azimuths,
            "distance_m": distance_m,
            "condition": "clean",
            "sample_rate": microphone_array.sample_rate,
            "num_channels": microphone_array.num_mics,
            "room_size_m": list(room_size_m),
            "max_order": 0,
            "split_strategy": "inherit speaker-independent VIVOS split",
            "global_peak_normalization": "one gain shared by all mic channels",
        }
        with (staging_dir / "generation_config.json").open(
            "w",
            encoding="utf-8",
        ) as config_file:
            json.dump(generation_config, config_file, indent=2)
            config_file.write("\n")

        staging_dir.rename(output_dir)

    return sample_counts
