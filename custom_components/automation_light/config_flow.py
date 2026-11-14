"""Config flow for Automation Light integration."""
from __future__ import annotations

import re
from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.components.light import DOMAIN as LIGHT_DOMAIN, ATTR_XY_COLOR, ATTR_RGBWW_COLOR, ATTR_RGBW_COLOR, \
    ATTR_RGB_COLOR, ATTR_HS_COLOR, ATTR_EFFECT, ATTR_BRIGHTNESS, ATTR_COLOR_MODE, \
    ATTR_COLOR_TEMP_KELVIN
from homeassistant.config_entries import OptionsFlow, ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers import selector
from .const import DOMAIN, _LOGGER

STEP_USER_DATA_SCHEMA = vol.Schema(
    {
        vol.Required("name"): selector.TextSelector(),
        vol.Required("entity"): selector.EntitySelector(
            selector.EntitySelectorConfig(domain=LIGHT_DOMAIN)
        ),
    }
)

STEP_STATES_LIGHTS_DATA_SCHEMA = vol.Schema(
    {
        vol.Optional("states"): selector.SelectSelector(
            selector.SelectSelectorConfig(
                custom_value=True, multiple=True, options=[]
            )
        ),
        vol.Optional("synced_attributes", default=[
            ATTR_COLOR_MODE,
            ATTR_COLOR_TEMP_KELVIN,
            ATTR_HS_COLOR,
            ATTR_RGB_COLOR,
            ATTR_RGBW_COLOR,
            ATTR_RGBWW_COLOR,
            ATTR_XY_COLOR,
        ]): selector.SelectSelector(
            selector.SelectSelectorConfig(
                custom_value=True, multiple=True, options=[
                    ATTR_BRIGHTNESS,
                    ATTR_COLOR_MODE,
                    ATTR_COLOR_TEMP_KELVIN,
                    ATTR_EFFECT,
                    ATTR_HS_COLOR,
                    ATTR_RGB_COLOR,
                    ATTR_RGBW_COLOR,
                    ATTR_RGBWW_COLOR,
                    ATTR_XY_COLOR,
                ]
            )
        ),
        vol.Optional("force_check", default=False): selector.BooleanSelector(),
        vol.Optional("force_check_interval", default=5): selector.NumberSelector(
            selector.NumberSelectorConfig(
                unit_of_measurement="s",
                min=1,
                max=86400,
                step=1
            )
        ),
        vol.Optional("retry_error_limit", default=5): selector.NumberSelector(
            selector.NumberSelectorConfig(
                min=1,
                max=50,
                step=1
            )
        ),
        vol.Optional("request_duration_error_limit", default=3000): selector.NumberSelector(
            selector.NumberSelectorConfig(
                unit_of_measurement="ms",
                min=1,
                max=86400000,
                step=1
            )
        ),
        vol.Optional("allowed_difference", default=0): selector.NumberSelector(
            selector.NumberSelectorConfig(
                min=0,
                max=255,
                step=1
            )
        )
    }
)


def human_to_underscore(string):
    # Split the string into words using regular expression
    words = re.findall(r'[A-Za-z][^A-Z]*', string)
    # Join the words with underscores and convert to lowercase
    return '_'.join(words).lower()


async def validate_input(hass: HomeAssistant, data: dict[str, Any]) -> dict[str, Any]:
    if data["entity"] not in hass.states.async_entity_ids(LIGHT_DOMAIN):
        raise vol.Invalid(f"The entity {data['entity']} does not exist in Home Assistant")

    # Return info that you want to store in the config entry.
    return {"title": data["name"]}


async def validate_states_input(hass: HomeAssistant, data: dict[str, Any]) -> dict[str, Any]:
    return {}


