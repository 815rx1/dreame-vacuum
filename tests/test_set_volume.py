"""Voice volume: sample sound after the volume slider, none from the vacuum_set_volume service (fork v2.0.3-mova.3)."""

import json
from pathlib import Path

import pytest
import yaml

from custom_components.dreame_vacuum.dreame import InvalidActionException
from custom_components.dreame_vacuum.dreame.device import DreameVacuumDevice
from custom_components.dreame_vacuum.dreame.types import DreameVacuumAction, DreameVacuumProperty
from custom_components.dreame_vacuum.vacuum import DreameVacuum

COMPONENT = Path(__file__).parents[1] / "custom_components" / "dreame_vacuum"


class _Device:
    """Runs the real set_volume and records what would be sent to the robot."""

    set_volume = DreameVacuumDevice.set_volume

    def __init__(self, accepted=True, volume=90):
        self.calls = []
        self._accepted = accepted
        self.volume = volume

    def set_property(self, prop, value):
        self.calls.append(("set", prop, value))
        if self._accepted:
            self.volume = value
        return self._accepted

    def get_property(self, prop):
        assert prop == DreameVacuumProperty.VOLUME
        return self.volume

    def call_action(self, action, *args, **kwargs):
        self.calls.append(("action", action))


def test_slider_path_plays_sample_sound():
    device = _Device()
    # the number entity calls getattr(device, "set_volume")(value)
    assert device.set_volume(60)
    assert device.calls == [("set", DreameVacuumProperty.VOLUME, 60), ("action", DreameVacuumAction.PLAY_SOUND)]


@pytest.mark.parametrize("volume", [0, 20, 90])
def test_silent_path_plays_no_sound(volume):
    device = _Device()
    assert device.set_volume(volume, play_sound=False)
    assert device.calls == [("set", DreameVacuumProperty.VOLUME, volume)]


def test_rejected_write_plays_no_sound():
    device = _Device(accepted=False)
    assert not device.set_volume(60)
    assert device.calls == [("set", DreameVacuumProperty.VOLUME, 60)]


def test_play_sound_is_keyword_only():
    # vacuum_set_property passes params positionally (set_fn(*params)); a second value must not become play_sound
    with pytest.raises(TypeError):
        _Device().set_volume(20, False)


class _Vacuum:
    def __init__(self, device):
        self.device = device

    async def _try_command(self, mask_error, func, *args, **kwargs):
        func(*args, **kwargs)
        return True

    def _raise_error(self, exc):
        raise exc


async def test_service_method_is_silent_by_default():
    vacuum = _Vacuum(_Device())
    await DreameVacuum.async_set_volume(vacuum, 0)
    await DreameVacuum.async_set_volume(vacuum, 90)
    await DreameVacuum.async_set_volume(vacuum, 60, True)
    assert vacuum.device.calls == [
        ("set", DreameVacuumProperty.VOLUME, 0),
        ("set", DreameVacuumProperty.VOLUME, 90),
        ("set", DreameVacuumProperty.VOLUME, 60),
        ("action", DreameVacuumAction.PLAY_SOUND),
    ]


async def test_service_reports_rejected_volume():
    vacuum = _Vacuum(_Device(accepted=False, volume=90))
    with pytest.raises(InvalidActionException):
        await DreameVacuum.async_set_volume(vacuum, 0)
    # unchanged value: the device skips the write, that is not an error
    await DreameVacuum.async_set_volume(_Vacuum(_Device(accepted=False, volume=0)), 0)


def test_service_definition_and_translations():
    service = yaml.safe_load((COMPONENT / "services.yaml").read_text(encoding="utf-8"))["vacuum_set_volume"]
    assert service["target"]["entity"] == {"integration": "dreame_vacuum", "domain": "vacuum"}
    assert service["fields"]["volume"]["required"] is True
    assert service["fields"]["volume"]["selector"]["number"]["min"] == 0
    assert service["fields"]["volume"]["selector"]["number"]["max"] == 100
    assert service["fields"]["play_sound"]["default"] is False
    for name in ("strings.json", "translations/en.json", "translations/de.json"):
        text = json.loads((COMPONENT / name).read_text(encoding="utf-8"))["services"]["vacuum_set_volume"]
        assert text["name"] and set(text["fields"]) == {"volume", "play_sound"}, name
