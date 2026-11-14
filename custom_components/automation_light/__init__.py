"""The Automation Light integration."""
from __future__ import annotations

from homeassistant import config_entries
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import config_validation as cv, device_registry as dr, entity_registry
from homeassistant.helpers.typing import ConfigType
from .const import DOMAIN, MANUFACTURER
from .entry import AutomationLightEntry
from .services import async_setup_services

PLATFORMS: list[Platform] = [
    Platform.SELECT,
    Platform.LIGHT,
    Platform.NUMBER,
    Platform.SWITCH,
    Platform.BUTTON,
    Platform.SENSOR
]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Set up the integration-level services."""
    async_setup_services(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, config_entry: ConfigEntry) -> bool:
    """Set up Automation Light from a config entry."""

    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN][config_entry.entry_id] = AutomationLightEntry(config_entry)

    _async_get_or_create_device_in_registry(hass, config_entry)

    await hass.config_entries.async_forward_entry_setups(config_entry, PLATFORMS)

    config_entry.async_on_unload(
        config_entry.add_update_listener(
            lambda h, c: async_config_entry_updated(h, c, hass.data[DOMAIN][config_entry.entry_id])
        )
    )

    return True


async def async_unload_entry(hass: HomeAssistant, config_entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    if unload_ok := await hass.config_entries.async_unload_platforms(config_entry, PLATFORMS):
        hass.data[DOMAIN].pop(config_entry.entry_id)

    return unload_ok


async def async_config_entry_updated(hass: HomeAssistant, config_entry: ConfigEntry, ale: AutomationLightEntry) -> None:
    """Handle signals of config entry being updated.

    Causes for this is config entry options changing.
    """
    await hass.config_entries.async_reload(config_entry.entry_id)

    if removed_states := config_entry.data.get("removed_states"):
        er = entity_registry.async_get(hass)
        for state in removed_states:
            if state in ale.states:
                er.async_remove(ale.states[state].entity_id)

            if state in ale.states_transition_times:
                er.async_remove(ale.states_transition_times[state].entity_id)
                
            if state in ale.states_apply:
                er.async_remove(ale.states_apply[state].entity_id)


@callback
def _async_get_or_create_device_in_registry(
        hass: HomeAssistant, config_entry: config_entries.ConfigEntry
) -> None:
    device_registry = dr.async_get(hass)
    device_registry.async_get_or_create(
        config_entry_id=config_entry.entry_id,
        identifiers={(DOMAIN, config_entry.entry_id)},
        manufacturer=MANUFACTURER,
        name=config_entry.title
    )
