from homeassistant.config_entries import ConfigEntry
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from .button import ApplyStateButton
from .const import EntryType, DOMAIN
from .light import AutomationLightEntity
from .number import TimeNumber
from .select import AutomationLightMode
from .sensor import StateChangeDuration, StateChangeRetryCount, ErrorCount
from .switch import ForceCheckSwitch
from ..fake_light.light import FakeLight


class AutomationLightEntry:

    def __init__(self, entry: ConfigEntry) -> None:
        self._config_entry = entry
        self._mode_select: AutomationLightMode | None = None
        self._light_entity: AutomationLightEntity | None = None
        self._force_check: ForceCheckSwitch | None = None
        self._change_duration: StateChangeDuration | None = None
        self._change_retries: StateChangeRetryCount | None = None
        self._change_retries_error_count: ErrorCount | None = None
        self._change_duration_error_count: ErrorCount | None = None
        self._initialized: dict[EntryType, bool] = {
            EntryType.LIGHT: False,
            EntryType.MODE: False,
            EntryType.FORCE_CHECK: False,
            EntryType.CHANGE_DURATION: False,
            EntryType.CHANGE_RETRIES: False,
            EntryType.CHANGE_RETRIES_ERROR_COUNT: False,
            EntryType.CHANGE_DURATION_ERROR_COUNT: False,
        }
        self._states: dict[str, FakeLight] = {}
        self._states_transition_times: dict[str, TimeNumber] = {}
        self._states_apply: dict[str, ApplyStateButton] = {}

    @property
    def device_info(self) -> DeviceInfo | None:
        return {"identifiers": {(DOMAIN, self.entry_id)}}

    @property
    def config_entry(self) -> ConfigEntry:
        return self._config_entry

    @property
    def entry_id(self) -> str:
        return self._config_entry.entry_id

    @property
    def name(self) -> str:
        return self._config_entry.title

    @property
    def check_interval(self) -> int:
        # return 60 * 5
        return 5

    @property
    def mode_select(self) -> AutomationLightMode | None:
        return self._mode_select

    @property
    def original_entity_id(self) -> str:
        return self._config_entry.data["entity"]

    @mode_select.setter
    def mode_select(self, value: AutomationLightMode):
        self._mode_select = value

    @property
    def light_entity(self) -> AutomationLightEntity:
        return self._light_entity

    @light_entity.setter
    def light_entity(self, value: AutomationLightEntity):
        self._light_entity = value

    @property
    def change_duration(self) -> StateChangeDuration | None:
        return self._change_duration

    @change_duration.setter
    def change_duration(self, value: StateChangeDuration):
        self._change_duration = value

    @property
    def change_retries(self) -> StateChangeRetryCount | None:
        return self._change_retries

    @change_retries.setter
    def change_retries(self, value: StateChangeRetryCount):
        self._change_retries = value

    @property
    def change_retries_error_count(self) -> ErrorCount | None:
        return self._change_retries_error_count

    @change_retries_error_count.setter
    def change_retries_error_count(self, value: ErrorCount):
        self._change_retries_error_count = value

    @property
    def change_duration_error_count(self) -> ErrorCount | None:
        return self._change_duration_error_count

    @change_duration_error_count.setter
    def change_duration_error_count(self, value: ErrorCount):
        self._change_duration_error_count = value

    @property
    def force_check_switch(self) -> ForceCheckSwitch | None:
        return self._force_check

    @force_check_switch.setter
    def force_check_switch(self, value: ForceCheckSwitch):
        self._force_check = value

    @property
    def states(self) -> dict[str, FakeLight]:
        return self._states

    @property
    def states_transition_times(self) -> dict[str, TimeNumber]:
        return self._states_transition_times

    @property
    def states_apply(self) -> dict[str, ApplyStateButton]:
        return self._states_apply

    def states_transition_time(self, state: str) -> TimeNumber:
        return self._states_transition_times[state]

    async def async_added_to_hass(self, entry: EntryType) -> None:
        if entry in self._initialized and self._initialized[entry]:
            raise HomeAssistantError(f"Entry ({entry}) is already initialized")

        self._initialized[entry] = True

        # check if all entries are initialized
        if all(self._initialized.values()):
            await self._mode_select.async_initialized()
            await self._light_entity.async_initialized()
