from collections.abc import Sequence

import numpy as np
import pyroomacoustics as pra

from robot_audio_localization.geometry.coordinates import (
    azimuth_elevation_to_direction,
)
from robot_audio_localization.geometry.microphone_array import MicrophoneArray
from robot_audio_localization.simulation.mixing import (
    mix_target_with_interference,
)
from robot_audio_localization.simulation.source import SoundSource


class DOASimulator:
    """Mô phỏng một hoặc nhiều nguồn âm bằng dàn 4 microphone phẳng.

    Tọa độ mic là độ lệch so với tâm dàn mic, đơn vị mét, shape (3, 4).
    Vị trí và tần số lấy mẫu được lấy từ đối tượng MicrophoneArray.
    """

    def __init__(
        self,
        microphone_array: MicrophoneArray,
        room_size: tuple[float, float, float] = (10.0, 10.0, 10.0),
        max_order: int = 1,
        energy_absorption: float = 0.3,
    ):
        """Tạo phòng mô phỏng và kiểm tra hình học của dàn mic.

        Args:
            microphone_array: Cấu hình 4 mic cùng mặt phẳng; tọa độ tính từ tâm dàn.
            room_size: Kích thước phòng (dài, rộng, cao), đơn vị mét.
            max_order: Bậc phản xạ tối đa mà Pyroomacoustics mô phỏng.
            energy_absorption: Tỷ lệ năng lượng âm bị vật liệu hấp thụ, từ 0 đến 1.
        """
        self.microphone_array = microphone_array
        self.mic_positions = np.asarray(
            microphone_array.positions,
            dtype=float,
        )
        self.fs = microphone_array.sample_rate
        self.room_size = np.asarray(room_size, dtype=float)
        self.max_order = max_order
        self.energy_absorption = energy_absorption

        # Phase 1 chỉ hỗ trợ đúng 4 mic, không nhận tùy ý số lượng.
        if microphone_array.num_mics != 4:
            raise ValueError("This simulator requires exactly 4 microphones")

        # Các mic có cùng tọa độ Z thì nằm trên cùng một mặt phẳng.
        if not np.allclose(
            self.mic_positions[2],
            self.mic_positions[2, 0],
        ):
            raise ValueError(
                "This simulator requires a planar 4-microphone array"
            )

        if self.room_size.shape != (3,) or np.any(self.room_size <= 0):
            raise ValueError("room_size must contain three positive dimensions")

        if max_order < 0:
            raise ValueError("max_order must be non-negative")

        if (
            not np.isfinite(energy_absorption)
            or not 0.0 <= energy_absorption <= 1.0
        ):
            raise ValueError("energy_absorption must be between 0 and 1")

        self.room_center = self.room_size / 2
        # Đổi tọa độ mic từ hệ quy chiếu tâm dàn sang hệ tọa độ trong phòng.
        room_mic_positions = (
            self.room_center[:, np.newaxis] + self.mic_positions
        )

        if np.any(room_mic_positions < 0) or np.any(
            room_mic_positions > self.room_size[:, np.newaxis]
        ):
            raise ValueError("Microphone positions must fit inside room_size")

    def simulate(
        self,
        target_source: SoundSource,
        interference_sources: Sequence[SoundSource] = (),
        background_noise: np.ndarray | None = None,
        snr_db: float | None = None,
    ) -> np.ndarray:
        """Mô phỏng nguồn cần tìm và các nguồn nhiễu.

        Args:
            target_source: Nguồn âm muốn estimator xác định hướng.
            interference_sources: Các nguồn gây nhiễu; có thể để trống.
            background_noise: Nhiễu nền tại mic, shape (4, n_samples).
            snr_db: SNR mục tiêu đo trên tín hiệu thu tổng hợp ở cả dàn mic.
                Số dương nghĩa là nguồn cần tìm mạnh hơn tổng nhiễu. Nếu không
                đặt, giữ nguyên âm lượng tương đối của các nguồn.

        Returns:
            Tín hiệu 4 kênh đã trộn, shape (4, n_samples).
        """
        if background_noise is not None:
            background_noise = np.asarray(background_noise, dtype=float)
            if (
                background_noise.ndim != 2
                or background_noise.shape[0] != self.microphone_array.num_mics
                or background_noise.shape[1] == 0
            ):
                raise ValueError(
                    "background_noise must have shape (n_mics, n_samples)"
                )
            if not np.all(np.isfinite(background_noise)):
                raise ValueError("background_noise must contain finite values")

        if snr_db is not None:
            if not np.isfinite(snr_db):
                raise ValueError("snr_db must be finite")
            if not interference_sources and background_noise is None:
                raise ValueError("snr_db requires at least one interference source")

        prepared_target = self._prepare_source(target_source)
        prepared_interferences = [
            self._prepare_source(source)
            for source in interference_sources
        ]
        target_recording = self._simulate_source(*prepared_target)

        interference_recordings = [
            self._simulate_source(*source)
            for source in prepared_interferences
        ]
        return mix_target_with_interference(
            target_recording,
            interference_recordings,
            snr_db,
            background_noise,
        )

    def _prepare_source(
        self,
        source: SoundSource,
    ) -> tuple[np.ndarray, np.ndarray]:
        source_signal = np.asarray(source.signal, dtype=float)
        if source_signal.ndim != 1 or source_signal.size == 0:
            raise ValueError("Each source signal must be a non-empty 1D array")
        if not np.all(np.isfinite(source_signal)):
            raise ValueError("Source signals must contain finite values")
        if (
            not np.isfinite(source.distance_m)
            or source.distance_m <= 0
        ):
            raise ValueError("Each source distance must be positive and finite")
        if not np.isfinite(source.azimuth_deg) or not np.isfinite(
            source.elevation_deg
        ):
            raise ValueError("Source angles must be finite")

        direction = azimuth_elevation_to_direction(
            source.azimuth_deg,
            source.elevation_deg,
        )
        source_position = self.room_center + source.distance_m * direction
        if np.any(source_position < 0) or np.any(
            source_position > self.room_size
        ):
            raise ValueError("Source position must be inside room_size")

        return source_position, source_signal

    def _simulate_source(
        self,
        source_position: np.ndarray,
        source_signal: np.ndarray,
    ) -> np.ndarray:
        room = pra.ShoeBox(
            self.room_size,
            fs=self.fs,
            max_order=self.max_order,
            materials=pra.Material(
                energy_absorption=self.energy_absorption
            ),
        )
        room.add_source(source_position, signal=source_signal)

        # Dùng phép đổi tọa độ mic sang phòng đã kiểm tra lúc khởi tạo.
        room.add_microphone_array(
            self.room_center[:, np.newaxis] + self.mic_positions
        )
        room.simulate()

        return room.mic_array.signals.copy()
