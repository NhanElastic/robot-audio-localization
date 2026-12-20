from pathlib import Path

import numpy as np
import pyroomacoustics as pra

from robot_audio_localization.geometry.microphone_array import MicrophoneArray
from robot_audio_localization.data.audio import AudioData
from robot_audio_localization.data.audio_io import load_mono_wav
from robot_audio_localization.simulation.doa_simulator import DOASimulator
from robot_audio_localization.simulation.source import SoundSource
from robot_audio_localization.baselines.srp_phat.estimator import (
    SRPPHATDOAEstimator,
)
from experiments.phase1_baseline.visual import plot_doa_2d

project_root = Path(__file__).resolve().parents[2]
speech_file = project_root / "datasets" / "speech" / "1111.wav"
noise_file = project_root / "datasets" / "noise" / "noise1111.wav"

# Tọa độ mic ví dụ để thử nghiệm; chưa phải số đo đã xác minh của ReSpeaker.
mic_positions = np.array([
    [0.035, 0.0, -0.035, 0.0],
    [0.0, 0.035, 0.0, -0.035],
    [0.0, 0.0, 0.0, 0.0],
], dtype=np.float32)

microphone_array = MicrophoneArray(
    positions=mic_positions,
    channel_names=("M0", "M1", "M2", "M3"),
    sample_rate=16000,
)

# Các giá trị là kịch bản thử ban đầu, không thay cho phép đo phòng CLB.
room_size_m = (6.0, 4.5, 3.0)
room_rt60_s = 0.4
room_energy_absorption, room_max_order = pra.inverse_sabine(
    room_rt60_s,
    room_size_m,
)
# Keep inverse_sabine for RT60 calculation, but override simulation settings.
room_energy_absorption = 0.279
room_max_order = 54
simulator = DOASimulator(
    microphone_array=microphone_array,
    room_size=room_size_m,
    max_order=room_max_order,
    energy_absorption=room_energy_absorption,
)

estimator = SRPPHATDOAEstimator(
    microphone_array=microphone_array,
    freq_range_hz=(300.0, 2500.0),
)

# Đọc giọng nói của bạn và một đoạn nhiễu môi trường từ DEMAND.
# File speech là mono; loader tự downmix stereo và resample về 16 kHz.
sample_rate = microphone_array.sample_rate
source_signal = load_mono_wav(speech_file, sample_rate)
interference_signal = load_mono_wav(noise_file, sample_rate)
if interference_signal.size < source_signal.size:
    raise ValueError(
        "File nhiễu phải dài ít nhất bằng file speech. "
        "Hãy chọn một đoạn DEMAND dài hơn hoặc cắt ngắn file speech."
    )
interference_signal = interference_signal[:source_signal.size]

# Nguồn cần tìm và nguồn nhiễu có vị trí riêng; góc dùng đơn vị độ.
source_azimuth_deg = 60.0
interference_azimuth_deg = 150.0
target_distance_m = 1.5
interference_distance_m = 2.0
target_snr_db = 10

# Đoạn nhiễu DEMAND được mô hình hóa như một nguồn gây nhiễu có hướng.
# Đây chưa phải mô hình trường âm phân tán của cả căn phòng.
signals = simulator.simulate(
    target_source=SoundSource(
        signal=source_signal,
        azimuth_deg=source_azimuth_deg,
        distance_m=target_distance_m,
    ),
    interference_sources=[
        SoundSource(
            signal=interference_signal,
            azimuth_deg=interference_azimuth_deg,
            distance_m=interference_distance_m,
        ),
    ],
    snr_db=target_snr_db,
)

# Đóng gói các kênh mô phỏng theo định dạng chung mà estimator yêu cầu.
audio = AudioData(
    signals=signals,
    sample_rate=microphone_array.sample_rate,
    channel_names=microphone_array.channel_names,
)

# Ước lượng hướng đến từ âm thanh 4 kênh vừa mô phỏng.
result = estimator.estimate(audio)

print("Target azimuth:", source_azimuth_deg, "degrees")
print("Target distance:", target_distance_m, "m")
print("Interference azimuth:", interference_azimuth_deg, "degrees")
print("Interference distance:", interference_distance_m, "m")
print("Target SNR:", target_snr_db, "dB")
print("Room dimensions:", room_size_m, "m")
print("Target RT60:", room_rt60_s, "s")
print("Wall energy absorption:", room_energy_absorption)
print("Max reflection order:", room_max_order)
print("Estimated azimuth:", result.azimuth_deg, "degrees")
print("Algorithm:", result.algorithm)
print("Runtime:", result.runtime_ms, "ms")

# So sánh hướng đã đặt với hướng estimator tìm được trên biểu đồ 2D.
plot_doa_2d(
    mic_positions=microphone_array.positions,
    results=[
        (source_azimuth_deg, result.azimuth_deg),
    ],
)