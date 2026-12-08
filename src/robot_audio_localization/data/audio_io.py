from math import gcd
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly


def load_mono_wav(path: str | Path, target_sample_rate: int) -> np.ndarray:
    """Đọc WAV, đổi về mono và resample mà không chuẩn hóa riêng từng kênh."""
    wav_path = Path(path)
    if not wav_path.is_file():
        raise FileNotFoundError(
            f"Không tìm thấy file WAV: {wav_path}. "
            "Hãy xem hướng dẫn trong thư mục datasets."
        )
    if target_sample_rate <= 0:
        raise ValueError("target_sample_rate phải lớn hơn 0")

    sample_rate, samples = wavfile.read(wav_path)
    if sample_rate <= 0:
        raise ValueError(f"Sample rate không hợp lệ trong file: {wav_path}")

    samples = np.asarray(samples)
    sample_kind = samples.dtype.kind
    if sample_kind in "iu":
        scale = float(2 ** (np.iinfo(samples.dtype).bits - 1))
        samples = samples.astype(np.float64)
        if sample_kind == "u":
            samples = (samples - scale) / scale
        else:
            samples = samples / scale
    elif sample_kind == "f":
        samples = samples.astype(np.float64)
    else:
        raise ValueError(f"Kiểu dữ liệu WAV không được hỗ trợ: {samples.dtype}")

    if samples.ndim == 2:
        if samples.shape[1] == 0:
            raise ValueError(f"File WAV không có kênh âm thanh: {wav_path}")
        samples = np.mean(samples, axis=1)
    elif samples.ndim != 1:
        raise ValueError(f"Chỉ hỗ trợ WAV mono hoặc stereo: {wav_path}")

    if samples.size == 0:
        raise ValueError(f"File WAV không có mẫu âm thanh: {wav_path}")

    if not np.all(np.isfinite(samples)):
        raise ValueError(f"File WAV có giá trị NaN hoặc vô cực: {wav_path}")

    if sample_rate != target_sample_rate:
        divisor = gcd(int(sample_rate), int(target_sample_rate))
        samples = resample_poly(
            samples,
            up=target_sample_rate // divisor,
            down=int(sample_rate) // divisor,
        )

    result = np.asarray(samples, dtype=np.float32)
    if result.size == 0 or not np.all(np.isfinite(result)):
        raise ValueError(f"Không thể chuyển đổi âm thanh trong file: {wav_path}")
    return result
