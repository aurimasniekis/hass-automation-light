from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.components import light
from homeassistant.components.button import ButtonEntity
from homeassistant.components.number import RestoreNumber, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, split_entity_id
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

if TYPE_CHECKING:
    from .entry import AutomationLightEntry

from .const import DOMAIN, SERVICE_APPLY_STATE
from .entity import BaseEntity
from homeassistant.const import EntityCategory, ATTR_ENTITY_ID, ATTR_NAME


async def async_setup_entry(hass: HomeAssistant, config_entry: ConfigEntry, async_add_entities: AddEntitiesCallback):
    """Add sensors for passed config_entry in HA."""
    entry: AutomationLightEntry = hass.data[DOMAIN][config_entry.entry_id]

    entities = []

    for state in config_entry.data.get("states", []):
        e = ApplyStateButton(
            hass,
            entry,
            state
        )

        entities.append(e)
        entry.states_apply[state] = e

    async_add_entities(entities)


class ApplyStateButton(ButtonEntity, BaseEntity):
    _attr_icon = "mdi:image-filter-center-focus-strong"
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(
            self,
            hass: HomeAssistant,
            entry: AutomationLightEntry,
            state: str
    ):
        super().__init__(hass, entry)

        self._attr_unique_id = f"{self._entry_id}_state_{state}_apply"
        self.entity_id = f"button.{split_entity_id(entry.original_entity_id)[1]}_state_{state.lower()}_apply"
        self._attr_name = f"{self._name} State {state} Apply"
        # self._attr_icon = icon
        self._state = state

    async def async_press(self) -> None:
        await self._hass.services.async_call(
            DOMAIN,
            SERVICE_APPLY_STATE,
            {
                ATTR_ENTITY_ID: self._entry.light_entity.entity_id,
                ATTR_NAME: self._state
            }
        )
