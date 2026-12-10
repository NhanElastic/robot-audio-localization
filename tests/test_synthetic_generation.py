import csv
from pathlib import Path

import numpy as np
import pytest
from scipy.io import wavfile

from robot_audio_localization.data import synthetic_generation


class _FakeMicrophoneArray:
    num_mics = 4
    sample_rate = 16000


class _FakeSimulator:
    def __init__(self, microphone_array, **kwargs):
        self.microphone_array = microphone_array

    def simulate(self, target_source):
        return np.tile(target_source.signal, (4, 1))


def _write_source_manifest(project_root: Path) -> Path:
    source_dir = project_root / "source_audio"
    source_dir.mkdir()
    rows = []
    for split, speaker_id, utterance_id in (
        ("train", "SPK_TRAIN", "SPK_TRAIN_01"),
        ("train", "SPK_TRAIN", "SPK_TRAIN_02"),
        ("val", "SPK_VAL", "SPK_VAL_01"),
        ("test", "SPK_TEST", "SPK_TEST_01"),
    ):
        audio_path = source_dir / f"{utterance_id}.wav"
        wavfile.write(
            audio_path,
            16000,
            np.full(64, 4096, dtype=np.int16),
        )
        rows.append(
            {
                "audio_path": audio_path.relative_to(project_root).as_posix(),
                "split": split,
                "speaker_id": speaker_id,
                "utterance_id": utterance_id,
                "source_split": split,
            }
        )

    manifest_path = project_root / "vivos_manifest.csv"
    with manifest_path.open("w", encoding="utf-8", newline="") as manifest_file:
        writer = csv.DictWriter(
            manifest_file,
            fieldnames=[
                "audio_path",
                "split",
                "speaker_id",
                "utterance_id",
                "source_split",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)
    return manifest_path


def test_generate_synthetic_dataset_preserves_splits_and_writes_metadata(
    tmp_path,
    monkeypatch,
):
    source_manifest = _write_source_manifest(tmp_path)
    array_config = tmp_path / "arrays.json"
    array_config.write_text("{}", encoding="utf-8")
    monkeypatch.setattr(
        synthetic_generation,
        "load_microphone_array",
        lambda *args, **kwargs: _FakeMicrophoneArray(),
    )
    monkeypatch.setattr(
        synthetic_generation,
        "DOASimulator",
        _FakeSimulator,
    )
    output_dir = tmp_path / "datasets" / "synthetic" / "pilot_v1"

    counts = synthetic_generation.generate_synthetic_dataset(
        source_manifest=source_manifest,
        array_config=array_config,
        output_dir=output_dir,
        project_root=tmp_path,
        azimuth_step_deg=180,
    )

    assert counts == {"train": 2, "val": 2, "test": 2}
    for split in ("train", "val", "test"):
        manifest_path = output_dir / "manifests" / f"{split}.csv"
        with manifest_path.open(encoding="utf-8-sig", newline="") as manifest_file:
            rows = list(csv.DictReader(manifest_file))
        assert len(rows) == 2
        assert {row["split"] for row in rows} == {split}
        assert {row["condition"] for row in rows} == {"clean"}
        sample_rate, samples = wavfile.read(
            tmp_path / rows[0]["audio_path"]
        )
        assert sample_rate == 16000
        assert samples.ndim == 2
        assert samples.shape[1] == 4

    assert (output_dir / "generation_config.json").is_file()


def test_generation_rejects_speaker_leakage_across_splits(
    tmp_path,
    monkeypatch,
):
    source_manifest = _write_source_manifest(tmp_path)
    with source_manifest.open("a", encoding="utf-8", newline="") as manifest_file:
        writer = csv.DictWriter(
            manifest_file,
            fieldnames=[
                "audio_path",
                "split",
                "speaker_id",
                "utterance_id",
                "source_split",
            ],
        )
        writer.writerow(
            {
                "audio_path": "source_audio/SPK_TRAIN_01.wav",
                "split": "val",
                "speaker_id": "SPK_TRAIN",
                "utterance_id": "LEAKED_UTTERANCE",
                "source_split": "train",
            }
        )
    monkeypatch.setattr(
        synthetic_generation,
        "load_microphone_array",
        lambda *args, **kwargs: _FakeMicrophoneArray(),
    )

    with pytest.raises(ValueError, match="appears in both"):
        synthetic_generation.generate_synthetic_dataset(
            source_manifest=source_manifest,
            array_config=tmp_path / "arrays.json",
            output_dir=tmp_path / "out",
            project_root=tmp_path,
        )


def test_generation_refuses_to_overwrite_existing_output(tmp_path):
    output_dir = tmp_path / "existing"
    output_dir.mkdir()

    with pytest.raises(FileExistsError, match="already exists"):
        synthetic_generation.generate_synthetic_dataset(
            source_manifest=tmp_path / "missing.csv",
            array_config=tmp_path / "arrays.json",
            output_dir=output_dir,
            project_root=tmp_path,
        )