class OptionsFlowHandler(OptionsFlow):
    def __init__(self, config_entry: ConfigEntry) -> None:
        """Initialize MQTT options flow."""
        self.config_entry = config_entry

    async def async_step_init(self, user_input: None = None) -> FlowResult:
        """Manage the MQTT options."""
        return await self.async_step_config()

    async def async_step_config(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        errors: dict[str, str] = {}

        if user_input is not None:
            updated_config = {}
            updated_config.update(self.config_entry.data)
            if "states" in user_input and user_input.get("states") is not None:
                updated_config.update({"states": user_input.get("states", [])})

            if "synced_attributes" in user_input and user_input.get("synced_attributes") is not None:
                updated_config.update({"synced_attributes": user_input.get("synced_attributes", [])})

            if "force_check" in user_input and user_input.get("force_check") is not None:
                updated_config.update({"force_check": user_input.get("force_check", False)})

            if "force_check_interval" in user_input and user_input.get("force_check_interval") is not None:
                updated_config.update({"force_check_interval": user_input.get("force_check_interval", 5)})

            if "retry_error_limit" in user_input and user_input.get("retry_error_limit") is not None:
                updated_config.update({"retry_error_limit": user_input.get("retry_error_limit", 5)})

            if "request_duration_error_limit" in user_input and user_input.get(
                    "request_duration_error_limit") is not None:
                updated_config.update(
                    {"request_duration_error_limit": user_input.get("request_duration_error_limit", 3000)})

            if "allowed_difference" in user_input and user_input.get("allowed_difference") is not None:
                updated_config.update({"allowed_difference": user_input.get("allowed_difference", 0)})

            updated_config["removed_states"] = [
                item
                for item in self.config_entry.data.get("states", [])
                if item not in user_input.get("states", [])
            ]

            self.hass.config_entries.async_update_entry(self.config_entry, data=updated_config)

            return self.async_create_entry(title="", data={})

        return self.async_show_form(
            step_id="config",
            data_schema=vol.Schema({
                vol.Optional("states", default=self.config_entry.data.get("states", [])): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        custom_value=True, multiple=True, options=[]
                    )
                ),
                vol.Optional("synced_attributes",
                             default=self.config_entry.data.get("synced_attributes", [
                                 ATTR_COLOR_MODE,
                                 ATTR_COLOR_TEMP_KELVIN,
                                 ATTR_EFFECT,
                                 ATTR_HS_COLOR,
                                 ATTR_RGB_COLOR,
                                 ATTR_RGBW_COLOR,
                                 ATTR_RGBWW_COLOR,
                                 ATTR_XY_COLOR,
                             ])): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        custom_value=True, multiple=True, options=[
                            ATTR_BRIGHTNESS,
                            ATTR_COLOR_MODE,
                            ATTR_COLOR_TEMP_KELVIN,
                            ATTR_EFFECT,
                            ATTR_HS_COLOR,
                            ATTR_RGB_COLOR,
                            ATTR_RGBW_COLOR,
                            ATTR_RGBWW_COLOR,
                            ATTR_XY_COLOR,
                        ]
                    )
                ),
                vol.Optional("force_check_interval",
                             default=self.config_entry.data.get("force_check_interval", 5)): selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        unit_of_measurement="s", min=1, max=86400, step=1
                    )
                ),
                vol.Optional("retry_error_limit",
                             default=self.config_entry.data.get("retry_error_limit", 5)): selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        min=1,
                        max=50,
                        step=1
                    )
                ),
                vol.Optional("request_duration_error_limit",
                             default=self.config_entry.data.get("request_duration_error_limit",
                                                                3000)): selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        unit_of_measurement="ms",
                        min=1,
                        max=86400000,
                        step=1
                    )
                ),
                vol.Optional("allowed_difference",
                             default=self.config_entry.data.get("allowed_difference", 0)): selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        min=0, max=255,
                        step=1
                    )
                )
            }),
            errors=errors,
            last_step=True,
        )


class ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Automation Light."""

    VERSION = 1

    def __init__(self) -> None:
        super().__init__()

        self._attr_name: str | None = None
        self._attr_entity_id: str | None = None
        self._attr_force_check: bool | None = None
        self._attr_force_check_interval: int | None = None
        self._attr_allowed_difference: int | None = None

    @staticmethod
    @callback
    def async_get_options_flow(
            config_entry: ConfigEntry,
    ) -> OptionsFlowHandler:
        """Get the options flow for this handler."""
        return OptionsFlowHandler(config_entry)

    async def async_step_user(
            self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                info = await validate_input(self.hass, user_input)
            except vol.Invalid as err:
                _LOGGER.error(err)
                errors["base"] = "invalid_input"
                errors["message"] = str(err)
            except Exception:  # pylint: disable=broad-except
                _LOGGER.exception("Unexpected exception")
                errors["base"] = "unknown"
            else:
                self._attr_name = user_input["name"]
                self._attr_entity_id = user_input["entity"]
                self._attr_force_check = user_input.get("force_check", True)

                return await self.async_step_states()

        return self.async_show_form(
            step_id="user", data_schema=STEP_USER_DATA_SCHEMA, errors=errors
        )

    async def async_step_states(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        """Handle the states step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            try:
                info = await validate_states_input(self.hass, user_input)
            except vol.Invalid as err:
                _LOGGER.error(err)
                errors["base"] = "invalid_input"
                errors["message"] = str(err)
            except Exception:  # pylint: disable=broad-except
                _LOGGER.exception("Unexpected exception")
                errors["base"] = "unknown"
            else:
                return self.async_create_entry(title=self._attr_name, data={
                    "name": self._attr_name,
                    "entity": self._attr_entity_id,
                    "states": user_input.get("states", []),
                    "synced_attributes": user_input.get("synced_attributes", [
                        ATTR_COLOR_MODE,
                        ATTR_COLOR_TEMP_KELVIN,
                        ATTR_HS_COLOR,
                        ATTR_RGB_COLOR,
                        ATTR_RGBW_COLOR,
                        ATTR_RGBWW_COLOR,
                        ATTR_XY_COLOR,
                    ]),
                    "force_check_interval": user_input.get("force_check_interval", 5),
                    "retry_error_limit": user_input.get("retry_error_limit", 5),
                    "request_duration_error_limit": user_input.get("request_duration_error_limit", 3000),
                    "force_check": self._attr_force_check
                })

        return self.async_show_form(
            step_id="states", data_schema=STEP_STATES_LIGHTS_DATA_SCHEMA, errors=errors
        )
