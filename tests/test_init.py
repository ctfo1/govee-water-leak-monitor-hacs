"""End-to-end tests with Home Assistant and a mocked MQTT client."""
from __future__ import annotations

import asyncio

from homeassistant.components import persistent_notification
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from pytest_homeassistant_custom_component.common import async_fire_mqtt_message

from custom_components.govee_water_leak_monitor.const import DOMAIN

from .conftest import discover, setup_integration

STATE = "rtl_433/pi/devices/Govee-Water/123/detect_wet"
BASE = "rtl_433/pi/devices/Govee-Water/123"


def _coordinator(hass, entry):
    return hass.data[DOMAIN][entry.entry_id]


async def _wait_for(predicate, timeout=2.0):
    loop = asyncio.get_running_loop()
    end = loop.time() + timeout
    while not predicate():
        assert loop.time() < end, "condition not reached"
        await asyncio.sleep(0.01)


async def test_discovery_and_leak_flow(hass, mqtt_mock, no_frontend):
    entry = await setup_integration(hass)
    await discover(hass, STATE)
    registry = er.async_get(hass)
    ours = [e for e in registry.entities.values() if e.platform == DOMAIN]
    assert {e.translation_key for e in ours} >= {"leak_acknowledged", "reset_to_dry", "last_wet_event"}
    source = next(e for e in registry.entities.values() if e.platform == "mqtt")
    assert all(e.device_id == source.device_id for e in ours)

    async_fire_mqtt_message(hass, STATE, "1")
    await hass.async_block_till_done()
    coordinator = _coordinator(hass, entry)
    assert coordinator.sensor_state("pi_123")["active"] is True
    notifications = persistent_notification._async_get_or_create_notifications(hass)
    assert "govee_water_leak_pi_123" in notifications
    # The persistent notification alone counts as a notification.
    assert coordinator.sensor_state("pi_123")["last_notification"] is not None
    switch = next(e.entity_id for e in ours if e.translation_key == "leak_acknowledged")
    assert hass.states.get(switch).state == "off"

    await hass.services.async_call("switch", "turn_on", {"entity_id": switch}, blocking=True)
    await hass.async_block_till_done()
    assert hass.states.get(switch).state == "on"
    assert "govee_water_leak_pi_123" not in persistent_notification._async_get_or_create_notifications(hass)


async def test_repeated_discovery_does_not_duplicate_entities(hass, mqtt_mock, no_frontend):
    await setup_integration(hass)
    await discover(hass, STATE)
    await discover(hass, STATE)
    await discover(hass, STATE)
    registry = er.async_get(hass)
    switches = [e for e in registry.entities.values() if e.platform == DOMAIN and e.domain == "switch"]
    assert len(switches) == 1


async def test_custom_topic_prefix(hass, mqtt_mock, no_frontend):
    entry = await setup_integration(hass, {"topic_prefix": "home/rtl433/devices"})
    state = "home/rtl433/devices/Govee-Water/5/detect_wet"
    await discover(hass, state, sensor="5")
    coordinator = _coordinator(hass, entry)
    assert list(coordinator.discovered) == ["home_rtl433_devices_5"]
    async_fire_mqtt_message(hass, state, "1")
    await hass.async_block_till_done()
    assert coordinator.sensor_state("home_rtl433_devices_5")["active"] is True


async def test_default_prefix_ignores_other_topics(hass, mqtt_mock, no_frontend):
    entry = await setup_integration(hass, {"topic_prefix": "home/rtl433/devices"})
    await discover(hass, STATE)  # default-layout topic does not match the prefix
    assert _coordinator(hass, entry).discovered == {}


async def test_retain_probe_passes_when_broker_replays_payload(hass, mqtt_mock, no_frontend):
    entry = await setup_integration(hass)
    await discover(hass, STATE)
    coordinator = _coordinator(hass, entry)
    async_fire_mqtt_message(hass, f"{BASE}/time", "2026-12-18 10:00:00")
    await _wait_for(lambda: "pi" in coordinator._retain_probing)
    await asyncio.sleep(0.05)  # probe subscription registered
    async_fire_mqtt_message(hass, f"{BASE}/time", "2026-12-18 10:00:00", retain=True)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert coordinator._retain_ok == {"pi": True}
    assert not ir.async_get(hass).async_get_issue(DOMAIN, "rtl433_no_retain_pi")


