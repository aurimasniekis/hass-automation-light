import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback, HomeAssistant, ServiceCall, SupportsResponse, ServiceResponse
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import config_validation as cv
from .config_flow import STEP_STATES_LIGHTS_DATA_SCHEMA
from .const import DOMAIN, SERVICE_MULTI_REGISTER

USER_STEP_KEYS = ("name", "entity")

REGISTER_ENTRY_SCHEMA = vol.Schema(
    {
        vol.Required("name"): cv.string,
        vol.Required("entity"): cv.entity_id,
    },
    # Any other keys are passed to the "states" step (states, force_check, ...).
    extra=vol.ALLOW_EXTRA,
)


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Create and register services for the Automation Light integration."""
    if hass.services.has_service(DOMAIN, SERVICE_MULTI_REGISTER):
        return

    async def _async_register_one(entry: dict) -> dict:
        user_input = {k: entry[k] for k in USER_STEP_KEYS}
        states_input = {k: v for k, v in entry.items() if k not in USER_STEP_KEYS}

        try:
            states_input = STEP_STATES_LIGHTS_DATA_SCHEMA(states_input)
        except vol.Invalid as err:
            return {"success": False, "error": str(err)}

        flow = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}, data=user_input
        )

        # The config flow has two steps: "user" (name + light) and "states".
        if flow["type"] == FlowResultType.FORM and flow["step_id"] == "states":
            flow = await hass.config_entries.flow.async_configure(
                flow["flow_id"], user_input=states_input
            )

        if flow["type"] == FlowResultType.CREATE_ENTRY:
            return {"success": True, "entry_id": flow["result"].entry_id}

        if flow["type"] == FlowResultType.FORM:
            hass.config_entries.flow.async_abort(flow["flow_id"])

        return {"success": False, "error": flow.get("errors") or flow.get("reason")}

    async def _async_register_multiple(call: ServiceCall) -> ServiceResponse:
        return {
            "results": {
                entry["name"]: await _async_register_one(entry)
                for entry in call.data["entries"]
            }
        }

    hass.services.async_register(
        domain=DOMAIN,
        service=SERVICE_MULTI_REGISTER,
        service_func=_async_register_multiple,
        supports_response=SupportsResponse.ONLY,
        schema=vol.Schema({vol.Required("entries"): [REGISTER_ENTRY_SCHEMA]}),
    )
