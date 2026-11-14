from __future__ import annotations

from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any, Mapping

import voluptuous as vol

import homeassistant.helpers.config_validation as cv
from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ATTR_COLOR_TEMP_KELVIN,
    ATTR_RGBW_COLOR,
    ATTR_RGBWW_COLOR,
    ATTR_HS_COLOR,
    ATTR_XY_COLOR,
    ATTR_RGB_COLOR,
    ATTR_COLOR_MODE,
    ATTR_SUPPORTED_COLOR_MODES,
    brightness_supported,
    ATTR_TRANSITION,
    ColorMode,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    ATTR_ICON,
    EntityCategory,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
    ATTR_ENTITY_ID,
    ATTR_NAME,
    STATE_ON,
    STATE_OFF,
)
from homeassistant.core import HomeAssistant, State, CALLBACK_TYPE, Event
from homeassistant.helpers import entity_platform
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.event import async_track_state_change_event, async_track_time_interval
from homeassistant.util.dt import now
from .select import ModeOption
from ..fake_light.light import FakeLight

if TYPE_CHECKING:
    from .entry import AutomationLightEntry

from .const import (
    DOMAIN,
    EntryType,
    _LOGGER,
    SERVICE_APPLY_STATE,
    SERVICE_CHANGE_MODE,
    ATTR_APPLY_TRANSITION,
    EVENT_STATE_CHANGED,
    ATTR_STATE_NAME,
    EVENT_MODE_CHANGED,
    ATTR_MODE_NAME,
    SERVICE_UPDATE_SETTINGS,
)
from .entity import BaseEntity

COMPARED_ATTRIBUTES = [
    ATTR_RGB_COLOR,
    ATTR_RGBW_COLOR,
    ATTR_RGBWW_COLOR,
    ATTR_HS_COLOR,
    ATTR_XY_COLOR,
    ATTR_COLOR_TEMP_KELVIN,
    ATTR_BRIGHTNESS,
]


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
):
    """Add sensors for passed config_entry in HA."""
    entry: AutomationLightEntry = hass.data[DOMAIN][config_entry.entry_id]

    entity = AutomationLightEntity(hass, entry)

    entities = [entity]

    for state in config_entry.data.get("states", []):
        fake_light = FakeLight(
            hass,
            f"{entry.original_entity_id}_auto",
            f"_state_{state.lower()}",
            f"{entry.entry_id}_state_{state.lower()}",
            f"{entry.name} State {state}",
            {"identifiers": {(DOMAIN, entry.entry_id)}},
            True,
            [
                ATTR_ICON,
                *config_entry.data.get("synced_attributes", []),
            ],
            [
                ATTR_COLOR_MODE,
                ATTR_SUPPORTED_COLOR_MODES,
                ATTR_COLOR_TEMP_KELVIN,
                ATTR_RGB_COLOR,
                ATTR_RGBW_COLOR,
                ATTR_RGBWW_COLOR,
                ATTR_HS_COLOR,
                ATTR_XY_COLOR,
            ],
            {
                "attr_entity_category": EntityCategory.CONFIG,
            },
        )

        fake_light._logger = _LOGGER
        entry.states[state] = fake_light

        entities.append(fake_light)

    async_add_entities(entities)

    platform = entity_platform.async_get_current_platform()

    platform.async_register_entity_service(
        SERVICE_APPLY_STATE,
        {
            vol.Required(ATTR_NAME): cv.string,
            vol.Optional(ATTR_APPLY_TRANSITION, default=True): cv.boolean,
        },
        "apply_state",
    )

    # platform.async_register_entity_service(
    #     SERVICE_CHANGE_MODE,
    #     {
    #         vol.Required('mode'): vol.All(vol.In(ModeOption.__members__), cv.string)
    #     },
    #     "change_mode",
    # )

    platform.async_register_entity_service(
        SERVICE_UPDATE_SETTINGS,
        {
            vol.Optional("states"): vol.All(cv.ensure_list, [cv.string]),
            vol.Optional("synced_attributes"): vol.All(cv.ensure_list, [cv.string]),
            vol.Optional("force_check_interval"): cv.positive_int,
            vol.Optional("retry_error_limit"): cv.positive_int,
            vol.Optional("request_duration_error_limit"): cv.positive_int,
            vol.Optional("allowed_difference"): cv.positive_int,
        },
        "change_settings",
    )


