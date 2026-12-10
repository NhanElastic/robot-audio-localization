import csv

import numpy as np
import pytest
from scipy.io import wavfile

from robot_audio_localization.data.synthetic_dataset import SyntheticDataset


def _write_dataset(
    tmp_path,
    samples: np.ndarray,
    sample_rate: int = 16000,
    azimuth_deg: str = "35",
    manifest_sample_rate: int | None = None,
    manifest_num_channels: int | None = None,
) -> SyntheticDataset:
    relative_audio_path = (
        "datasets/synthetic/audio/train/sample.wav"
    )
    audio_path = tmp_path / relative_audio_path
    audio_path.parent.mkdir(parents=True)
    wavfile.write(audio_path, sample_rate, samples)

    manifest_path = tmp_path / "manifest.csv"
    with manifest_path.open("w", encoding="utf-8", newline="") as manifest_file:
        writer = csv.DictWriter(
            manifest_file,
            fieldnames=[
                "sample_id",
                "audio_path",
                "azimuth_deg",
                "sample_rate",
                "num_channels",
            ],
        )
        writer.writeheader()
        writer.writerow(
            {
                "sample_id": "sample",
                "audio_path": relative_audio_path,
                "azimuth_deg": azimuth_deg,
                "sample_rate": str(
                    sample_rate
                    if manifest_sample_rate is None
                    else manifest_sample_rate
                ),
                "num_channels": str(
                    samples.shape[1]
                    if manifest_num_channels is None
                    else manifest_num_channels
                ),
            }
        )

    return SyntheticDataset(manifest_path, project_root=tmp_path)


def test_synthetic_dataset_loads_four_channels_without_channel_normalization(
    tmp_path,
):
    pcm = np.array(
        [
            [16384, -8192, 4096, -2048],
            [8192, -4096, 2048, -1024],
        ],
        dtype=np.int16,
    )
    dataset = _write_dataset(tmp_path, pcm)

    sample = dataset[0]

    assert len(dataset) == 1
    assert sample.sample_id == "sample"
    assert sample.azimuth_deg == 35.0
    assert sample.signals.shape == (4, 2)
    assert sample.signals.dtype == np.float32
    np.testing.assert_allclose(sample.signals, pcm.T / 32768.0)
    assert sample.metadata["sample_rate"] == "16000"


def test_synthetic_dataset_rejects_audio_with_wrong_channel_count(tmp_path):
    dataset = _write_dataset(
        tmp_path,
        np.zeros((8, 2), dtype=np.int16),
        manifest_num_channels=4,
    )

    with pytest.raises(ValueError, match="must have 4 channels"):
        dataset[0]


def test_synthetic_dataset_rejects_audio_with_wrong_sample_rate(tmp_path):
    dataset = _write_dataset(
        tmp_path,
        np.zeros((8, 4), dtype=np.int16),
        sample_rate=8000,
        manifest_sample_rate=16000,
    )

    with pytest.raises(ValueError, match="sample rate 8000"):
        dataset[0]


@pytest.mark.parametrize("azimuth_deg", ["nan", "-1", "361", "not-an-angle"])
def test_synthetic_dataset_rejects_invalid_azimuth(tmp_path, azimuth_deg):
    manifest_path = tmp_path / "manifest.csv"
    manifest_path.write_text(
        "sample_id,audio_path,azimuth_deg\n"
        f"sample,datasets/synthetic/audio/train/sample.wav,{azimuth_deg}\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="azimuth_deg"):
        SyntheticDataset(manifest_path, project_root=tmp_path)


def test_synthetic_dataset_rejects_missing_audio_file(tmp_path):
    manifest_path = tmp_path / "manifest.csv"
    manifest_path.write_text(
        "sample_id,audio_path,azimuth_deg\n"
        "sample,datasets/synthetic/audio/train/missing.wav,35\n",
        encoding="utf-8",
    )
    dataset = SyntheticDataset(manifest_path, project_root=tmp_path)

    with pytest.raises(FileNotFoundError):
        dataset[0]
