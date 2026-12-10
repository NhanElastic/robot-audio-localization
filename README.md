# Robust Direction of Arrival Estimation for Speech in Noisy and Reverberant Environments

A research project on robust Direction of Arrival (DOA) estimation for a single speech source using a hybrid **GCC-PHAT and Neural Network** approach.

## 1. Overview

Direction of Arrival (DOA) estimation aims to determine the direction from which a sound source arrives at a microphone array.

In practical environments, background noise and room reverberation can significantly degrade the accuracy of conventional DOA estimation methods.

This project investigates a hybrid approach that combines Generalized Cross-Correlation with Phase Transform (GCC-PHAT) and a lightweight Neural Network to improve speech source azimuth estimation under noisy and reverberant conditions.

### Research Objective

- Estimate the azimuth of a single speech source.
- Improve robustness against environmental noise and room reverberation.
- Compare the proposed approach with conventional signal-processing methods.
- Evaluate performance under controlled simulation and real-world recording conditions.

**Research scope:** Single speech source with environmental/background noise. Multi-speaker target selection and keyword spotting are outside the current scope.

## 2. Proposed Approach

The proposed method follows a hybrid signal-processing and deep-learning architecture.

```text
Multichannel Audio
       |
       v
Audio Preprocessing
       |
       v
GCC-PHAT Feature Extraction
       |
       v
Neural Network (CNN)
       |
       v
Azimuth Estimation
       |
       v
Predicted Direction (0-360 degrees)
```

### Main Components

| Component | Description |
|---|---|
| Microphone Array | ReSpeaker 4-Mic Array v2.0 |
| Audio Input | 4-channel WAV |
| Sampling Rate | 16 kHz |
| Feature Extraction | GCC-PHAT |
| Learning Model | Lightweight CNN |
| Prediction | Source azimuth (0–360°) |

The Neural Network is initially trained from scratch using simulated multichannel speech recordings. Fine-tuning pretrained models is not part of the initial approach.

## 3. Baseline Methods

The project includes conventional DOA estimation methods for comparison:

- GCC-PHAT
- MUSIC
- NormMUSIC
- SRP-PHAT

These methods provide reference performance against which the proposed hybrid approach will be evaluated.

## 4. Datasets

The research uses multiple data sources for training, validation, and evaluation.

| Dataset | Purpose | Status |
|---|---|---|
| VIVOS | Vietnamese speech source for acoustic simulation | Prepared |
| Synthetic Dataset | Multichannel speech under controlled acoustic conditions | In preparation |
| Environmental Noise | Background noise for simulation | To be prepared |
| LOCATA | Real-world multichannel evaluation | Planned |
| Self-recorded Robot Dataset | Real-world evaluation using the target microphone array | Planned |

Original datasets are stored locally and are not committed to this repository.

For download instructions, dataset licenses, directory structure, and preprocessing procedures, see [datasets/README.md](datasets/README.md).

## 5. Experimental Conditions

The evaluation focuses on four acoustic conditions:

1. Clean environment.
2. Background noise only.
3. Reverberation only.
4. Background noise and reverberation.

Initial simulation parameters include:

| Parameter | Candidate Values |
|---|---|
| SNR | -5, 0, 5, 10, 15 dB |
| RT60 | 0.2, 0.4, 0.6, 0.8 seconds |
| Source distance | 1–3 meters |
| Azimuth | 0–350°, with 10° intervals |

These are candidate experimental settings and may be adjusted after simulator calibration and microphone geometry verification.

## 6. Evaluation Metrics

The methods will be evaluated using:

- Mean Absolute Error (MAE).
- Root Mean Square Error (RMSE).
- Accuracy within 5 degrees.
- Accuracy within 10 degrees.
- Failure rate.
- Runtime.

Angular errors must account for the circular nature of azimuth values.

## 7. Microphone Array

The target hardware is the **ReSpeaker 4-Mic Array v2.0** by Seeed Studio.

Key configuration:

| Property | Value |
|---|---|
| Microphones | 4 digital MEMS microphones |
| Microphone Model | ST MP34DT01TR-M |
| Audio Sampling Rate | 16 kHz |
| Target Input Channels | 4 raw microphone channels |
| Firmware | 6-channel firmware |

For DOA estimation, the four raw microphone channels must be extracted from the device output. Processed audio and playback channels must not be treated as individual microphone signals.

The physical microphone coordinates, acoustic port offsets, and channel-to-position mapping are verified in `datasets/configs/arrays.json`. Re-verify them if the hardware, firmware, or coordinate convention changes.

Official hardware documentation:

- [ReSpeaker Mic Array v2.0 Wiki](https://wiki.seeedstudio.com/ReSpeaker_Mic_Array_v2.0/)

## 8. Repository Structure

```text
robot-audio-localization/
├── datasets/
│   ├── README.md
│   ├── configs/
│   │   ├── arrays.json
│   │   └── dataset_config.json
│   ├── manifests/
│   │   └── vivos_manifest.csv
│   ├── speech/
│   └── noise/
├── scripts/
│   ├── build_vivos_manifest.py
│   └── validate_vivos_audio.py
├── src/
│   └── robot_audio_localization/
│       ├── baselines/
│       ├── data/
│       ├── evaluation/
│       ├── geometry/
│       └── simulation/
└── README.md
```

Original datasets, generated audio, model checkpoints, and other large artifacts are maintained separately from the Git repository.

## 9. Dataset Preparation

After downloading VIVOS, prepare the manifest:

```powershell
python scripts/build_vivos_manifest.py
```

Validate the source audio:

```powershell
python scripts/validate_vivos_audio.py
```

For detailed instructions, see [datasets/README.md](datasets/README.md).

## 10. Research Workflow

The planned research workflow is:

1. Prepare speech and environmental noise datasets.
2. Verify the microphone array geometry and channel mapping.
3. Calibrate and validate the acoustic simulator.
4. Generate synthetic multichannel training and evaluation data.
5. Implement and benchmark conventional DOA baselines.
6. Extract GCC-PHAT features.
7. Train the proposed lightweight CNN.
8. Compare the hybrid method against conventional baselines.
9. Evaluate robustness using real microphone recordings.

## 11. References and Resources

- [ReSpeaker Mic Array v2.0 Documentation](https://wiki.seeedstudio.com/ReSpeaker_Mic_Array_v2.0/)
- [VIVOS Dataset](https://huggingface.co/datasets/AILAB-VNUHCM/vivos)
- [Pyroomacoustics](https://pyroomacoustics.readthedocs.io/)

## 12. License and Dataset Attribution

The licensing of the source datasets is independent of the license of this project.

Users must review the original dataset licenses and comply with their attribution, non-commercial, and redistribution requirements before using or sharing the data.

