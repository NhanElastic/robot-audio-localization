import numpy as np
import pytest
from scipy.io import wavfile

from robot_audio_localization.data.audio_io import load_mono_wav


def test_load_mono_wav_downmixes_stereo_pcm(tmp_path):
    wav_path = tmp_path / "stereo.wav"
    stereo_samples = np.array(
        [[16384, -8192], [-16384, 8192]],
        dtype=np.int16,
    )
    wavfile.write(wav_path, 16000, stereo_samples)

    signal = load_mono_wav(wav_path, target_sample_rate=16000)

    np.testing.assert_allclose(signal, [0.125, -0.125])
    assert signal.dtype == np.float32


def test_load_mono_wav_resamples_to_requested_rate(tmp_path):
    wav_path = tmp_path / "mono.wav"
    wavfile.write(wav_path, 8000, np.ones(80, dtype=np.int16))

    signal = load_mono_wav(wav_path, target_sample_rate=16000)

    assert signal.shape == (160,)
    assert np.all(np.isfinite(signal))


def test_load_mono_wav_centers_unsigned_pcm(tmp_path):
    wav_path = tmp_path / "unsigned.wav"
    wavfile.write(wav_path, 16000, np.array([0, 128, 255], dtype=np.uint8))

    signal = load_mono_wav(wav_path, target_sample_rate=16000)

    np.testing.assert_allclose(signal, [-1.0, 0.0, 127.0 / 128.0])


def test_load_mono_wav_reports_missing_input(tmp_path):
    with pytest.raises(FileNotFoundError, match="Không tìm thấy file WAV"):
        load_mono_wav(tmp_path / "missing.wav", target_sample_rate=16000)


def test_load_mono_wav_rejects_invalid_target_sample_rate(tmp_path):
    wav_path = tmp_path / "mono.wav"
    wavfile.write(wav_path, 16000, np.ones(8, dtype=np.int16))

    with pytest.raises(ValueError, match="target_sample_rate"):
        load_mono_wav(wav_path, target_sample_rate=0)
