"""Derived base station activity (fork addition).

The vacuum entity reports "cleaning" while the mop or roller is washed in the middle of a task, because the
task is still running. This module derives what the base station itself is doing right now, independent of the
task, from properties the integration already reads (state, self-wash base status, auto-empty and drainage
status). It does not change any existing entity.

The values reuse the existing state names (and therefore their translations).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .const import (
    STATE_IDLE,
    STATE_RETURNING_WASH,
    STATE_WASHING,
    STATE_CLEAN_ADD_WATER,
    STATE_WASHING_PAUSED,
    STATE_RETURNING_TO_DRAIN,
    STATE_DRAINING,
    STATE_RETURNING_AUTO_EMPTY,
    STATE_EMPTYING,
    STATE_DRYING,
    STATE_DUST_BAG_DRYING,
    STATE_DUST_BAG_DRYING_PAUSED,
    STATE_STATION_CLEANING,
    STATE_SANITIZING,
    STATE_CHANGING_MOP,
    STATE_CHANGING_MOP_PAUSED,
    STATE_INSTALLING_MOP,
    STATE_UNINSTALLING_MOP,
    STATE_WATER_CHECK,
    STATE_STATION_RESET,
)
from .types import DreameVacuumState, DreameVacuumSelfWashBaseStatus

if TYPE_CHECKING:
    from .device import DreameVacuumDeviceStatus

STATION_ACTIVITY_OPTIONS: list[str] = [
    STATE_IDLE,
    STATE_RETURNING_WASH,
    STATE_WASHING,
    STATE_CLEAN_ADD_WATER,
    STATE_WASHING_PAUSED,
    STATE_RETURNING_TO_DRAIN,
    STATE_DRAINING,
    STATE_RETURNING_AUTO_EMPTY,
    STATE_EMPTYING,
    STATE_DRYING,
    STATE_DUST_BAG_DRYING,
    STATE_DUST_BAG_DRYING_PAUSED,
    STATE_STATION_CLEANING,
    STATE_SANITIZING,
    STATE_CHANGING_MOP,
    STATE_CHANGING_MOP_PAUSED,
    STATE_INSTALLING_MOP,
    STATE_UNINSTALLING_MOP,
    STATE_WATER_CHECK,
    STATE_STATION_RESET,
]


def station_activity(status: DreameVacuumDeviceStatus) -> str:
    """Return the current base station activity as one of STATION_ACTIVITY_OPTIONS.

    The order matters: more specific phases are checked first.
    """
    S = DreameVacuumState
    W = DreameVacuumSelfWashBaseStatus
    state = status.state  # evaluated once, already derives washing/drying from idle
    base = status.self_wash_base_status

    if state in (S.DRAINING, S.AUTO_WATER_DRAINING) or status.draining:
        return STATE_DRAINING
    if state is S.RETURNING_TO_DRAIN or base is W.RETURNING_TO_DRAIN:
        return STATE_RETURNING_TO_DRAIN
    if state is S.CLEAN_ADD_WATER or base is W.CLEAN_ADD_WATER:
        return STATE_CLEAN_ADD_WATER
    if state is S.WASHING or base is W.WASHING:
        return STATE_WASHING
    if state is S.WASHING_PAUSED or base is W.PAUSED:
        return STATE_WASHING_PAUSED
    if state is S.RETURNING_TO_WASH or status.returning_to_wash:
        return STATE_RETURNING_WASH
    if state in (S.AUTO_EMPTYING, S.EMPTYING) or status.auto_emptying:
        return STATE_EMPTYING
    if state is S.RETURNING_AUTO_EMPTY or status.returning_to_empty:
        return STATE_RETURNING_AUTO_EMPTY
    if state is S.DRYING or base is W.DRYING:
        return STATE_DRYING
    if state is S.DUST_BAG_DRYING_PAUSED or status.dust_bag_drying_paused:
        return STATE_DUST_BAG_DRYING_PAUSED
    if state is S.DUST_BAG_DRYING or status.dust_bag_drying:
        return STATE_DUST_BAG_DRYING
    if state is S.STATION_CLEANING:
        return STATE_STATION_CLEANING
    if state in (S.SANITIZING, S.SANITIZING_WITH_DRY):
        return STATE_SANITIZING
    if state is S.CHANGING_MOP:
        return STATE_CHANGING_MOP
    if state is S.CHANGING_MOP_PAUSED:
        return STATE_CHANGING_MOP_PAUSED
    if state is S.INSTALLING_MOP:
        return STATE_INSTALLING_MOP
    if state is S.UNINSTALLING_MOP:
        return STATE_UNINSTALLING_MOP
    if state is S.WATER_CHECK:
        return STATE_WATER_CHECK
    if state is S.STATION_RESET:
        return STATE_STATION_RESET
    return STATE_IDLE
