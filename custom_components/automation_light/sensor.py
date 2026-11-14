from __future__ import annotations
from typing import TYPE_CHECKING, Any

from homeassistant.components.sensor import RestoreSensor, SensorEntity, SensorDeviceClass, SensorStateClass
from homeassistant.components.switch import SwitchEntity, SwitchDeviceClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant, split_entity_id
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

    retry_error = ErrorCount(
                hass,
                entry,
                f"{entry.entry_id}_state_change_retries_error_count",
                f"{entry.name} State Change Retries Error Limit Count",
                f"sensor.{split_entity_id(entry.original_entity_id)[1]}_state_change_retries_error_count",
                EntryType.CHANGE_RETRIES_ERROR_COUNT,
            )

    duration_error = ErrorCount(
                hass,
                entry,
                f"{entry.entry_id}_state_change_duration_error_count",
                f"{entry.name} State Change Duration Error Limit Count",
                f"sensor.{split_entity_id(entry.original_entity_id)[1]}_state_change_duration_error_count",
                EntryType.CHANGE_DURATION_ERROR_COUNT,
            )

    entry.change_retries_error_count = retry_error
    entry.change_duration_error_count = duration_error

    async_add_entities(
        [
            StateChangeDuration(hass, entry),
            StateChangeRetryCount(hass, entry),
            retry_error,
            duration_error,
        ]
    )


class StateChangeDuration(SensorEntity, BaseEntity):
    _attr_icon = "mdi:camera-timer"
    _attr_device_class = SensorDeviceClass.DURATION
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = "ms"

    def __init__(self, hass: HomeAssistant, entry: AutomationLightEntry):
        super().__init__(hass, entry)

        self._attr_unique_id = f"{self._entry_id}_state_change_duration"
        self._attr_name = f"{self._name} State Change Duration"
        self.entity_id = f"sensor.{split_entity_id(entry.original_entity_id)[1]}_state_change_duration"
        self._attr_native_value = 0
        self._entry.change_duration = self

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()

        await self._entry.async_added_to_hass(EntryType.CHANGE_DURATION)

        self.async_schedule_update_ha_state()

    async def async_update_value(self, new_value: float) -> None:
        self._attr_native_value = new_value
        self.async_schedule_update_ha_state()


class StateChangeRetryCount(SensorEntity, BaseEntity):
    _attr_icon = "mdi:counter"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, hass: HomeAssistant, entry: AutomationLightEntry):
        super().__init__(hass, entry)

        self._attr_unique_id = f"{self._entry_id}_state_change_retries"
        self._attr_name = f"{self._name} State Change Retries"
        self.entity_id = f"sensor.{split_entity_id(entry.original_entity_id)[1]}_state_change_retries"
        self._attr_native_value = 0
        self._entry.change_retries = self

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()

        await self._entry.async_added_to_hass(EntryType.CHANGE_RETRIES)

        self.async_schedule_update_ha_state()

    async def async_update_value(self, new_value: float) -> None:
        self._attr_native_value = new_value
        self.async_schedule_update_ha_state()


class ErrorCount(RestoreSensor, BaseEntity):
    _attr_icon = "mdi:counter"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_state_class = SensorStateClass.TOTAL

    def __init__(
            self,
            hass: HomeAssistant,
            entry: AutomationLightEntry,
            unique_id: str,
            name: str,
            entity_id: str,
            entry_type: EntryType,
    ):
        super().__init__(hass, entry)

        self._attr_unique_id = unique_id
        self._attr_name = name
        self.entity_id = entity_id
        self._attr_native_value = 0
        self._entry_type = entry_type

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()

        await self._entry.async_added_to_hass(self._entry_type)

        if last_state := await self.async_get_last_sensor_data():
            self._attr_native_value = last_state.native_value or 0

        self.async_schedule_update_ha_state()

    async def async_increase(self) -> None:
        self._attr_native_value = (self._attr_native_value or 0) + 1
        self.async_schedule_update_ha_state()
