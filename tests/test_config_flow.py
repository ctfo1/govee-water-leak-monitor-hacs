"""Options flow tests."""
from homeassistant.data_entry_flow import FlowResultType

from .conftest import setup_integration


async def test_options_topic_prefix_validation(hass, mqtt_mock, no_frontend):
    entry = await setup_integration(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "settings"

    base = {"reminder_interval": 10, "email_targets": [], "mobile_targets": []}
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {**base, "topic_prefix": "rtl_433/#"}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"topic_prefix": "invalid_topic_prefix"}

    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {**base, "topic_prefix": " home/rtl433/devices "}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options["topic_prefix"] == "home/rtl433/devices"
