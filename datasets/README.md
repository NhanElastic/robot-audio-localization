# Datasets

This directory contains dataset configurations, manifests, and documentation for the speech-based Direction of Arrival (DOA) estimation research project.

Original audio datasets are stored locally and are not committed to this repository.

## 1. Dataset Overview

The project uses several data sources for acoustic simulation, model training, and evaluation.

| Dataset | Purpose | Status |
|---|---|---|
| VIVOS | Vietnamese speech source | Prepared |
| Environmental Noise | Background noise simulation | To be prepared |
| Synthetic Dataset | Clean 4-channel pilot; full noise/reverberation conditions pending | Pilot generated |
| LOCATA | Real-world multichannel evaluation | Planned |
| Self-recorded Robot Dataset | Real-world evaluation | Planned |

## 2. VIVOS Dataset

### 2.1. Information

- **Name:** VIVOS
- **Source:** [AILAB-VNUHCM/VIVOS](https://huggingface.co/datasets/AILAB-VNUHCM/vivos)
- **Content:** Vietnamese speech recordings and corresponding transcripts.
- **Audio format:** WAV.
- **Sampling rate:** 16,000 Hz.
- **Channels:** Mono.
- **Bit depth:** 16-bit PCM.
- **Usage:** Speech source for synthetic multichannel audio generation.

The original VIVOS recordings are mono. They are used as source signals and are spatialized through acoustic simulation to generate multichannel recordings.

### 2.2. License

VIVOS is distributed under the Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International License (CC BY-NC-SA 4.0), as indicated by its dataset documentation.

Before using or redistributing the dataset:

- Read the original VIVOS README.
- Review the license and `COPYING` file included with the downloaded dataset.
- Preserve the original attribution.
- Comply with the non-commercial and share-alike requirements.

Original dataset documentation and license files should remain unchanged.

### 2.3. Download

Clone the official Hugging Face dataset repository.

From the project root:

```powershell
git clone https://huggingface.co/datasets/AILAB-VNUHCM/vivos datasets/vivos
```

If the dataset has already been downloaded, do not clone it again.

Keep the original repository structure and files unchanged.

### 2.4. Expected Directory Structure

The relevant directory structure is:

```text
datasets/
└── vivos/
    ├── README.md
    ├── .gitattributes
    ├── vivos.py
    └── data/
        ├── vivos/
        │   ├── train/
        │   │   └── waves/
        │   │       ├── VIVOSSPK01/
        │   │       └── ...
        │   ├── test/
        │   │   └── waves/
        │   │       ├── VIVOSDEV01/
        │   │       └── ...
        │   └── COPYING
        ├── prompts-train.txt.gz
        └── prompts-test.txt.gz
```

The exact upstream repository contents may vary between versions.

### 2.5. Dataset Statistics

The current downloaded dataset contains:

| Split | Number of WAV files | Number of Speakers |
|---|---:|---:|
| Original training data | 11,660 | 46 |
| Original test data | 760 | 19 |
| Total | 12,420 | 65 |

The source audio has been checked for sample rate, channel count, and bit depth.

## 3. Manifest Generation

The project uses a manifest to index the original audio files and define speaker-independent data splits.

### 3.1. Generate the Manifest

From the project root:

```powershell
python scripts/build_vivos_manifest.py
```

Output:

```text
datasets/manifests/vivos_manifest.csv
```

The manifest stores references to the original WAV files rather than copying the audio.

### 3.2. Current Split Configuration

The current split is:

| Split | Number of Speakers | Number of Samples |
|---|---:|---:|
| Train | 37 | 9,198 |
| Validation | 9 | 2,462 |
| Test | 19 | 760 |
| Total | 65 | 12,420 |

Configuration:

- Random seed: 42.
- Split strategy: Speaker-independent.
- Validation speakers are selected from the original VIVOS training set.
- Original VIVOS test speakers are reserved for the test split.
- Synthetic variants must inherit the split of their source utterances.

This prevents recordings from the same speaker from leaking across training, validation, and test sets.

## 4. Audio Validation

Run the validation script:

```powershell
python scripts/validate_vivos_audio.py
```

The script checks:

- WAV file availability.
- Sample rate.
- Number of channels.
- Bit depth.

Expected source audio format:

| Property | Expected Value |
|---|---|
| Format | WAV |
| Sampling Rate | 16,000 Hz |
| Channels | 1 |
| Bit Depth | 16-bit PCM |

Validation should pass before using the source recordings in the simulation pipeline.

## 5. Synthetic Dataset Preparation

The clean pilot dataset has been generated from VIVOS using the acoustic simulator.

Generate the clean pilot dataset with:

```powershell
python scripts/generate_synthetic_dataset.py
```

By default this selects one utterance per speaker from each speaker-independent
VIVOS split, simulates azimuths from 0° to 350° at 10° intervals, and uses a
1.5 m source distance. Output is written to
`datasets/synthetic/pilot_v1/` with separate train, validation, and test
manifests. Existing output directories are never overwritten. The generation
configuration and a shared per-recording gain are recorded with the data.
The default output already exists in this workspace; choose another
`--output-dir` to generate a separate copy because existing outputs are not
overwritten.

The current manifest format can be loaded with `SyntheticDataset`. It reads each WAV lazily,
preserves the four microphone channels, and returns signals with shape `(4, n_samples)` as
`float32` values in the `[-1, 1]` PCM range:

```python
from robot_audio_localization.data.synthetic_dataset import SyntheticDataset

dataset = SyntheticDataset("datasets/synthetic/pilot_v1/manifests/train.csv")
sample = dataset[0]
print(sample.signals.shape, sample.azimuth_deg)
```

The loader checks the manifest labels and declared audio format, then validates the WAV
sample rate and channel count when each sample is read. It does not independently normalize
microphone channels.

### 5.1. Target Audio Format

The generated multichannel recordings must follow this format:

| Property | Value |
|---|---|
| Format | WAV |
| Sampling Rate | 16,000 Hz |
| Channels | 4 |
| Channel Order | MIC1, MIC2, MIC3, MIC4 |
| Bit Depth | 16-bit PCM |

The four channels represent the raw microphone signals from the ReSpeaker 4-Mic Array v2.0.

Inter-channel phase and time differences must be preserved. Individual microphone channels must not be independently normalized.

### 5.2. Experimental Conditions

The planned simulation conditions are:

1. Clean.
2. Background noise only.
3. Reverberation only.
4. Background noise and reverberation.

Candidate simulation parameters:

| Parameter | Candidate Values |
|---|---|
| Azimuth | 0–350°, 10° intervals |
| Distance | 1, 2, 3 meters |
| SNR | -5, 0, 5, 10, 15 dB |
| RT60 | 0.2, 0.4, 0.6, 0.8 seconds |

Microphone geometry is verified. The current pilot uses a direct-path clean condition (`max_order=0`). Reverberant data still requires acoustic simulator calibration; noise conditions also require a selected noise recording.

### 5.3. Pilot Directory Structure

```text
datasets/
└── synthetic/
    └── pilot_v1/
        ├── audio/
        │   ├── train/
        │   ├── val/
        │   └── test/
        ├── manifests/
        │   ├── train.csv
        │   ├── val.csv
        │   └── test.csv
        └── generation_config.json
```

Each generated recording should have metadata describing its source utterance, speaker, azimuth, distance, SNR, RT60, noise condition, and data split.

## 6. Microphone Array Configuration

The target microphone array is the ReSpeaker 4-Mic Array v2.0.

Its configuration is maintained in:

```text
datasets/configs/arrays.json
```

The dataset and simulation settings are maintained in:

```text
datasets/configs/dataset_config.json
```

The physical microphone coordinates, acoustic port offsets, and channel-to-position mapping are verified in `datasets/configs/arrays.json`. Re-verify them if the hardware, firmware, or coordinate convention changes.

Official documentation:

- [ReSpeaker Mic Array v2.0 Wiki](https://wiki.seeedstudio.com/ReSpeaker_Mic_Array_v2.0/)

## 7. Data Management Rules

To preserve data integrity and comply with dataset licensing:

- Keep original VIVOS audio files unchanged.
- Do not commit original audio files to the project repository.
- Do not commit the nested Hugging Face `.git` directory.
- Keep original dataset documentation and license files.
- Store generated synthetic audio separately from original recordings.
- Do not mix source datasets without recording their provenance.
- Preserve speaker-independent splits across all synthetic variants.
- Review dataset license conditions before distributing derived data.

The `datasets/vivos/` directory is intentionally excluded from the main project repository. Each contributor must obtain the dataset from its official source.

## 8. Directory Structure

The tracked dataset-related files are organized as follows:

```text
datasets/
├── README.md
├── configs/
│   ├── arrays.json
│   └── dataset_config.json
├── manifests/
│   └── vivos_manifest.csv
├── speech/
│   └── README.md
└── noise/
    └── README.md
```

Original datasets and generated audio are maintained locally or in designated external storage.

