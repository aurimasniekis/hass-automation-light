"""Constants for the Automation Light integration."""
import logging

from enum import StrEnum

DOMAIN = "automation_light"

MANUFACTURER = "Thruster Industries"

_LOGGER = logging.getLogger(__package__)


SERVICE_TURN_ON = "turn_on"
SERVICE_TURN_OFF = "turn_off"
SERVICE_MULTI_REGISTER = "register_multiple"
SERVICE_APPLY_STATE = "apply_state"
SERVICE_CHANGE_MODE = "change_mode"
SERVICE_UPDATE_SETTINGS = "update_settings"

ATTR_STATE_NAME = "state_name"
ATTR_MODE_NAME = "mode_name"
ATTR_APPLY_TRANSITION = "apply_transition"

EVENT_STATE_CHANGED = "automation_light.state_changed"
EVENT_MODE_CHANGED = "automation_light.mode_changed"


class EntryType(StrEnum):
    CHANGE_RETRIES_ERROR_COUNT = "change_retries_error_count"
    CHANGE_DURATION_ERROR_COUNT = "change_duration_error_count"
    FORCE_CHECK = "force_check"
    CHANGE_DURATION = "change_duration"
    CHANGE_RETRIES = "change_retries"
    LIGHT = "light"
    LIGHT_ON = "light_on"
    MODE = "mode"
