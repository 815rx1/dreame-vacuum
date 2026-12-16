"""Room/zone/spot cleaning must call the device with arguments its methods accept (fork v2.0.4-mova.3).

Upstream v2.0.4 (issue 2010) forwarded ``water_stain_cleaning`` to DreameVacuumDevice.clean_segment/clean_zone/
clean_spot, which do not accept it, so every room cleaning failed with "unexpected keyword argument".
"""

import asyncio
import inspect

import pytest

from custom_components.dreame_vacuum.dreame.device import DreameVacuumDevice
from custom_components.dreame_vacuum.vacuum import DreameVacuum


class _Entity:
    """Stands in for the vacuum entity: records which device method is called with which arguments."""

    def __init__(self):
        self.device = DreameVacuumDevice.__new__(DreameVacuumDevice)
        self.calls = []

    async def _try_command(self, mask_error, func, *args, **kwargs):
        self.calls.append((func.__name__, args, kwargs))


@pytest.mark.parametrize(
    ("entity_method", "device_method", "target"),
    [
        ("async_clean_segment", "clean_segment", [5]),
        ("async_clean_zone", "clean_zone", [[0, 0, 1000, 1000]]),
        ("async_clean_spot", "clean_spot", [[100, 200]]),
    ],
)
@pytest.mark.parametrize("water_stain_cleaning", [False, True])
def test_device_call_matches_signature(entity_method, device_method, target, water_stain_cleaning):
    entity = _Entity()
    coro = getattr(DreameVacuum, entity_method)(
        entity, target, 2, 1, 2, water_stain_cleaning=water_stain_cleaning
    )
    asyncio.run(coro)
    assert len(entity.calls) == 1
    name, args, kwargs = entity.calls[0]
    assert name == device_method
    # raises TypeError if the device method does not accept these arguments
    inspect.signature(getattr(DreameVacuumDevice, device_method)).bind(None, *args, **kwargs)
    assert args[:4] == (target, 2, 1, 2)
