import csv
import math
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar

import numpy as np
from scipy.io import wavfile


@dataclass(frozen=True)
class SyntheticSample:
    """One multichannel synthetic recording and its DOA label."""

    sample_id: str
    signals: np.ndarray
    azimuth_deg: float
    metadata: dict[str, str | None]


class SyntheticDataset:
    """Read four-channel WAV samples indexed by a synthetic dataset manifest."""

    _REQUIRED_COLUMNS: ClassVar[frozenset[str]] = frozenset(
        {"sample_id", "audio_path", "azimuth_deg"}
    )

    def __init__(
        self,
        manifest_path: str | Path,
        project_root: str | Path | None = None,
        sample_rate: int = 16000,
        num_channels: int = 4,
    ) -> None:
        self.manifest_path = Path(manifest_path)
        if not self.manifest_path.is_file():
            raise FileNotFoundError(
                f"Synthetic dataset manifest not found: {self.manifest_path}"
            )
        if sample_rate <= 0:
            raise ValueError("sample_rate must be positive")
        if num_channels <= 0:
            raise ValueError("num_channels must be positive")

        self.project_root = (
            Path(project_root)
            if project_root is not None
            else Path(__file__).resolve().parents[3]
        )
        self.sample_rate = sample_rate
        self.num_channels = num_channels
        self._rows = self._read_manifest()

    def __len__(self) -> int:
        return len(self._rows)

    def __getitem__(self, index: int) -> SyntheticSample:
        row = self._rows[index]
        sample_id = row["sample_id"].strip()
        audio_path = Path(row["audio_path"].strip())
        if not audio_path.is_absolute():
            audio_path = self.project_root / audio_path

        sample_rate, samples = wavfile.read(audio_path)
        if sample_rate != self.sample_rate:
            raise ValueError(
                f"Sample {sample_id} has sample rate {sample_rate}; "
                f"expected {self.sample_rate}"
            )

        samples = np.asarray(samples)
        if samples.ndim != 2 or samples.shape[1] != self.num_channels:
            raise ValueError(
                f"Sample {sample_id} must have {self.num_channels} channels; "
                f"got shape {samples.shape}"
            )
        if samples.shape[0] == 0:
            raise ValueError(f"Sample {sample_id} contains no audio samples")
        sample_kind = samples.dtype.kind
        if sample_kind in "iu":
            scale = float(2 ** (np.iinfo(samples.dtype).bits - 1))
            samples = samples.astype(np.float64)
            if sample_kind == "u":
                samples = (samples - scale) / scale
            else:
                samples = samples / scale
        elif samples.dtype.kind == "f":
            samples = samples.astype(np.float64)
        else:
            raise ValueError(
                f"Sample {sample_id} has unsupported WAV dtype {samples.dtype}"
            )

        if not np.all(np.isfinite(samples)):
            raise ValueError(f"Sample {sample_id} contains non-finite audio")

        signals = np.ascontiguousarray(samples.T, dtype=np.float32)
        if not np.all(np.isfinite(signals)):
            raise ValueError(
                f"Sample {sample_id} cannot be represented as finite float32"
            )

        azimuth_deg = float(row["azimuth_deg"])
        return SyntheticSample(
            sample_id=sample_id,
            signals=signals,
            azimuth_deg=azimuth_deg,
            metadata=dict(row),
        )

    def _read_manifest(self) -> list[dict[str, str | None]]:
        with self.manifest_path.open(
            "r",
            encoding="utf-8-sig",
            newline="",
        ) as manifest_file:
            reader = csv.DictReader(manifest_file)
            fieldnames = reader.fieldnames
            if fieldnames is None:
                raise ValueError("Synthetic dataset manifest is empty")
            if len(fieldnames) != len(set(fieldnames)):
                raise ValueError("Synthetic dataset manifest has duplicate columns")

            missing_columns = self._REQUIRED_COLUMNS.difference(fieldnames)
            if missing_columns:
                missing = ", ".join(sorted(missing_columns))
                raise ValueError(
                    f"Synthetic dataset manifest is missing columns: {missing}"
                )

            rows: list[dict[str, str | None]] = []
            seen_sample_ids: set[str] = set()
            for row_number, row in enumerate(reader, start=2):
                if None in row:
                    raise ValueError(
                        f"Manifest row {row_number} has more values than columns"
                    )

                sample_id = (row.get("sample_id") or "").strip()
                audio_path = (row.get("audio_path") or "").strip()
                raw_azimuth = (row.get("azimuth_deg") or "").strip()
                if not sample_id or not audio_path or not raw_azimuth:
                    raise ValueError(
                        f"Manifest row {row_number} must include sample_id, "
                        "audio_path, and azimuth_deg"
                    )
                if sample_id in seen_sample_ids:
                    raise ValueError(
                        f"Duplicate sample_id {sample_id!r} "
                        f"in manifest row {row_number}"
                    )
                seen_sample_ids.add(sample_id)

                try:
                    azimuth_deg = float(raw_azimuth)
                except ValueError as error:
                    raise ValueError(
                        f"Invalid azimuth_deg in manifest row {row_number}: "
                        f"{raw_azimuth!r}"
                    ) from error
                if not math.isfinite(azimuth_deg) or not 0 <= azimuth_deg <= 360:
                    raise ValueError(
                        f"azimuth_deg in manifest row {row_number} "
                        "must be finite and between 0 and 360"
                    )

                self._validate_declared_audio_format(row, row_number)
                rows.append(row)

        if not rows:
            raise ValueError("Synthetic dataset manifest contains no samples")
        return rows

    def _validate_declared_audio_format(
        self,
        row: dict[str, str | None],
        row_number: int,
    ) -> None:
        for column, expected in (
            ("sample_rate", self.sample_rate),
            ("num_channels", self.num_channels),
        ):
            value = row.get(column)
            if value is None or not value.strip():
                continue
            try:
                declared = int(value)
            except ValueError as error:
                raise ValueError(
                    f"Invalid {column} in manifest row {row_number}: {value!r}"
                ) from error
            if declared != expected:
                raise ValueError(
                    f"Manifest row {row_number} declares {column}={declared}; "
                    f"expected {expected}"
                )
