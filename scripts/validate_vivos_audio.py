
import csv
import random
import wave
from collections import Counter
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = PROJECT_ROOT / "datasets/manifests/vivos_manifest.csv"

SAMPLE_SIZE = 100
SEED = 42


def main():
    with MANIFEST_PATH.open(
        "r", encoding="utf-8-sig", newline=""
    ) as f:
        rows = list(csv.DictReader(f))

    rng = random.Random(SEED)

    by_split = {}
    for split in ("train", "val", "test"):
        split_rows = [r for r in rows if r["split"] == split]
        by_split[split] = rng.sample(
            split_rows,
            min(SAMPLE_SIZE, len(split_rows))
        )

    format_counts = Counter()
    errors = []

    for split, samples in by_split.items():
        for row in samples:
            path = PROJECT_ROOT / row["audio_path"]

            try:
                with wave.open(str(path), "rb") as wav:
                    info = (
                        wav.getframerate(),
                        wav.getnchannels(),
                        wav.getsampwidth() * 8,
                        wav.getnframes(),
                        wav.getcomptype(),
                    )

                format_counts[(split, *info[:3])] += 1

                if info[0] != 16000:
                    errors.append((path, f"Sample rate: {info[0]}"))

                if info[1] != 1:
                    errors.append((path, f"Channels: {info[1]}"))

                if info[2] != 16:
                    errors.append((path, f"Bit depth: {info[2]}"))

                if info[3] <= 0:
                    errors.append((path, "Empty audio"))

                if info[4] != "NONE":
                    errors.append((path, f"Compression: {info[4]}"))

            except Exception as exc:
                errors.append((path, str(exc)))

    print(f"Manifest samples: {len(rows)}")
    print(f"Files checked: {sum(map(len, by_split.values()))}")

    print("\nAudio format summary:")
    for key, count in sorted(format_counts.items()):
        split, sr, channels, bits = key
        print(
            f"{split:5s} | {count:3d} files | "
            f"{sr} Hz | {channels} channel(s) | {bits}-bit"
        )

    print(f"\nErrors: {len(errors)}")
    for path, message in errors[:20]:
        print(f"[ERROR] {path}: {message}")

    if errors:
        raise SystemExit("Audio validation FAILED.")

    print("\nAudio validation PASSED.")


if __name__ == "__main__":
    main()
