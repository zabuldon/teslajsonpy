"""Test energy sites."""
import pytest

from teslajsonpy.const import DEFAULT_ENERGYSITE_NAME
from teslajsonpy.controller import Controller
from teslajsonpy.energy import PowerwallSite, SolarSite

from tests.tesla_mock import (
    SITE_SUMMARY,
    ENERGYSITES,
    SITE_CONFIG,
    SITE_DATA,
    TeslaMock,
)


@pytest.mark.asyncio
async def test_energysite_setup(monkeypatch):
    """Test setup of energysites in Controller.connect()."""
    TeslaMock(monkeypatch)
    _controller = Controller(None)
    await _controller.connect()
    await _controller.generate_energysite_objects()

    solar_site = _controller.energysites[12345]
    powerwall_site = _controller.energysites[67890]

    assert _controller.energysites is not None
    assert solar_site.resource_type == ENERGYSITES[0]["resource_type"]
    assert powerwall_site.resource_type == ENERGYSITES[1]["resource_type"]


@pytest.mark.asyncio
async def test_solar_site(monkeypatch):
    """Test SolarSite class."""
    TeslaMock(monkeypatch)
    _controller = Controller(None)
    await _controller.connect()
    await _controller.generate_energysite_objects()

    _solar_site = _controller.energysites[12345]

    assert _solar_site._api is not None
    assert _solar_site._energysite is not None

    assert _solar_site.energysite_id == ENERGYSITES[0]["energy_site_id"]
    assert _solar_site.has_battery == ENERGYSITES[0]["components"]["battery"]
    assert _solar_site.has_load_meter == ENERGYSITES[0]["components"]["load_meter"]
    assert _solar_site.has_solar == ENERGYSITES[0]["components"]["solar"]
    assert _solar_site.id == ENERGYSITES[0]["id"]
    assert _solar_site.resource_type == ENERGYSITES[0]["resource_type"]
    assert _solar_site.site_name == SITE_CONFIG["site_name"]

    assert _solar_site.grid_power == SITE_DATA["grid_power"]
    assert _solar_site.load_power == SITE_DATA["load_power"]
    assert _solar_site.solar_power == SITE_DATA["solar_power"]
    assert _solar_site.solar_type == ENERGYSITES[0]["components"]["solar_type"]


@pytest.mark.asyncio
async def test_powerwall_site(monkeypatch):
    """Test PowerwallSite class."""
    TeslaMock(monkeypatch)
    _controller = Controller(None)
    await _controller.connect()
    await _controller.generate_energysite_objects()

    _solar_powerwall_site = _controller.energysites[67890]

    assert _solar_powerwall_site._api is not None
    assert _solar_powerwall_site._energysite is not None

    assert _solar_powerwall_site.energysite_id == ENERGYSITES[1]["energy_site_id"]
    assert (
        _solar_powerwall_site.has_load_meter
        == ENERGYSITES[1]["components"]["load_meter"]
    )
    assert _solar_powerwall_site.id == ENERGYSITES[1]["id"]
    assert _solar_powerwall_site.has_battery == ENERGYSITES[1]["components"]["battery"]
    assert _solar_powerwall_site.has_solar == ENERGYSITES[1]["components"]["solar"]
    assert _solar_powerwall_site.resource_type == ENERGYSITES[1]["resource_type"]
    assert _solar_powerwall_site.site_name == ENERGYSITES[1]["site_name"]
    assert (
        _solar_powerwall_site.percentage_charged
        == SITE_SUMMARY["percentage_charged"]
    )
    assert (
        _solar_powerwall_site.battery_power
        == SITE_SUMMARY["battery_power"]
    )
    assert (
        _solar_powerwall_site.grid_power
        == SITE_DATA["grid_power"]
    )
    assert (
        _solar_powerwall_site.grid_status
        == SITE_DATA["grid_status"]
    )
    assert (
        _solar_powerwall_site.load_power
        == SITE_DATA["load_power"]
    )
    assert (
        _solar_powerwall_site.solar_power
        == SITE_DATA["solar_power"]
    )
    assert (
        _solar_powerwall_site.solar_type == ENERGYSITES[1]["components"]["solar_type"]
    )


@pytest.mark.asyncio
async def test_energysite_with_no_name(monkeypatch):
    """Test EnergySite base class with no name."""
    _mock = TeslaMock(monkeypatch)
    _api = Controller(None)
    _energysite = _mock.data_request_energysites()[0]
    _site_config = {12345: _mock.data_request_site_config()}
    _site_data = {12345: _mock.data_request_site_data()}
    _sensor = SolarSite(_api, _energysite, _site_config, _site_data)

    assert _sensor.site_name == DEFAULT_ENERGYSITE_NAME


@pytest.mark.asyncio
async def test_set_operation_mode(monkeypatch):
    """Test set operation mode."""
    TeslaMock(monkeypatch)
    _controller = Controller(None)
    await _controller.connect()
    await _controller.generate_energysite_objects()
    _energysite = _controller.energysites[67890]

    assert await _energysite.set_operation_mode("autonomous") is None


