from dataclasses import dataclass

import numpy as np


@dataclass
class SoundSource:
    """Thông tin một nguồn âm dùng trong phòng mô phỏng.

    Attributes:
        signal: Tín hiệu mono của nguồn, shape (n_samples,).
        azimuth_deg: Hướng nguồn quanh trục Z, đơn vị độ.
        distance_m: Khoảng cách từ tâm dàn mic đến nguồn, đơn vị mét.
        elevation_deg: Góc nâng so với mặt phẳng XY, đơn vị độ.
    """

    signal: np.ndarray
    azimuth_deg: float
    distance_m: float
    elevation_deg: float = 0.0