async def test_retain_probe_raises_issue_without_replay(hass, mqtt_mock, no_frontend):
    entry = await setup_integration(hass)
    await discover(hass, STATE)
    coordinator = _coordinator(hass, entry)
    async_fire_mqtt_message(hass, f"{BASE}/time", "2026-12-18 10:00:00")
    await hass.async_block_till_done(wait_background_tasks=True)
    assert coordinator._retain_ok == {"pi": False}
    issue = ir.async_get(hass).async_get_issue(DOMAIN, "rtl433_no_retain_pi")
    assert issue is not None
    assert issue.translation_placeholders["instance"] == "pi"

    # No new probe for an hour, so live traffic does not spawn probe tasks.
    async_fire_mqtt_message(hass, f"{BASE}/time", "2026-12-18 10:00:30")
    await hass.async_block_till_done()
    assert "pi" not in coordinator._retain_probing


async def test_retain_probe_rejects_stale_retained_payload(hass, mqtt_mock, no_frontend):
    entry = await setup_integration(hass)
    await discover(hass, STATE)
    coordinator = _coordinator(hass, entry)
    async_fire_mqtt_message(hass, f"{BASE}/time", "2026-12-18 10:00:00")
    await _wait_for(lambda: "pi" in coordinator._retain_probing)
    await asyncio.sleep(0.05)
    async_fire_mqtt_message(hass, f"{BASE}/time", "2025-01-01 00:00:00", retain=True)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert coordinator._retain_ok == {"pi": False}


async def test_retain_probe_ignores_reset_to_dry_fields(hass, mqtt_mock, no_frontend):
    entry = await setup_integration(hass)
    await discover(hass, STATE)
    coordinator = _coordinator(hass, entry)
    async_fire_mqtt_message(hass, STATE, "1")
    async_fire_mqtt_message(hass, f"{BASE}/event", "Leak")
    await hass.async_block_till_done(wait_background_tasks=True)
    assert coordinator._retain_ok == {}
    assert not coordinator._retain_probing


async def test_reminders_do_not_pile_up(hass, mqtt_mock, no_frontend):
    entry = await setup_integration(hass)
    await discover(hass, STATE)
    coordinator = _coordinator(hass, entry)
    async_fire_mqtt_message(hass, STATE, "1")
    await hass.async_block_till_done()

    release = asyncio.Event()
    calls = 0

    async def slow_show_alert(item, generation=None):
        nonlocal calls
        calls += 1
        await release.wait()

    coordinator._async_show_alert = slow_show_alert
    await coordinator._async_reminder_tick(None)
    await coordinator._async_reminder_tick(None)
    await coordinator._async_reminder_tick(None)
    await _wait_for(lambda: calls == 1)
    assert coordinator._reminder_pending == {"pi_123"}
    release.set()
    await hass.async_block_till_done()
    assert calls == 1
    assert coordinator._reminder_pending == set()


async def test_unload_and_remove_clears_issues(hass, mqtt_mock, no_frontend):
    entry = await setup_integration(hass)
    await discover(hass, STATE)
    async_fire_mqtt_message(hass, f"{BASE}/time", "t1")
    await hass.async_block_till_done(wait_background_tasks=True)
    assert ir.async_get(hass).async_get_issue(DOMAIN, "rtl433_no_retain_pi")
    assert await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert not ir.async_get(hass).async_get_issue(DOMAIN, "rtl433_no_retain_pi")


async def test_upgrade_removes_old_test_notification_buttons(hass, mqtt_mock, no_frontend):
    registry = er.async_get(hass)
    stale = registry.async_get_or_create(
        "button", DOMAIN, "pi_123_test_notification", suggested_object_id="old_test"
    )
    await setup_integration(hass)
    assert registry.async_get(stale.entity_id) is None
