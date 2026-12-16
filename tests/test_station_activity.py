"""Tests for the derived base station activity."""

from types import SimpleNamespace

import pytest

from custom_components.dreame_vacuum.dreame.station_activity import STATION_ACTIVITY_OPTIONS, station_activity
from custom_components.dreame_vacuum.dreame.types import DreameVacuumSelfWashBaseStatus as W
from custom_components.dreame_vacuum.dreame.types import DreameVacuumState as S


def _status(state=S.CHARGING, base=W.IDLE, **flags):
    values = {
        "draining": False,
        "returning_to_wash": False,
        "auto_emptying": False,
        "returning_to_empty": False,
        "drying_dust_bag": False,
        "drying_dust_bag_paused": False,
    }
    values.update(flags)
    return SimpleNamespace(state=state, self_wash_base_status=base, **values)


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        (_status(), "idle"),
        (_status(S.SWEEPING_AND_MOPPING), "idle"),
        (_status(S.RETURNING_TO_WASH, W.RETURNING), "returning_to_wash"),
        (_status(S.RETURNING, W.RETURNING, returning_to_wash=True), "returning_to_wash"),
        (_status(S.WASHING, W.WASHING), "washing"),
        (_status(S.IDLE, W.WASHING), "washing"),
        (_status(S.CLEAN_ADD_WATER, W.CLEAN_ADD_WATER), "clean_add_water"),
        (_status(S.WASHING, W.CLEAN_ADD_WATER), "clean_add_water"),
        (_status(S.WASHING_PAUSED, W.PAUSED), "washing_paused"),
        (_status(S.RETURNING_TO_DRAIN, W.RETURNING_TO_DRAIN), "returning_to_drain"),
        (_status(S.DRAINING), "draining"),
        (_status(S.AUTO_WATER_DRAINING), "draining"),
        (_status(S.CHARGING, draining=True), "draining"),
        (_status(S.RETURNING_AUTO_EMPTY), "returning_auto_empty"),
        (_status(S.RETURNING, returning_to_empty=True), "returning_auto_empty"),
        (_status(S.AUTO_EMPTYING), "emptying"),
        (_status(S.EMPTYING), "emptying"),
        (_status(S.CHARGING, auto_emptying=True), "emptying"),
        (_status(S.DRYING, W.DRYING), "drying"),
        (_status(S.CHARGING_COMPLETED, W.DRYING), "drying"),
        (_status(S.DUST_BAG_DRYING), "dust_bag_drying"),
        (_status(S.CHARGING, drying_dust_bag=True), "dust_bag_drying"),
        (_status(S.STATION_CLEANING), "station_cleaning"),
        (_status(S.SANITIZING), "sanitizing"),
        (_status(S.SANITIZING_WITH_DRY), "sanitizing"),
        (_status(S.DUST_BAG_DRYING_PAUSED), "dust_bag_drying_paused"),
        (_status(S.CHARGING, drying_dust_bag=True, drying_dust_bag_paused=True), "dust_bag_drying_paused"),
        (_status(S.CHANGING_MOP), "changing_mop"),
        (_status(S.CHANGING_MOP_PAUSED), "changing_mop_paused"),
        (_status(S.INSTALLING_MOP), "installing_mop"),
        (_status(S.UNINSTALLING_MOP), "uninstalling_mop"),
        (_status(S.WATER_CHECK), "water_check"),
        (_status(S.STATION_RESET), "station_reset"),
        (_status(S.ERROR, W.UNKNOWN), "idle"),
    ],
)
def test_station_activity(status, expected):
    assert station_activity(status) == expected
    assert expected in STATION_ACTIVITY_OPTIONS


def test_options_are_unique():
    assert len(STATION_ACTIVITY_OPTIONS) == len(set(STATION_ACTIVITY_OPTIONS))


def test_sensor_is_wired_to_device_status():
    """The sensor gets its value through DreameVacuumDeviceStatus.station_activity_name."""
    from custom_components.dreame_vacuum.dreame.device import DreameVacuumDeviceStatus
    from custom_components.dreame_vacuum.sensor import SENSORS

    descriptions = [d for d in SENSORS if d.key == "station_activity"]
    assert len(descriptions) == 1
    assert descriptions[0].options == STATION_ACTIVITY_OPTIONS
    assert isinstance(getattr(DreameVacuumDeviceStatus, "station_activity_name"), property)


@pytest.mark.parametrize("path", ["strings.json", "translations/en.json", "translations/de.json"])
def test_all_options_are_translated(path):
    import json
    from pathlib import Path

    base = Path(__file__).parents[1] / "custom_components" / "dreame_vacuum"
    data = json.loads((base / path).read_text(encoding="utf-8"))
    states = data["entity"]["sensor"]["station_activity"]["state"]
    assert set(states) == set(STATION_ACTIVITY_OPTIONS)


def test_status_attributes_exist_on_device_status():
    """The mocks above cannot catch renamed status properties (upstream v2.0.4 renamed dust_bag_drying ->
    drying_dust_bag), so check every ``status.<name>`` read by station_activity() against the real class."""
    import inspect
    import re

    from custom_components.dreame_vacuum.dreame import station_activity as module
    from custom_components.dreame_vacuum.dreame.device import DreameVacuumDeviceStatus

    names = set(re.findall(r"status\.([a-z_]+)", inspect.getsource(module.station_activity)))
    assert names
    missing = sorted(n for n in names if not hasattr(DreameVacuumDeviceStatus, n))
    assert not missing, f"unknown status attributes: {missing}"
