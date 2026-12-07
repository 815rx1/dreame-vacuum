"""Config and options flow tests for the self-hosted cloud server option."""

from unittest.mock import patch

import pytest
from homeassistant import config_entries
from homeassistant.const import CONF_NAME, CONF_HOST, CONF_TOKEN, CONF_USERNAME, CONF_PASSWORD
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.dreame_vacuum.config_flow import COLOR_SCHEME_KEYS, ICON_SET_KEYS
from custom_components.dreame_vacuum.const import (
    DOMAIN,
    CONF_ACCOUNT_TYPE,
    CONF_AUTH_KEY,
    CONF_CLOUD_HOST,
    CONF_COLOR_SCHEME,
    CONF_COUNTRY,
    CONF_DID,
    CONF_HIDDEN_MAP_OBJECTS,
    CONF_ICON_SET,
    CONF_LOW_RESOLUTION,
    CONF_MAC,
    CONF_NOTIFY,
    CONF_PREFER_CLOUD,
    CONF_SQUARE,
    CONF_TYPE,
    NOTIFICATION,
)

FLOW_PROTOCOL = "custom_components.dreame_vacuum.config_flow.DreameVacuumProtocol"


def _entry(account_type="mova", options=None):
    return MockConfigEntry(
        domain=DOMAIN,
        unique_id="02:00:00:00:00:01",
        title="Test",
        data={
            CONF_NAME: "Test",
            CONF_HOST: "20000.mt.eu.iot.mova-tech.com:19974",
            CONF_TOKEN: " ",
            CONF_USERNAME: "user",
            CONF_PASSWORD: "password",
            CONF_COUNTRY: "eu",
            CONF_MAC: "02:00:00:00:00:01",
            CONF_DID: "1",
            CONF_AUTH_KEY: None,
            CONF_ACCOUNT_TYPE: account_type,
        },
        options={
            CONF_NOTIFY: NOTIFICATION,
            CONF_COLOR_SCHEME: next(iter(COLOR_SCHEME_KEYS.values())),
            CONF_ICON_SET: next(iter(ICON_SET_KEYS.values())),
            CONF_HIDDEN_MAP_OBJECTS: [],
            CONF_SQUARE: False,
            CONF_LOW_RESOLUTION: False,
            CONF_PREFER_CLOUD: True,
            **(options or {}),
        },
    )


async def _options(hass, entry, cloud_host):
    entry.add_to_hass(hass)
    with patch("custom_components.dreame_vacuum.async_setup_entry", return_value=True):
        result = await hass.config_entries.options.async_init(entry.entry_id)
        assert result["type"] is FlowResultType.FORM
        user_input = {} if cloud_host is None else {CONF_CLOUD_HOST: cloud_host}
        return result, await hass.config_entries.options.async_configure(result["flow_id"], user_input=user_input)


def _schema_keys(result):
    return [str(key) for key in result["data_schema"].schema]


async def test_options_set_cloud_host(hass):
    entry = _entry()
    form, result = await _options(hass, entry, " 192.168.1.10 ")
    assert CONF_CLOUD_HOST in _schema_keys(form)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options[CONF_CLOUD_HOST] == "192.168.1.10"
    assert entry.options[CONF_NOTIFY] == NOTIFICATION


async def test_options_clear_cloud_host(hass):
    entry = _entry(options={CONF_CLOUD_HOST: "192.168.1.10"})
    _, result = await _options(hass, entry, "")
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert CONF_CLOUD_HOST not in entry.options


async def test_options_omitted_cloud_host_clears(hass):
    """The frontend omits empty optional fields; that must clear the value too."""
    entry = _entry(options={CONF_CLOUD_HOST: "192.168.1.10"})
    _, result = await _options(hass, entry, None)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert CONF_CLOUD_HOST not in entry.options


async def test_options_invalid_cloud_host(hass):
    entry = _entry(options={CONF_CLOUD_HOST: "192.168.1.10"})
    _, result = await _options(hass, entry, "https://192.168.1.10:13267")
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {CONF_CLOUD_HOST: "invalid_cloud_host"}
    assert entry.options[CONF_CLOUD_HOST] == "192.168.1.10"


async def test_options_mi_account_has_no_cloud_host(hass):
    entry = _entry(account_type="mi")
    form, result = await _options(hass, entry, None)
    assert CONF_CLOUD_HOST not in _schema_keys(form)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert CONF_CLOUD_HOST not in entry.options


class _FakeCloud:
    logged_in = False
    auth_key = None
    captcha_img = None
    verification_url = None

    def login(self):
        return False


class _FakeProtocol:
    calls: list = []

    def __init__(self, *args, **kwargs):
        type(self).calls.append(kwargs)
        self.cloud = _FakeCloud()

    def disconnect(self):
        pass


@pytest.fixture
def fake_protocol():
    _FakeProtocol.calls = []
    with patch(FLOW_PROTOCOL, _FakeProtocol):
        yield _FakeProtocol.calls


async def _mova_login_form(hass):
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], user_input={CONF_TYPE: "mova"})
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "mova"
    assert CONF_CLOUD_HOST in _schema_keys(result)
    return result


async def test_login_passes_cloud_host(hass, fake_protocol):
    form = await _mova_login_form(hass)
    result = await hass.config_entries.flow.async_configure(
        form["flow_id"],
        user_input={CONF_USERNAME: "user", CONF_PASSWORD: "password", CONF_COUNTRY: "eu", CONF_CLOUD_HOST: "Cloud.LAN"},
    )
    assert result["errors"] == {"base": "login_error"}
    assert fake_protocol[-1]["cloud_host"] == "cloud.lan"


