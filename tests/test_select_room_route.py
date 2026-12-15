"""Availability of the per-room cleaning route select (robots with cleaning_route_v2, upstream issue 1973)."""

from types import SimpleNamespace

import pytest

from custom_components.dreame_vacuum.dreame.types import DreameVacuumCleaningMode
from custom_components.dreame_vacuum.select import SEGMENT_SELECTS

SWEEPING = DreameVacuumCleaningMode.SWEEPING.value
MOPPING = DreameVacuumCleaningMode.MOPPING.value
SWEEPING_AND_MOPPING = DreameVacuumCleaningMode.SWEEPING_AND_MOPPING.value
MOPPING_AFTER_SWEEPING = DreameVacuumCleaningMode.MOPPING_AFTER_SWEEPING.value
UNKNOWN = DreameVacuumCleaningMode.UNKNOWN.value

AVAILABLE = next(d for d in SEGMENT_SELECTS if d.key == "cleaning_route").segment_available_fn


def _device(cleaning_route_v2, **status):
    state = {
        "current_segments": {1: object()},
        "customized_cleaning": True,
        "zone_cleaning": False,
        "spot_cleaning": False,
        "fast_mapping": False,
        "started": False,
        "cruising": False,
        "cleangenius_cleaning": False,
    }
    state.update(status)
    return SimpleNamespace(
        status=SimpleNamespace(**state),
        capability=SimpleNamespace(cleaning_route_v2=cleaning_route_v2),
    )


def _segment(mode, route=1):
    return SimpleNamespace(cleaning_mode=mode, cleaning_route=route)


@pytest.mark.parametrize(
    ("v2", "mode", "route", "expected"),
    [
        # robots with cleaning_route_v2: route per room in every cleaning mode (upstream v2.0.4, as the vendor app)
        (True, MOPPING, 1, True),
        (True, SWEEPING_AND_MOPPING, 1, True),
        (True, MOPPING_AFTER_SWEEPING, 3, True),
        (True, SWEEPING, 1, True),
        (True, UNKNOWN, 1, True),
        (True, None, 1, True),
        (True, SWEEPING_AND_MOPPING, None, False),
        # older robots: mopping rooms only (upstream rule), and only with a route value
        (False, MOPPING, 1, True),
        (False, MOPPING, 2, True),
        (False, SWEEPING_AND_MOPPING, 1, False),
        (False, MOPPING_AFTER_SWEEPING, 1, False),
        (False, SWEEPING, 1, False),
        (False, UNKNOWN, 1, False),
        (False, MOPPING, None, False),
        # modes are compared by value: the enum members themselves must work as well
        (False, DreameVacuumCleaningMode.MOPPING, 1, True),
        (True, DreameVacuumCleaningMode.SWEEPING_AND_MOPPING, 1, True),
    ],
)
def test_room_route_availability_by_mode(v2, mode, route, expected):
    assert AVAILABLE(_device(v2), _segment(mode, route)) is expected


@pytest.mark.parametrize(
    "status",
    [
        {"current_segments": None},
        {"customized_cleaning": False},
        {"zone_cleaning": True},
        {"spot_cleaning": True},
        {"fast_mapping": True},
        {"started": True},
        {"cruising": True},
        {"cleangenius_cleaning": True},
    ],
)
@pytest.mark.parametrize("v2", [True, False])
def test_room_route_locked_while_busy(status, v2):
    mode = SWEEPING_AND_MOPPING if v2 else MOPPING
    assert AVAILABLE(_device(v2), _segment(mode)) is True
    assert AVAILABLE(_device(v2, **status), _segment(mode)) is False
