"""Describe Automatic Light logbook events."""
from __future__ import annotations

from collections.abc import Callable

from homeassistant.components.logbook import LOGBOOK_ENTRY_MESSAGE, LOGBOOK_ENTRY_NAME, LOGBOOK_ENTRY_ICON, \
    LOGBOOK_ENTRY_ENTITY_ID
from homeassistant.components.logbook.const import LOGBOOK_ENTRY_STATE
from homeassistant.const import ATTR_NAME, ATTR_ENTITY_ID
from homeassistant.core import Event, HomeAssistant, callback
from .const import DOMAIN, EVENT_STATE_CHANGED, ATTR_STATE_NAME, ATTR_APPLY_TRANSITION, ATTR_MODE_NAME, \
    EVENT_MODE_CHANGED


@callback
def async_describe_events(
        hass: HomeAssistant,
        async_describe_event: Callable[[str, str, Callable[[Event], dict]], None],
) -> None:
    """Describe logbook events."""

    @callback
    def async_describe_state_change_event(event: Event) -> dict[str, str]:
        state_name = event.data[ATTR_STATE_NAME]
        entity_id = event.data[ATTR_ENTITY_ID]
        entity_name = event.data[ATTR_NAME]
        apply_transition = event.data[ATTR_APPLY_TRANSITION]

        return {
            LOGBOOK_ENTRY_NAME: entity_name,
            LOGBOOK_ENTRY_ICON: "mdi:lightbulb-auto-outline",
            LOGBOOK_ENTRY_ENTITY_ID: entity_id,
            LOGBOOK_ENTRY_STATE: state_name,
            LOGBOOK_ENTRY_MESSAGE: (
                f"State changed to \"{state_name}\"{f' with transition' if apply_transition else ''}"
            ),
        }

    @callback
    def async_describe_mode_change_event(event: Event) -> dict[str, str]:
        mode_name = event.data[ATTR_MODE_NAME]
        entity_id = event.data[ATTR_ENTITY_ID]
        entity_name = event.data[ATTR_NAME]

        return {
            LOGBOOK_ENTRY_NAME: entity_name,
            LOGBOOK_ENTRY_ICON: "mdi:lightbulb-auto-outline",
            LOGBOOK_ENTRY_ENTITY_ID: entity_id,
            LOGBOOK_ENTRY_MESSAGE: (
                f"Mode changed to \"{mode_name}\""
            ),
        }

    async_describe_event(DOMAIN, EVENT_MODE_CHANGED, async_describe_mode_change_event)
    async_describe_event(DOMAIN, EVENT_STATE_CHANGED, async_describe_state_change_event)
