from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.components.number import RestoreNumber, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, split_entity_id
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

if TYPE_CHECKING:
    from .entry import AutomationLightEntry

from .const import DOMAIN
from .entity import BaseEntity
from homeassistant.const import EntityCategory


async def async_setup_entry(hass: HomeAssistant, config_entry: ConfigEntry, async_add_entities: AddEntitiesCallback):
    """Add sensors for passed config_entry in HA."""
    entry: AutomationLightEntry = hass.data[DOMAIN][config_entry.entry_id]

    entities = []
    for state in config_entry.data.get("states", []):
        e = TimeNumber(
            hass,
            entry,
            f"state_{state}",
            f"State {state} Transition Time",
            "mdi:clock-outline"
        )

        entities.append(e)
        entry.states_transition_times[state] = e

    async_add_entities(entities)


class TimeNumber(RestoreNumber, BaseEntity):
    _attr_native_unit_of_measurement = "s"
    _attr_native_min_value = 0.1
    _attr_native_max_value = 86400
    _attr_native_step = 0.1
    _attr_mode = NumberMode.BOX
    _attr_entity_category = EntityCategory.CONFIG
    _attr_should_poll = False

    def __init__(
            self,
            hass: HomeAssistant,
            entry: AutomationLightEntry,
            name: str,
            title: str,
            icon: str
    ):
        super().__init__(hass, entry)

        self._attr_unique_id = f"{self._entry_id}_{name}"
        self.entity_id = f"number.{split_entity_id(entry.original_entity_id)[1]}_{name.lower()}"
        self._attr_name = f"{self._name} {title}"
        self._attr_native_value = 1
        self._attr_icon = icon

    async def async_added_to_hass(self) -> None:
        if last_number_data := await self.async_get_last_number_data():
            self._attr_native_value = last_number_data.native_value

    async def async_set_native_value(self, value: float) -> None:
        self._attr_native_value = value
        self.async_write_ha_state()
