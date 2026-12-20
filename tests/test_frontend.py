"""Lovelace resource registration tests."""
from types import SimpleNamespace

from custom_components.govee_water_leak_monitor.frontend import (
    RESOURCE_URL,
    async_register_lovelace_resource,
)


class FakeStorageResources:
    """Mimics ResourceStorageCollection's lazy loading."""

    def __init__(self, items):
        self.loaded = False
        self._stored = items
        self._items = []
        self.created = []
        self.updated = []

    async def async_get_info(self):
        self.loaded = True
        self._items = list(self._stored)
        return {"resources": len(self._items)}

    def async_items(self):
        return self._items

    async def async_create_item(self, data):
        assert self.loaded
        self.created.append(data)

    async def async_update_item(self, item_id, data):
        assert self.loaded
        self.updated.append((item_id, data))


async def test_creates_resource_when_not_yet_loaded(hass):
    resources = FakeStorageResources([])
    hass.data["lovelace"] = SimpleNamespace(resource_mode="storage", resources=resources)
    await async_register_lovelace_resource(hass)
    assert resources.created == [{"res_type": "module", "url": RESOURCE_URL}]


async def test_updates_existing_resource_version(hass):
    resources = FakeStorageResources(
        [{"id": "abc", "url": "/govee_water_leak_monitor/govee-water-leak-card.js?v=0.3.13"}]
    )
    hass.data["lovelace"] = SimpleNamespace(resource_mode="storage", resources=resources)
    await async_register_lovelace_resource(hass)
    assert resources.created == []
    assert resources.updated == [("abc", {"res_type": "module", "url": RESOURCE_URL})]


async def test_yaml_mode_is_left_alone(hass, caplog):
    resources = FakeStorageResources([])
    hass.data["lovelace"] = SimpleNamespace(resource_mode="yaml", resources=resources)
    await async_register_lovelace_resource(hass)
    assert resources.created == []
    assert "YAML mode" in caplog.text