class AutomationLightEntity(FakeLight, BaseEntity):
    def __init__(
        self,
        hass: HomeAssistant,
        entry: AutomationLightEntry,
    ) -> None:
        BaseEntity.__init__(self, hass, entry)
        FakeLight.__init__(
            self,
            hass,
            self._entry.original_entity_id,
            "_auto",
            f"{self._entry_id}_auto",
            f"{self._name} Auto Light",
            None,
            True,
            [
                ATTR_ICON,
            ],
            [
                ATTR_COLOR_MODE,
                ATTR_SUPPORTED_COLOR_MODES,
                ATTR_COLOR_TEMP_KELVIN,
                ATTR_RGB_COLOR,
                ATTR_RGBW_COLOR,
                ATTR_RGBWW_COLOR,
                ATTR_HS_COLOR,
                ATTR_XY_COLOR,
            ],
        )

        self._logger = _LOGGER
        self._entry.light_entity = self
        self._mode: ModeOption = ModeOption.AUTO
        self._old_mode: ModeOption = ModeOption.AUTO
        self._force_check = False
        self._state_mismatch: int = 0
        self._requested_change_at: datetime | None = None
        self._requested_change_count: int = 0
        self._force_check_timer: CALLBACK_TYPE | None = None

    @property
    def extra_state_attributes(self) -> Mapping[str, Any] | None:
        attrs = super().extra_state_attributes

        return attrs

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()

        await self._entry.async_added_to_hass(EntryType.LIGHT)

    async def _async_mode_changed_listener(self, event: Event) -> None:
        new_state: State | None = event.data.get("new_state")
        if new_state is None:
            return

        if new_state.state != self._mode.value:
            if new_state.state in [STATE_UNKNOWN, STATE_UNAVAILABLE]:
                return

            self._old_mode = self._mode
            self._mode = ModeOption.parse(new_state.state)

            self._sdebug_log(f"Mode changed to {self._mode}")

            if self._mode is None:
                self._mode = ModeOption.AUTO

            self.async_schedule_update_ha_state()
            await self.async_updated()

    async def _async_force_check_changed_listener(self, event: Event) -> None:
        new_state: State | None = event.data.get("new_state")
        if new_state is None:
            return

        if new_state.state == STATE_ON:
            self._force_check = True
        else:
            self._force_check = False

        self._sdebug_log(f"Force check changed to {self._force_check}")

        await self.async_updated()

    async def async_initialized(self) -> None:
        await super().async_initialized()

        self.async_on_remove(
            async_track_state_change_event(
                self.hass,
                self._entry.mode_select.entity_id,
                self._async_mode_changed_listener,
            )
        )

        self.async_on_remove(
            async_track_state_change_event(
                self.hass,
                self._entry.force_check_switch.entity_id,
                self._async_force_check_changed_listener,
            )
        )

        self.async_on_remove(
            lambda *_: self._force_check_timer and self._force_check_timer()
        )

    async def async_updated(self) -> None:
        if self._old_mode != self._mode:
            await self.async_mode_changed()
            self._old_mode = self._mode

        if self._force_check and not self._force_check_timer:
            self._force_check_timer = async_track_time_interval(
                self.hass,
                self.async_force_check_interrupt,
                timedelta(
                    seconds=self._entry.config_entry.data.get("force_check_interval", 5)
                ),
            )
        elif not self._force_check and self._force_check_timer:
            self._force_check_timer()
            self._force_check_timer = None

    async def async_mode_changed(self) -> None:
        """Mode changed."""
        if self._mode == ModeOption.AUTO:
            await self.check_attributes()

        elif self._mode == ModeOption.MANUAL:
            pass

        elif self._mode == ModeOption.ON:
            await self.async_original_turn_on_full()

        elif self._mode == ModeOption.OFF:
            await self.async_original_turn_off()
        else:
            self._error_log(f"Unknown mode: {self._mode}")

    async def async_original_entity_state_changed(self):
        await super().async_original_entity_state_changed()

        if self._requested_change_at:
            diff = (now() - self._requested_change_at).total_seconds() * 1000
            count = self._requested_change_count
            self._sdebug_log(f"Requested change took {diff}ms with retries {count}")
            self._requested_change_at = None
            self._requested_change_count = 0

            if self._entry.change_duration:
                await self._entry.change_duration.async_update_value(diff)

            if self._entry.change_retries:
                await self._entry.change_retries.async_update_value(count)

            retry_count_limit = self._entry.config_entry.data.get("retry_error_limit", 5)
            if count >= retry_count_limit:
                self._error_log(
                    f"Requested change took too many retries: {count}/{retry_count_limit}"
                )
                if self._entry.change_retries_error_count:
                    await self._entry.change_retries_error_count.async_increase()

            duration_limit = self._entry.config_entry.data.get(
                "request_duration_error_limit", 3000
            )
            if diff >= duration_limit:
                self._error_log(f"Requested change took too long: {diff}/{duration_limit}")
                if self._entry.change_duration_error_count:
                    await self._entry.change_duration_error_count.async_increase()

        await self.async_check_original_entity()

    async def async_force_check_interrupt(self, _) -> None:
        await self.async_check_original_entity()

    async def async_check_original_entity(self) -> None:
        if self._mode == ModeOption.AUTO:
            await self.check_attributes()
        elif self._mode == ModeOption.MANUAL:
            pass
        elif self._mode == ModeOption.ON:
            if self._original_entity_state and self._original_entity_state.state != STATE_ON:
                await self.async_original_turn_on_full()
            else:
                if brightness_supported(self.supported_color_modes):
                    if self._original_entity_attr(ATTR_BRIGHTNESS) != 255:
                        await self.async_original_turn_on_full()
        elif self._mode == ModeOption.OFF:
            if self._original_entity_state and self._original_entity_state.state != STATE_OFF:
                await self.async_original_turn_off()
        else:
            self._error_log(f"Unknown mode: {self._mode}")

    async def check_attributes(self):
        if self._original_entity_state is None:
            return

        their_state = self._original_entity_state.state or STATE_UNKNOWN
        their_attrs = self._original_entity_state.attributes or {}

        compare_attributes = []
        if self.state == STATE_ON:
            our_color_mode = self.color_mode

            if brightness_supported(self.supported_color_modes):
                compare_attributes.append(ATTR_BRIGHTNESS)

            if our_color_mode == ColorMode.COLOR_TEMP:
                compare_attributes.append(ATTR_COLOR_TEMP_KELVIN)
            elif our_color_mode == ColorMode.RGB:
                compare_attributes.append(ATTR_RGB_COLOR)
            elif our_color_mode == ColorMode.RGBW:
                compare_attributes.append(ATTR_RGBW_COLOR)
            elif our_color_mode == ColorMode.RGBWW:
                compare_attributes.append(ATTR_RGBWW_COLOR)
            elif our_color_mode == ColorMode.HS:
                compare_attributes.append(ATTR_HS_COLOR)
            elif our_color_mode == ColorMode.XY:
                compare_attributes.append(ATTR_XY_COLOR)

        if self.state != their_state:
            self._sdebug_log(f"State mismatch: {self.state} != {their_state}")

            if self.state == STATE_ON:
                params = {}
                for attr in compare_attributes:
                    our_value = getattr(self, attr)
                    if our_value is not None:
                        params[attr] = our_value

                await self.async_original_turn_on(**params)
            else:
                await self.async_original_turn_off()
        else:
            params = {}
            mismatch = {}
            allowed_diff = self._entry.config_entry.data.get("allowed_difference", 0)

            for attr in compare_attributes:
                our_attr = getattr(self, attr)

                if our_attr is None:
                    continue

                their_attr = their_attrs.get(attr)

                if their_attr is None:
                    params[attr] = our_attr
                    mismatch[attr] = (our_attr, None)
                    continue

                if isinstance(our_attr, (int, float)) and isinstance(
                    their_attr, (int, float)
                ):
                    if abs(our_attr - their_attr) > allowed_diff:
                        params[attr] = our_attr
                        mismatch[attr] = (our_attr, their_attr)
                elif our_attr != their_attr:
                    params[attr] = our_attr
                    mismatch[attr] = (our_attr, their_attr)

            if params:
                self._sdebug_log(f"Attribute mismatch: {mismatch}")
                await self.async_original_turn_on(**params)

    async def async_turn_on(self, **kwargs: Any) -> None:
        await super().async_turn_on(**kwargs)

        if self._mode == ModeOption.AUTO:
            transition = kwargs.get(ATTR_TRANSITION, None)

            await self.apply_to_original_entity(transition)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await super().async_turn_off(**kwargs)

        if self._mode == ModeOption.AUTO:
            transition = kwargs.get(ATTR_TRANSITION, None)

            await self.apply_to_original_entity(transition)

    async def async_original_turn_on(self, **kwargs: Any) -> None:
        if not self._requested_change_at:
            self._requested_change_at = now()
            self._requested_change_count = 0
        else:
            self._requested_change_count += 1

        await super().async_original_turn_on(**kwargs)

    async def async_original_turn_off(self, **kwargs: Any) -> None:
        if not self._requested_change_at:
            self._requested_change_at = now()
            self._requested_change_count = 0
        else:
            self._requested_change_count += 1

        await super().async_original_turn_off(**kwargs)

    async def async_original_turn_on_full(self) -> None:
        params = {}

        supported_color_modes = self._original_entity_attr(ATTR_SUPPORTED_COLOR_MODES)
        if supported_color_modes and brightness_supported(supported_color_modes):
            params[ATTR_BRIGHTNESS] = 255

        await self.async_original_turn_on(**params)

    async def apply_state(self, name: str, apply_transition: bool) -> None:
        if name not in self._entry.states:
            self._error_log(f"State '{name}' not found")
            raise vol.Invalid(f"State '{name}' not found")

        transition = None
        if apply_transition:
            transition = self._entry.states_transition_time(name)
            if not transition:
                self._error_log(f"State '{name}' transition time not found")
                raise vol.Invalid(f"State '{name}' transition time not found")

            transition = transition.state

        state = self._entry.states[name]
        await state.apply_to_original_entity(transition)

        self._hass.bus.async_fire(
            EVENT_STATE_CHANGED,
            {
                ATTR_ENTITY_ID: self.entity_id,
                ATTR_NAME: self.name,
                ATTR_APPLY_TRANSITION: apply_transition,
                ATTR_STATE_NAME: name,
            },
        )

    async def change_mode(self, mode: str) -> None:
        if mode not in ModeOption.__members__:
            self._error_log(f"Unknown mode: {mode}")
            raise vol.Invalid(f"Unknown mode: {mode}")

        await self._hass.services.async_call(
            DOMAIN,
            SERVICE_CHANGE_MODE,
            {
                ATTR_ENTITY_ID: self._entry.mode_select.entity_id,
                "mode": mode,
            },
        )

        self._hass.bus.async_fire(
            EVENT_MODE_CHANGED,
            {
                ATTR_ENTITY_ID: self.entity_id,
                ATTR_NAME: self.name,
                ATTR_MODE_NAME: mode,
            },
        )

    async def change_settings(
        self,
        states: list[str] | None = None,
        synced_attributes: list[str] | None = None,
        force_check_interval: int | None = None,
        retry_error_limit: int | None = None,
        request_duration_error_limit: int | None = None,
        allowed_difference: int | None = None,
    ) -> dict[str, Any]:
        data = self._entry.config_entry.data.copy()

        if states is not None:
            data["removed_states"] = [
                s for s in data.get("states", []) if s not in states
            ]
            data["states"] = states

        if synced_attributes is not None:
            data["synced_attributes"] = synced_attributes

        if force_check_interval is not None:
            data["force_check_interval"] = int(force_check_interval)

        if retry_error_limit is not None:
            data["retry_error_limit"] = int(retry_error_limit)

        if request_duration_error_limit is not None:
            data["request_duration_error_limit"] = int(request_duration_error_limit)

        if allowed_difference is not None:
            data["allowed_difference"] = int(allowed_difference)

        self._hass.config_entries.async_update_entry(
            self._entry.config_entry,
            data=data,
        )

        return data
