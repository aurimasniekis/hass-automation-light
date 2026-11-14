from __future__ import annotations
from typing import TYPE_CHECKING, Any

from homeassistant.components.switch import SwitchEntity, SwitchDeviceClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

if TYPE_CHECKING:
    from .entry import AutomationLightEntry

from .const import DOMAIN, EntryType
from .entity import BaseEntity


async def async_setup_entry(hass: HomeAssistant, config_entry: ConfigEntry, async_add_entities: AddEntitiesCallback):
    """Add sensors for passed config_entry in HA."""
    entry: AutomationLightEntry = hass.data[DOMAIN][config_entry.entry_id]

    async_add_entities([ForceCheckSwitch(hass, entry)])


class ForceCheckSwitch(SwitchEntity, RestoreEntity, BaseEntity):
    _attr_icon = "mdi:checkbox-marked-outline"
    _attr_device_class = SwitchDeviceClass.SWITCH
    _attr_should_poll = False

    def __init__(self, hass: HomeAssistant, entry: AutomationLightEntry):
        super().__init__(hass, entry)

        self._attr_unique_id = f"{self._entry_id}_force_check"
        self._attr_name = f"{self._name} Force Check"
        self._entry.force_check_switch = self

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()

        if last_state := await self.async_get_last_state():
            if last_state.state is not None:
                self._attr_is_on = last_state.state == "on"
            else:
                self._attr_is_on = self._entry.config_entry.data.get("force_check", True)
        else:
            self._attr_is_on = self._entry.config_entry.data.get("force_check", True)

        await self._entry.async_added_to_hass(EntryType.FORCE_CHECK)

        self.async_schedule_update_ha_state()

    async def async_turn_on(self, **kwargs: Any) -> None:
        self._attr_is_on = True
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        self._attr_is_on = False
        self.async_write_ha_state()
