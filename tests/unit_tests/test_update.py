"""Test controller update()."""

import copy

import pytest

from teslajsonpy.controller import Controller, _TeslaDriveState

from tests.tesla_mock import TeslaMock, PRODUCT_LIST, VEHICLE_DATA, VIN

# TeslaMock replaces Controller.update, so keep a reference to the real one.
REAL_UPDATE = Controller.update


@pytest.mark.asyncio
async def test_update_recovers_after_empty_product_list(monkeypatch):
    """A product list with no vehicles must not stop vehicle polling."""
    TeslaMock(monkeypatch)
    monkeypatch.setattr(Controller, "update", REAL_UPDATE)

    _controller = Controller(None)
    await _controller.connect(include_energysites=False)
    await _controller.generate_car_objects()

    product_lists = [[], copy.deepcopy(PRODUCT_LIST)]
    vehicle_data_calls = []

    async def mock_get_product_list(*args, **kwargs):
        return product_lists.pop(0)

    async def mock_get_vehicle_data(*args, **kwargs):
        vehicle_data_calls.append(args)
        data = copy.deepcopy(VEHICLE_DATA)
        data["charge_state"]["battery_level"] = len(vehicle_data_calls)
        return data

    monkeypatch.setattr(Controller, "get_product_list", mock_get_product_list)
    monkeypatch.setattr(Controller, "get_vehicle_data", mock_get_vehicle_data)

    # First poll gets an empty product list. The car keeps polling anyway.
    _controller._last_attempted_update_time = 0
    _controller._last_update_time[VIN] = 0
    await _controller.update()
    assert product_lists == [copy.deepcopy(PRODUCT_LIST)]
    assert len(vehicle_data_calls) == 1

    # Next poll gets a normal product list and the car updates again.
    _controller._last_attempted_update_time = 0
    _controller._last_update_time[VIN] = 0
    await _controller.update()
    assert not product_lists
    assert len(vehicle_data_calls) == 2
    assert _controller.cars[VIN].battery_level == 2


@pytest.mark.asyncio
async def test_update_without_drive_state(monkeypatch):
    """A shared driver without location access gets no drive_state."""
    TeslaMock(monkeypatch)
    monkeypatch.setattr(Controller, "update", REAL_UPDATE)

    _controller = Controller(None)
    await _controller.connect(include_energysites=False)
    await _controller.generate_car_objects()

    async def mock_get_vehicle_data(*args, **kwargs):
        data = copy.deepcopy(VEHICLE_DATA)
        del data["drive_state"]
        data["climate_state"]["is_climate_on"] = False
        data["charge_state"]["battery_level"] = 42
        return data

    monkeypatch.setattr(Controller, "get_vehicle_data", mock_get_vehicle_data)

    # The missing drive_state is only read while the climate is on.
    _controller._vehicle_data[VIN]["climate_state"]["is_climate_on"] = True
    assert _controller.cars[VIN].is_climate_on

    _controller._last_attempted_update_time = 0
    _controller._last_update_time[VIN] = 0
    await _controller.update()

    assert _controller.cars[VIN].battery_level == 42
    assert not _controller.cars[VIN].is_climate_on


async def _update_with(monkeypatch, controller, **changes):
    """Run an update whose response has the given keys changed or removed."""

    async def mock_get_vehicle_data(*args, **kwargs):
        data = copy.deepcopy(VEHICLE_DATA)
        for key, value in changes.items():
            if value is ...:
                del data[key]
            else:
                data[key] = value
        return data

    monkeypatch.setattr(Controller, "get_vehicle_data", mock_get_vehicle_data)
    controller._last_attempted_update_time = 0
    controller._last_update_time[VIN] = 0
    await controller.update()


async def _setup_controller(monkeypatch):
    TeslaMock(monkeypatch)
    monkeypatch.setattr(Controller, "update", REAL_UPDATE)
    controller = Controller(None)
    await controller.connect(include_energysites=False)
    await controller.generate_car_objects()
    return controller


@pytest.mark.asyncio
@pytest.mark.parametrize("omitted", [..., None], ids=["missing", "null"])
async def test_update_drops_stale_drive_state(monkeypatch, omitted):
    """Cached data from Tesla is dropped once Tesla stops sending drive_state."""
    _controller = await _setup_controller(monkeypatch)
    await _update_with(monkeypatch, _controller)
    assert _controller.cars[VIN].latitude is not None

    await _update_with(monkeypatch, _controller, drive_state=omitted)

    assert "drive_state" not in _controller._vehicle_data[VIN]
    assert _controller.cars[VIN].shift_state is None
    assert _controller.cars[VIN].latitude is None


@pytest.mark.asyncio
async def test_update_keeps_drive_state_written_by_caller(monkeypatch):
    """Values a caller writes into drive_state survive Tesla omitting it."""
    _controller = await _setup_controller(monkeypatch)
    # Written in place, next to what Tesla sent, as an MQTT consumer does.
    # The same value as Tesla's still counts as the caller's.
    drive_state = _controller._vehicle_data[VIN]["drive_state"]
    drive_state["shift_state"] = drive_state["shift_state"]
    drive_state["speed"] = 12

    await _update_with(monkeypatch, _controller, drive_state=...)

    expected = {"shift_state": VEHICLE_DATA["drive_state"]["shift_state"], "speed": 12}
    assert _controller._vehicle_data[VIN]["drive_state"] == expected
    assert _controller.cars[VIN].latitude is None

    # A later omission leaves the caller's values alone.
    await _update_with(monkeypatch, _controller, drive_state=...)

    assert _controller._vehicle_data[VIN]["drive_state"] == expected


@pytest.mark.parametrize("duplicate", [copy.copy, copy.deepcopy])
def test_copied_drive_state_keeps_what_the_caller_wrote(duplicate):
    """Copying cached data does not count Tesla's values as the caller's."""
    drive_state = _TeslaDriveState({"latitude": 1.0})
    drive_state["speed"] = 12

    assert duplicate(drive_state).written == {"speed"}
