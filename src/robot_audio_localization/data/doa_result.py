
from dataclasses import dataclass


@dataclass
class DOAResult:
    """
    Result returned by a DOA estimator.
    """

    azimuth_deg: float
    algorithm: str
    runtime_ms: float | None = None
    confidence: float | None = None
