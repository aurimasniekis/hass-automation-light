"""Tests for the automation_light integration."""
import pytest
from homeassistant import config_entries
from homeassistant.components.light import ColorMode
from homeassistant.const import EVENT_CALL_SERVICE, STATE_OFF, STATE_ON
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_capture_events,
)

DOMAIN = "automation_light"
REAL = "light.real"
AUTO = "light.real_auto"
STATE_NIGHT = "light.real_auto_state_night"
MODE = "select.real_auto_mode"
FORCE_CHECK = "switch.kitchen_force_check"
NIGHT_TRANSITION = "number.real_state_night"
NIGHT_APPLY = "button.real_state_night_apply"

ENTRY_DATA = {
    "name": "Kitchen",
    "entity": REAL,
    "states": ["night"],
    "synced_attributes": ["color_mode"],
    "force_check": False,
    "force_check_interval": 5,
    "retry_error_limit": 5,
    "request_duration_error_limit": 3000,
    "allowed_difference": 0,
}


@pytest.fixture(autouse=True)
def real_light(hass: HomeAssistant) -> None:
    hass.states.async_set(
        REAL,
        STATE_OFF,
        {"supported_color_modes": [ColorMode.BRIGHTNESS], "supported_features": 0},
    )


async def _setup_entry(hass: HomeAssistant, **data) -> MockConfigEntry:
    entry = MockConfigEntry(domain=DOMAIN, title="Kitchen", data={**ENTRY_DATA, **data})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def _light_calls(hass: HomeAssistant) -> list:
    calls = []

    def _listener(event):
        if event.data["domain"] == "light":
            calls.append(event.data)

    hass.bus.async_listen(EVENT_CALL_SERVICE, _listener)
    return calls


async def test_config_flow(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"name": "Kitchen", "entity": REAL}
    )
    assert result["type"] == FlowResultType.FORM
    assert result["step_id"] == "states"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"states": ["night"], "allowed_difference": 3}
    )
    assert result["type"] == FlowResultType.CREATE_ENTRY
    assert result["data"]["force_check"] is False
    assert result["data"]["allowed_difference"] == 3
    assert result["data"]["states"] == ["night"]


async def test_entities_created(hass: HomeAssistant) -> None:
    await _setup_entry(hass)
    for entity_id in (AUTO, STATE_NIGHT, MODE, FORCE_CHECK, NIGHT_TRANSITION, NIGHT_APPLY):
        assert hass.states.get(entity_id) is not None, entity_id
    assert hass.states.get(MODE).state == "auto"
    assert hass.states.get(FORCE_CHECK).state == STATE_OFF


async def test_options_flow(hass: HomeAssistant) -> None:
    entry = await _setup_entry(hass)

    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] == FlowResultType.FORM
    assert result["step_id"] == "config"

    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"states": ["night", "day"], "force_check": True}
    )
    await hass.async_block_till_done()
    assert result["type"] == FlowResultType.CREATE_ENTRY
    assert entry.data["states"] == ["night", "day"]
    assert entry.data["force_check"] is True
    assert hass.states.get("light.real_auto_state_day") is not None


async def test_change_mode_from_ui(
    hass: HomeAssistant, caplog: pytest.LogCaptureFixture
) -> None:
    await _setup_entry(hass)
    events = async_capture_events(hass, f"{DOMAIN}.mode_changed")

    await hass.services.async_call(
        "select", "select_option", {"entity_id": MODE, "option": "manual"}, blocking=True
    )
    await hass.async_block_till_done()

    assert hass.states.get(MODE).state == "manual"
    assert len(events) == 1
    assert events[0].data["entity_id"] == AUTO
    assert "thread other than the event loop" not in caplog.text


async def test_change_mode_service(hass: HomeAssistant) -> None:
    await _setup_entry(hass)
    await hass.services.async_call(
        DOMAIN, "change_mode", {"entity_id": MODE, "mode": "OFF"}, blocking=True
    )
    assert hass.states.get(MODE).state == "off"


async def test_force_check_switch(
    hass: HomeAssistant, caplog: pytest.LogCaptureFixture
) -> None:
    await _setup_entry(hass)
    await hass.services.async_call(
        "switch", "turn_on", {"entity_id": FORCE_CHECK}, blocking=True
    )
    assert hass.states.get(FORCE_CHECK).state == STATE_ON
    assert "thread other than the event loop" not in caplog.text


async def test_auto_mode_applies_to_real_light(hass: HomeAssistant) -> None:
    await _setup_entry(hass)
    calls = _light_calls(hass)

    await hass.services.async_call(
        "light", "turn_on", {"entity_id": AUTO, "brightness": 80}, blocking=True
    )
    await hass.async_block_till_done()

    applied = [c for c in calls if c["service_data"].get("entity_id") == REAL]
    assert applied and applied[-1]["service"] == "turn_on"
    assert applied[-1]["service_data"]["brightness"] == 80


async def test_manual_mode_leaves_real_light_alone(hass: HomeAssistant) -> None:
    await _setup_entry(hass)
    await hass.services.async_call(
        "select", "select_option", {"entity_id": MODE, "option": "manual"}, blocking=True
    )
    await hass.async_block_till_done()
    calls = _light_calls(hass)

    await hass.services.async_call(
        "light", "turn_on", {"entity_id": AUTO, "brightness": 80}, blocking=True
    )
    await hass.async_block_till_done()

    assert [c for c in calls if c["service_data"].get("entity_id") == REAL] == []


async def test_apply_state_button(hass: HomeAssistant) -> None:
    await _setup_entry(hass)
    events = async_capture_events(hass, f"{DOMAIN}.state_changed")

    await hass.services.async_call(
        "button", "press", {"entity_id": NIGHT_APPLY}, blocking=True
    )
    await hass.async_block_till_done()

    assert len(events) == 1
    assert events[0].data["state_name"] == "night"


async def test_update_settings_removes_states(hass: HomeAssistant) -> None:
    await _setup_entry(hass, states=["night", "day"])
    registry = er.async_get(hass)
    assert registry.async_get("light.real_auto_state_day") is not None

    await hass.services.async_call(
        DOMAIN, "update_settings", {"entity_id": AUTO, "states": ["night"]}, blocking=True
    )
    await hass.async_block_till_done()

    assert registry.async_get("light.real_auto_state_day") is None
    assert registry.async_get(STATE_NIGHT) is not None


async def test_register_multiple(hass: HomeAssistant) -> None:
    assert await async_setup_component(hass, DOMAIN, {})
    response = await hass.services.async_call(
        DOMAIN,
        "register_multiple",
        {
            "entries": [
                {"name": "Kitchen", "entity": REAL, "states": ["night"]},
                {"name": "Broken", "entity": "light.missing"},
            ]
        },
        blocking=True,
        return_response=True,
    )
    results = response["results"]
    assert results["Kitchen"]["success"] is True, results
    assert results["Broken"]["success"] is False

    entries = hass.config_entries.async_entries(DOMAIN)
    assert len(entries) == 1
    assert entries[0].data["states"] == ["night"]
    assert not hass.config_entries.flow.async_progress()