async def test_login_without_cloud_host(hass, fake_protocol):
    form = await _mova_login_form(hass)
    await hass.config_entries.flow.async_configure(
        form["flow_id"], user_input={CONF_USERNAME: "user", CONF_PASSWORD: "password", CONF_COUNTRY: "eu"}
    )
    assert fake_protocol[-1]["cloud_host"] is None


async def test_login_invalid_cloud_host(hass, fake_protocol):
    form = await _mova_login_form(hass)
    result = await hass.config_entries.flow.async_configure(
        form["flow_id"],
        user_input={CONF_USERNAME: "user", CONF_PASSWORD: "password", CONF_COUNTRY: "eu", CONF_CLOUD_HOST: "http://x"},
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {CONF_CLOUD_HOST: "invalid_cloud_host"}
    assert fake_protocol == []


async def test_reauth_keeps_cloud_host(hass, fake_protocol):
    entry = _entry(options={CONF_CLOUD_HOST: "192.168.1.10"})
    entry.add_to_hass(hass)
    result = await entry.start_reauth_flow(hass)
    assert result["step_id"] == "reauth_confirm"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], user_input={})
    assert result["step_id"] == "mova"
    assert CONF_CLOUD_HOST not in _schema_keys(result)
    await hass.config_entries.flow.async_configure(
        result["flow_id"], user_input={CONF_USERNAME: "user", CONF_PASSWORD: "password"}
    )
    assert fake_protocol[-1]["cloud_host"] == "192.168.1.10"


async def test_options_host_change_discards_refresh_token(hass):
    entry = _entry()
    entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(entry, data={**entry.data, CONF_AUTH_KEY: "vendor-token"})
    _, result = await _options(hass, entry, "192.168.1.10")
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.data[CONF_AUTH_KEY] is None
    assert entry.options[CONF_CLOUD_HOST] == "192.168.1.10"


async def test_options_same_host_keeps_refresh_token(hass):
    entry = _entry(options={CONF_CLOUD_HOST: "192.168.1.10"})
    entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(entry, data={**entry.data, CONF_AUTH_KEY: "local-token"})
    _, result = await _options(hass, entry, "192.168.1.10")
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.data[CONF_AUTH_KEY] == "local-token"


async def test_options_error_keeps_submitted_values(hass):
    entry = _entry(options={CONF_CLOUD_HOST: "192.168.1.10"})
    _, result = await _options(hass, entry, "bad host")
    assert result["errors"] == {CONF_CLOUD_HOST: "invalid_cloud_host"}
    suggested = {
        str(key): (key.description or {}).get("suggested_value") for key in result["data_schema"].schema
    }
    assert suggested[CONF_CLOUD_HOST] == "bad host"


async def test_login_error_keeps_entered_credentials(hass, fake_protocol):
    form = await _mova_login_form(hass)
    result = await hass.config_entries.flow.async_configure(
        form["flow_id"],
        user_input={CONF_USERNAME: "someone", CONF_PASSWORD: "secret", CONF_COUNTRY: "us", CONF_CLOUD_HOST: "bad host"},
    )
    assert result["errors"] == {CONF_CLOUD_HOST: "invalid_cloud_host"}
    defaults = {str(key): key.default() for key in result["data_schema"].schema if callable(key.default)}
    assert defaults[CONF_USERNAME] == "someone"
    assert defaults[CONF_PASSWORD] == "secret"
    assert defaults[CONF_COUNTRY] == "us"


class _LoggedInCloud(_FakeCloud):
    logged_in = True

    def login(self):
        return True

    def get_supported_devices(self, models, host=None, mac=None, device_id=None):
        return (
            [
                {
                    "model": "mova.vacuum.r9540h",
                    "mac": "02:00:00:00:00:02",
                    "did": "2",
                    "name": "Robot",
                    "customName": "Robot",
                    "deviceInfo": {"displayName": "Robot"},
                    "bindDomain": "20000.mt.eu.iot.mova-tech.com:19974",
                }
            ],
            [],
        )


class _LoggedInProtocol(_FakeProtocol):
    def __init__(self, *args, **kwargs):
        type(self).calls.append(kwargs)
        self.cloud = _LoggedInCloud()


@pytest.mark.parametrize(("cloud_host", "expected"), [("Cloud.LAN", "cloud.lan"), (None, None)])
async def test_full_setup_stores_cloud_host(hass, cloud_host, expected):
    _LoggedInProtocol.calls = []
    with patch(FLOW_PROTOCOL, _LoggedInProtocol), patch(
        "custom_components.dreame_vacuum.async_setup_entry", return_value=True
    ):
        form = await _mova_login_form(hass)
        user_input = {CONF_USERNAME: "local", CONF_PASSWORD: "local", CONF_COUNTRY: "eu"}
        if cloud_host:
            user_input[CONF_CLOUD_HOST] = cloud_host
        result = await hass.config_entries.flow.async_configure(form["flow_id"], user_input=user_input)
        assert result["type"] is FlowResultType.FORM
        assert result["step_id"] == "options"
        result = await hass.config_entries.flow.async_configure(result["flow_id"], user_input={CONF_NAME: "Robot"})
        if result["type"] is FlowResultType.FORM and result["step_id"] == "dvc":
            result = await hass.config_entries.flow.async_configure(result["flow_id"], user_input={})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert _LoggedInProtocol.calls[0]["cloud_host"] == expected
    if expected:
        assert result["options"][CONF_CLOUD_HOST] == expected
    else:
        assert CONF_CLOUD_HOST not in result["options"]
