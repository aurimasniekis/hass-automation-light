from __future__ import annotations

from typing import Optional, Self, TYPE_CHECKING

import voluptuous as vol

from enum import StrEnum
from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import ATTR_ENTITY_ID, ATTR_NAME
from homeassistant.core import HomeAssistant, split_entity_id
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import entity_platform
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

if TYPE_CHECKING:
    from .entry import AutomationLightEntry

from .const import DOMAIN, EntryType, _LOGGER, SERVICE_CHANGE_MODE, EVENT_MODE_CHANGED, ATTR_MODE_NAME
from .entity import BaseEntity


async def async_setup_entry(hass: HomeAssistant, config_entry: ConfigEntry, async_add_entities: AddEntitiesCallback):
    entry: AutomationLightEntry = hass.data[DOMAIN][config_entry.entry_id]

    entity = AutomationLightMode(
        hass,
        entry
    )

    async_add_entities([entity])

    platform = entity_platform.async_get_current_platform()

    platform.async_register_entity_service(
        SERVICE_CHANGE_MODE,
        {
            vol.Required('mode'): vol.All(vol.In(ModeOption.__members__), cv.string)
        },
        "change_mode",
    )


class ModeOption(StrEnum):
    AUTO = "auto"
    MANUAL = "manual"
    ON = "on"
    OFF = "off"

    @classmethod
    def parse(cls, value: str) -> Optional[Self]:
        try:
            return ModeOption(value.lower())
        except ValueError:
            return None


class AutomationLightMode(SelectEntity, RestoreEntity, BaseEntity):
    _attr_icon = "mdi:lightbulb-auto-outline"
    _attr_options: list[ModeOption] = list(ModeOption)
    _attr_translation_key = "automation_light_mode"
    _attr_should_poll = False

    def __init__(self, hass: HomeAssistant, entry: AutomationLightEntry):
        super().__init__(hass, entry)

        self._attr_unique_id = f"{self._entry_id}_auto_mode"
        self._attr_name = f"{self._name} Auto Mode"
        self._attr_current_option = ModeOption.AUTO
        self.entity_id = f"select.{split_entity_id(entry.original_entity_id)[1]}_auto_mode"

        self._entry.mode_select = self

    async def async_added_to_hass(self) -> None:
        if last_state := await self.async_get_last_state():
            if last_state.state:
                self._attr_current_option = ModeOption.parse(last_state.state) or ModeOption.AUTO

        await self._entry.async_added_to_hass(EntryType.MODE)

    async def async_select_option(self, option: str) -> None:
        value = ModeOption.parse(option)

        if value is None:
            _LOGGER.error("Invalid AutomationLightMode option value provided \"%s\"", option)
            return

        self._attr_current_option = value
        self.async_write_ha_state()

        self._hass.bus.async_fire(
            EVENT_MODE_CHANGED,
            {
                ATTR_ENTITY_ID: self._entry.light_entity.entity_id,
                ATTR_NAME: self.name,
                ATTR_MODE_NAME: option,
            }
        )

    async def change_mode(self, mode: str) -> None:
        await self.async_select_option(mode)
