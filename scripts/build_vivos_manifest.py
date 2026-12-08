
import csv
import gzip
import random
from collections import Counter
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
VIVOS_ROOT = PROJECT_ROOT / "datasets" / "vivos" / "data"

OUTPUT_PATH = (
    PROJECT_ROOT / "datasets" / "manifests" / "vivos_manifest.csv"
)

SEED = 42
VAL_SPEAKER_COUNT = 9


def load_transcripts(path: Path) -> dict:
    transcripts = {}

    with gzip.open(path, "rt", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            line = line.strip()

            if not line:
                continue

            parts = line.split(maxsplit=1)

            if len(parts) != 2:
                raise ValueError(
                    f"Invalid transcript at {path}:{line_number}"
                )

            utterance_id, transcript = parts

            if utterance_id in transcripts:
                raise ValueError(
                    f"Duplicate utterance ID: {utterance_id}"
                )

            transcripts[utterance_id] = transcript

    return transcripts


def collect_audio(split_name: str) -> dict:
    audio_root = VIVOS_ROOT / "vivos" / split_name / "waves"
    audio_files = {}

    for wav_path in audio_root.rglob("*.wav"):
        utterance_id = wav_path.stem

        if utterance_id in audio_files:
            raise ValueError(
                f"Duplicate audio ID: {utterance_id}"
            )

        audio_files[utterance_id] = wav_path

    return audio_files


def main():
    train_transcripts = load_transcripts(
        VIVOS_ROOT / "prompts-train.txt.gz"
    )

    test_transcripts = load_transcripts(
        VIVOS_ROOT / "prompts-test.txt.gz"
    )

    train_audio = collect_audio("train")
    test_audio = collect_audio("test")

    # Verify transcript/audio correspondence.
    for name, audio, transcripts in [
        ("train", train_audio, train_transcripts),
        ("test", test_audio, test_transcripts),
    ]:
        missing_transcripts = set(audio) - set(transcripts)
        missing_audio = set(transcripts) - set(audio)

        if missing_transcripts or missing_audio:
            raise ValueError(
                f"{name} mismatch: "
                f"{len(missing_transcripts)} audio without transcript, "
                f"{len(missing_audio)} transcript without audio"
            )

    # Split by speaker, not by utterance.
    speakers = sorted({
        wav_path.parent.name
        for wav_path in train_audio.values()
    })

    if len(speakers) <= VAL_SPEAKER_COUNT:
        raise ValueError("Not enough speakers for train/val split")

    rng = random.Random(SEED)
    val_speakers = set(
        rng.sample(speakers, VAL_SPEAKER_COUNT)
    )

    rows = []

    def add_rows(audio_files, transcripts, source_split):
        for utterance_id, wav_path in sorted(audio_files.items()):
            speaker_id = wav_path.parent.name

            if source_split == "test":
                dataset_split = "test"
            elif speaker_id in val_speakers:
                dataset_split = "val"
            else:
                dataset_split = "train"

            relative_path = wav_path.relative_to(
                PROJECT_ROOT
            ).as_posix()

            rows.append({
                "sample_id": utterance_id,
                "audio_path": relative_path,
                "dataset_source": "vivos",
                "source_split": source_split,
                "split": dataset_split,
                "speaker_id": speaker_id,
                "utterance_id": utterance_id,
                "transcript": transcripts[utterance_id],
            })

    add_rows(train_audio, train_transcripts, "train")
    add_rows(test_audio, test_transcripts, "test")

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = [
        "sample_id",
        "audio_path",
        "dataset_source",
        "source_split",
        "split",
        "speaker_id",
        "utterance_id",
        "transcript",
    ]

    with OUTPUT_PATH.open(
        "w", newline="", encoding="utf-8-sig"
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames
        )
        writer.writeheader()
        writer.writerows(rows)

    # Report.
    split_counts = Counter(row["split"] for row in rows)
    speaker_counts = {
        split: len({
            row["speaker_id"]
            for row in rows
            if row["split"] == split
        })
        for split in ("train", "val", "test")
    }

    print("VIVOS manifest created.")
    print(f"Output: {OUTPUT_PATH}")
    print(f"Total samples: {len(rows)}")

    print("\nSplit summary:")
    for split in ("train", "val", "test"):
        print(
            f"{split:5s}: "
            f"{split_counts[split]:5d} WAV, "
            f"{speaker_counts[split]:2d} speakers"
        )

    print("\nValidation speakers:")
    for speaker in sorted(val_speakers):
        print(f"  {speaker}")


if __name__ == "__main__":
    main()
