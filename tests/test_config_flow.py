"""Options flow tests."""
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import async_mock_service

from custom_components.govee_water_leak_monitor.const import DOMAIN

from .conftest import discover, setup_integration

STATE = "rtl_433/pi/devices/Govee-Water/123/detect_wet"


async def _open_menu_step(hass, entry, step):
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.MENU
    assert result["menu_options"] == ["settings", "test_notification"]
    return await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": step}
    )


async def test_options_topic_prefix_validation(hass, mqtt_mock, no_frontend):
    entry = await setup_integration(hass)
    result = await _open_menu_step(hass, entry, "settings")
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


async def test_test_notification_sends_to_all_targets(hass, mqtt_mock, no_frontend):
    email = async_mock_service(hass, "notify", "send_message")
    phone = async_mock_service(hass, "notify", "mobile_app_phone")
    entry = await setup_integration(hass, {
        "email_targets": ["notify.smtp"],
        "mobile_targets": ["notify.mobile_app_phone"],
    })
    options_before = dict(entry.options)

    result = await _open_menu_step(hass, entry, "test_notification")
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "test_notification_sent"
    assert len(email) == 1 and email[0].data["entity_id"] in ("notify.smtp", ["notify.smtp"])
    assert len(phone) == 1 and "Test" in phone[0].data["title"]
    # Running the test does not change or reload the saved settings.
    assert dict(entry.options) == options_before


async def test_test_notification_without_targets(hass, mqtt_mock, no_frontend):
    entry = await setup_integration(hass)
    result = await _open_menu_step(hass, entry, "test_notification")
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "no_notification_targets"


async def test_no_per_sensor_test_notification_button(hass, mqtt_mock, no_frontend):
    await setup_integration(hass)
    await discover(hass, STATE)
    registry = er.async_get(hass)
    buttons = {
        e.translation_key for e in registry.entities.values()
        if e.platform == DOMAIN and e.domain == "button"
    }
    assert buttons == {"reset_to_dry"}
