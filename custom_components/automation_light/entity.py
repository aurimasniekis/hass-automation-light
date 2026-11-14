from __future__ import annotations
from typing import TYPE_CHECKING

from homeassistant.helpers.device_registry import DeviceInfo

if TYPE_CHECKING:
    from .entry import AutomationLightEntry

from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import Entity
from .const import _LOGGER


class BaseEntity(Entity):
    def __init__(self, hass: HomeAssistant, entry: AutomationLightEntry):
        super().__init__()

        self._logger = _LOGGER
        self._hass = hass
        self._entry = entry
        self._sdebug: bool = False

    @property
    def _entry_id(self) -> str:
        return self._entry.entry_id

    @property
    def _name(self) -> str:
        return self._entry.name

    async def async_initialized(self) -> None:
        pass

    @property
    def device_info(self) -> DeviceInfo | None:
        return self._entry.device_info

    def _debug_log(self, msg: str, *args, **kwargs) -> None:
        self._logger.debug(f"[{self.entity_id}] {msg}", *args, **kwargs)

    def _sdebug_log(self, msg: str, *args, **kwargs) -> None:
        self._logger.debug(
            f"[{self.entity_id}] {msg}", *args, **kwargs
        ) if self._sdebug else None

    def _info_log(self, msg: str, *args, **kwargs) -> None:
        self._logger.info(f"[{self.entity_id}] {msg}", *args, **kwargs)

    def _warning_log(self, msg: str, *args, **kwargs) -> None:
        self._logger.warning(f"[{self.entity_id}] {msg}", *args, **kwargs)

    def _error_log(self, msg: str, *args, **kwargs) -> None:
        self._logger.error(f"[{self.entity_id}] {msg}", *args, **kwargs)
