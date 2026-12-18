"""Fixtures for Govee Water Leak Monitor tests."""
from __future__ import annotations

import json
from unittest.mock import patch

import pytest
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_mqtt_message,
)

from custom_components.govee_water_leak_monitor.const import DEFAULT_OPTIONS, DOMAIN


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Enable loading the custom integration."""
    return


@pytest.fixture
def expected_lingering_timers() -> bool:
    """MQTT's client keeps a periodic housekeeping timer after the test."""
    return True


@pytest.fixture(autouse=True)
def entity_registry_wait_loaded_shim():
    """The test harness pins an HA release older than the 2026.11 minimum.

    EntityRegistry.async_wait_loaded (HA 2026.11+) is the only API missing
    from it; in tests the registry is already loaded, so a no-op suffices.
    """
    from homeassistant.helpers.entity_registry import EntityRegistry

    if hasattr(EntityRegistry, "async_wait_loaded"):
        yield
        return

    async def _loaded(self):
        return None

    EntityRegistry.async_wait_loaded = _loaded
    try:
        yield
    finally:
        del EntityRegistry.async_wait_loaded


@pytest.fixture(autouse=True)
def fast_retain_probe():
    """Make the retain probe fast enough for tests."""
    with (
        patch("custom_components.govee_water_leak_monitor.coordinator.RETAIN_PROBE_DELAY", 0),
        patch("custom_components.govee_water_leak_monitor.coordinator.RETAIN_PROBE_TIMEOUT", 0.3),
    ):
        yield


@pytest.fixture
def no_frontend():
    """Skip the HTTP/Lovelace card registration (covered by its own tests)."""
    with (
        patch("custom_components.govee_water_leak_monitor.async_register_static_card"),
        patch("custom_components.govee_water_leak_monitor.async_register_lovelace_resource"),
    ):
        yield


def discovery_payload(state_topic: str, sensor: str = "123") -> str:
    """rtl_433_mqtt_hass-style discovery config for a Govee-Water moisture sensor."""
    return json.dumps({
        "device_class": "moisture",
        "name": "Water Sensor",
        "state_topic": state_topic,
        "payload_on": "1",
        "payload_off": "0",
        "unique_id": f"Govee-Water-{sensor}-moisture",
        "device": {
            "identifiers": [f"Govee-Water-{sensor}"],
            "name": f"Govee-Water-{sensor}",
            "model": "Govee-Water",
            "manufacturer": "rtl_433",
        },
    })


async def setup_integration(hass, options=None):
    """Add and set up the integration config entry."""
    hass.config.components.add("http")
    # Always loaded by Home Assistant core outside tests.
    assert await async_setup_component(hass, "persistent_notification", {})
    entry = MockConfigEntry(
        domain=DOMAIN, version=2, data={}, options={**DEFAULT_OPTIONS, **(options or {})}
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def discover(hass, state_topic: str, sensor: str = "123") -> None:
    """Publish the retained discovery config and let both sides process it."""
    async_fire_mqtt_message(
        hass,
        f"homeassistant/binary_sensor/Govee-Water-{sensor}/Govee-Water-{sensor}-moisture/config",
        discovery_payload(state_topic, sensor),
        retain=True,
    )
    await hass.async_block_till_done()
