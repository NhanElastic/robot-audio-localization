
from dataclasses import dataclass


@dataclass
class GroundTruth:
    """
    Ground-truth information for one target source.
    """

    azimuth_deg: float
    distance_m: float
    source_position_m: tuple[float, float, float]
