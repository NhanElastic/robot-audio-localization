
import json
from pathlib import Path

import numpy as np

from robot_audio_localization.geometry.microphone_array import (
    MicrophoneArray,
)


def load_microphone_array(
    config_path: str | Path,
    expected_array_id: str | None = None,
) -> MicrophoneArray:
    """Load microphone-array geometry from a JSON configuration."""

    config_path = Path(config_path)

    with config_path.open("r", encoding="utf-8") as file:
        config = json.load(file)

    array_id = config["array_id"]

    if expected_array_id is not None and array_id != expected_array_id:
        raise ValueError(
            f"Expected array '{expected_array_id}', "
            f"but got '{array_id}'"
        )

    microphones = sorted(
        config["microphones"],
        key=lambda mic: mic["channel"],
    )

    if len(microphones) != config["hardware"]["microphone_count"]:
        raise ValueError("Microphone count does not match hardware config")

    positions = np.asarray(
        [mic["position_m"] for mic in microphones],
        dtype=np.float32,
    ).T

    channel_names = tuple(
        mic["id"] for mic in microphones
    )

    channel_mapping = config["channel_mapping"]

    for mic in microphones:
        channel = str(mic["channel"])

        if channel_mapping.get(channel) != mic["id"]:
            raise ValueError(
                f"Channel mapping mismatch for {mic['id']}"
            )

    return MicrophoneArray(
        positions=positions,
        channel_names=channel_names,
        sample_rate=config["hardware"]["sample_rate_hz"],
        name=array_id,
    )