@pytest.mark.asyncio
async def test_set_reserve_percent(monkeypatch):
    """Test set reserve percent."""
    TeslaMock(monkeypatch)
    _controller = Controller(None)
    await _controller.connect()
    await _controller.generate_energysite_objects()
    _energysite = _controller.energysites[67890]

    assert await _energysite.set_reserve_percent(10) is None


def _powerwall_site(response):
    """Return a PowerwallSite whose commands reply with the given response."""

    async def mock_api(name, *args, **kwargs):
        # pylint: disable=unused-argument
        return {"response": response}

    _site_config = {
        "backup_reserve_percent": 20,
        "default_real_mode": "self_consumption",
        "user_settings": {"storm_mode_enabled": False},
    }
    return PowerwallSite(mock_api, ENERGYSITES[1], _site_config, {}, {})


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "response, updated",
    [
        ({"code": 201, "message": "Updated"}, True),
        ({"code": 200, "message": "Updated"}, True),
        ({"Code": 200, "Message": "Updated"}, True),
        ({"code": 204}, True),
        ({"code": 400, "message": "Bad request"}, False),
        ({"code": 500}, False),
        ({"code": "Updated"}, False),
        ({"message": "Updated"}, False),
        ({}, False),
        (None, False),
        ("site_unavailable", False),
    ],
)
async def test_set_operation_mode_response_code(response, updated):
    """Test the cached operation mode follows the reply's result code."""
    _energysite = _powerwall_site(response)

    assert await _energysite.set_operation_mode("autonomous") is None
    assert _energysite.operation_mode == (
        "autonomous" if updated else "self_consumption"
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "response, updated",
    [
        ({"code": 201, "message": "Updated"}, True),
        ({"code": 200, "message": "Updated"}, True),
        ({"Code": 200, "Message": "Updated"}, True),
        ({"code": 204}, True),
        ({"code": 400, "message": "Bad request"}, False),
        ({"code": 500}, False),
        ({"code": "Updated"}, False),
        ({"message": "Updated"}, False),
        ({}, False),
        (None, False),
        ("site_unavailable", False),
    ],
)
async def test_set_reserve_percent_response_code(response, updated):
    """Test the cached backup reserve follows the reply's result code."""
    _energysite = _powerwall_site(response)

    assert await _energysite.set_reserve_percent(50) is None
    assert _energysite.backup_reserve_percent == (50 if updated else 20)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "response, updated",
    [
        ({"code": 201, "message": "Updated"}, True),
        ({"Code": 200, "Message": "Updated"}, True),
        ({"code": 204}, True),
        ({"result": True}, True),
        ({"result": False}, False),
        ({"code": 400, "message": "Bad request"}, False),
        ({}, False),
        (None, False),
        ("site_unavailable", False),
    ],
)
async def test_set_storm_mode_response_code(response, updated):
    """Test the cached storm mode follows the reply's result."""
    _energysite = _powerwall_site(response)

    assert await _energysite.set_storm_mode(True) is updated
    assert _energysite.storm_mode_enabled is updated


@pytest.mark.asyncio
async def test_set_grid_charging(monkeypatch):
    """Test set grid charging."""
    TeslaMock(monkeypatch)
    _controller = Controller(None)
    await _controller.connect()
    await _controller.generate_energysite_objects()
    _energysite = _controller.energysites[67890]

    assert await _energysite.set_grid_charging(True) is None


@pytest.mark.asyncio
async def test_set_export_rule(monkeypatch):
    """Test set export rule."""
    TeslaMock(monkeypatch)
    _controller = Controller(None)
    await _controller.connect()
    await _controller.generate_energysite_objects()
    _energysite = _controller.energysites[67890]

    assert await _energysite.set_export_rule("pv_only") is None


# Test reponse with "grid_status" of "Unknown"


@pytest.mark.asyncio
async def test_get_site_data_with_non_dict_response(monkeypatch):
    """Test SITE_DATA returning a bare string instead of an object."""

    async def mock_api(self, name, *args, **kwargs):
        # pylint: disable=unused-argument
        return {"response": "site_unavailable"}

    monkeypatch.setattr(Controller, "api", mock_api)
    _controller = Controller(None)

    assert await _controller.get_site_data(12345) == {}


@pytest.mark.asyncio
async def test_solar_site_with_empty_site_data(monkeypatch):
    """Test SolarSite reports no data rather than raising when site data is empty."""
    _mock = TeslaMock(monkeypatch)
    _api = _mock.controller_api
    _energysite = ENERGYSITES[0]
    _site_config = SITE_CONFIG

    _solar_site = SolarSite(_api, _energysite, _site_config, {})

    assert _solar_site.data_available is False
    assert _solar_site.solar_power is None
