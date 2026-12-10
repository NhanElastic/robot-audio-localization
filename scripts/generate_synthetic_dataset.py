import argparse
from pathlib import Path

from robot_audio_localization.data.synthetic_generation import (
    generate_synthetic_dataset,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate a speaker-independent clean DOA pilot dataset."
    )
    parser.add_argument(
        "--source-manifest",
        type=Path,
        default=Path("datasets/manifests/vivos_manifest.csv"),
    )
    parser.add_argument(
        "--array-config",
        type=Path,
        default=Path("datasets/configs/arrays.json"),
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("datasets/synthetic/pilot_v1"),
    )
    parser.add_argument("--utterances-per-speaker", type=int, default=1)
    parser.add_argument("--azimuth-step-deg", type=int, default=10)
    parser.add_argument("--distance-m", type=float, default=1.5)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    counts = generate_synthetic_dataset(
        source_manifest=args.source_manifest,
        array_config=args.array_config,
        output_dir=args.output_dir,
        project_root=PROJECT_ROOT,
        utterances_per_speaker=args.utterances_per_speaker,
        azimuth_step_deg=args.azimuth_step_deg,
        distance_m=args.distance_m,
        seed=args.seed,
    )
    print(f"Generated dataset: {PROJECT_ROOT / args.output_dir}")
    for split, count in counts.items():
        print(f"{split}: {count} samples")
    print(f"Total: {sum(counts.values())} samples")


if __name__ == "__main__":
    main()
