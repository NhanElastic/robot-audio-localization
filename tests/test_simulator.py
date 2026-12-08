from types import SimpleNamespace

import numpy as np
import pytest

from robot_audio_localization.geometry.microphone_array import MicrophoneArray
from robot_audio_localization.simulation import doa_simulator as simulator_module
from robot_audio_localization.simulation.doa_simulator import DOASimulator
from robot_audio_localization.simulation.source import SoundSource


def make_microphone_array(positions):
    return MicrophoneArray(
        positions=np.asarray(positions, dtype=np.float32),
        channel_names=tuple(
            f"M{i}" for i in range(np.asarray(positions).shape[1])
        ),
    )


def test_simulator_accepts_configurable_four_mic_planar_array():
    positions = np.array([
        [0.04, 0.0, -0.04, 0.0],
        [0.0, 0.04, 0.0, -0.04],
        [0.01, 0.01, 0.01, 0.01],
    ])
    microphone_array = make_microphone_array(positions)

    simulator = DOASimulator(microphone_array)

    assert simulator.fs == microphone_array.sample_rate
    np.testing.assert_allclose(simulator.mic_positions, positions)


def test_simulator_rejects_non_four_mic_array():
    microphone_array = make_microphone_array(np.zeros((3, 8)))

    with pytest.raises(ValueError, match="exactly 4 microphones"):
        DOASimulator(microphone_array)


def test_simulator_rejects_non_planar_array():
    positions = np.zeros((3, 4))
    positions[2, -1] = 0.01

    with pytest.raises(ValueError, match="planar"):
        DOASimulator(make_microphone_array(positions))


@pytest.mark.parametrize("energy_absorption", [-0.1, 1.1, np.nan])
def test_simulator_rejects_invalid_energy_absorption(energy_absorption):
    with pytest.raises(ValueError, match="energy_absorption"):
        DOASimulator(
            make_microphone_array(np.zeros((3, 4))),
            energy_absorption=energy_absorption,
        )


def test_simulate_controls_snr_and_uses_source_distances(monkeypatch):
    positions = np.array([
        [0.04, 0.0, -0.04, 0.0],
        [0.0, 0.04, 0.0, -0.04],
        [0.0, 0.0, 0.0, 0.0],
    ])
    microphone_array = make_microphone_array(positions)
    room_state = {"rooms": []}

    class FakeRoom:
        def __init__(self, room_size, fs, max_order, materials):
            self.state = {
                "fs": fs,
                "max_order": max_order,
                "energy_absorption": materials,
                "sources": [],
            }
            room_state["rooms"].append(self.state)
            self.mic_array = SimpleNamespace(signals=None)

        def add_source(self, position, signal):
            self.state["sources"].append((position, signal))

        def add_microphone_array(self, positions):
            self.state["microphone_positions"] = positions

        def simulate(self):
            source_signal = self.state["sources"][0][1]
            self.mic_array.signals = np.tile(source_signal, (4, 1))

    monkeypatch.setattr(simulator_module.pra, "ShoeBox", FakeRoom)
    monkeypatch.setattr(
        simulator_module.pra,
        "Material",
        lambda energy_absorption: energy_absorption,
    )

    simulator = DOASimulator(
        microphone_array,
        max_order=3,
        energy_absorption=0.6,
    )
    signals = simulator.simulate(
        target_source=SoundSource(
            signal=np.ones(16),
            azimuth_deg=450.0,
            distance_m=0.1,
        ),
        interference_sources=[
            SoundSource(
                signal=np.full(16, 0.25),
                azimuth_deg=270.0,
                distance_m=0.2,
            ),
        ],
        background_noise=np.full((4, 16), 0.25),
        snr_db=0.0,
    )

    assert signals.shape == (4, 16)
    assert len(room_state["rooms"]) == 2
    for room in room_state["rooms"]:
        assert room["fs"] == microphone_array.sample_rate
        assert room["max_order"] == 3
        assert room["energy_absorption"] == 0.6

    # 0 dB means target and interference have equal power at the microphones.
    np.testing.assert_allclose(signals, np.full((4, 16), 2.0))
    np.testing.assert_allclose(
        room_state["rooms"][0]["sources"][0][0],
        simulator.room_center + np.array([0.0, 0.1, 0.0]),
        atol=1e-6,
    )
    np.testing.assert_allclose(
        room_state["rooms"][1]["sources"][0][0],
        simulator.room_center + np.array([0.0, -0.2, 0.0]),
        atol=1e-6,
    )
    np.testing.assert_allclose(
        room_state["rooms"][0]["microphone_positions"],
        simulator.room_center[:, np.newaxis] + positions,
    )

    background_only_signals = simulator.simulate(
        target_source=SoundSource(
            signal=np.ones(16),
            azimuth_deg=0.0,
            distance_m=0.1,
        ),
        background_noise=np.full((4, 16), 0.25),
        snr_db=0.0,
    )
    np.testing.assert_allclose(
        background_only_signals,
        np.full((4, 16), 2.0),
    )


def test_snr_requires_interference_sources():
    simulator = DOASimulator(make_microphone_array(np.zeros((3, 4))))

    with pytest.raises(ValueError, match="at least one interference source"):
        simulator.simulate(
            target_source=SoundSource(
                signal=np.ones(16),
                azimuth_deg=0.0,
                distance_m=1.0,
            ),
            snr_db=10.0,
        )


def test_simulate_rejects_background_noise_with_wrong_channel_count():
    simulator = DOASimulator(make_microphone_array(np.zeros((3, 4))))

    with pytest.raises(ValueError, match="background_noise must have shape"):
        simulator.simulate(
            target_source=SoundSource(
                signal=np.ones(16),
                azimuth_deg=0.0,
                distance_m=1.0,
            ),
            background_noise=np.zeros((3, 16)),
        )
