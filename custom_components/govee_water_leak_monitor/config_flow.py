"""Config and options flows for Govee Water Leak Monitor."""
from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import (
    CONF_EMAIL_TARGETS,
    CONF_MOBILE_TARGETS,
    CONF_REMINDER_INTERVAL,
    CONF_TOPIC_PREFIX,
    DEFAULT_OPTIONS,
    DOMAIN,
)
from .topics import InvalidTopicPrefix, validate_topic_prefix


class GoveeWaterLeakMonitorConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Create the integration; Govee sensors are discovered automatically."""

    VERSION = 2

    async def async_step_user(self, user_input: dict[str, Any] | None = None):
        """Require MQTT and create a single integration entry."""
        if self._async_current_entries():
            return self.async_abort(reason="already_configured")
        if "mqtt" not in self.hass.config.components:
            return self.async_abort(reason="mqtt_not_loaded")
        if user_input is not None:
            return self.async_create_entry(
                title="Govee Water Leak Monitor", data={}, options=dict(DEFAULT_OPTIONS)
            )
        return self.async_show_form(step_id="user", data_schema=vol.Schema({}))

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return GoveeWaterLeakMonitorOptionsFlow()


class GoveeWaterLeakMonitorOptionsFlow(config_entries.OptionsFlowWithReload):
    """Manage settings and send a test notification."""

    @property
    def options(self) -> dict[str, Any]:
        return {**DEFAULT_OPTIONS, **self.config_entry.options}

    async def async_step_init(self, user_input=None):
        return self.async_show_menu(
            step_id="init", menu_options=["settings", "test_notification"]
        )

    async def async_step_test_notification(self, user_input=None):
        """Send a test message to the saved notification targets."""
        coordinator = self.hass.data.get(DOMAIN, {}).get(self.config_entry.entry_id)
        if coordinator is None:
            return self.async_abort(reason="not_loaded")
        total = coordinator.notification_target_count()
        if total == 0:
            return self.async_abort(reason="no_notification_targets")
        sent = await coordinator.async_test_notifications()
        return self.async_abort(
            reason="test_notification_sent" if sent == total else "test_notification_failed",
            description_placeholders={"sent": str(sent), "total": str(total)},
        )

    async def async_step_settings(self, user_input=None):
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                topic_prefix = validate_topic_prefix(user_input.get(CONF_TOPIC_PREFIX, ""))
            except InvalidTopicPrefix:
                errors[CONF_TOPIC_PREFIX] = "invalid_topic_prefix"
            else:
                options = dict(self.options)
                options.update(user_input)
                options[CONF_TOPIC_PREFIX] = topic_prefix
                options[CONF_EMAIL_TARGETS] = self._as_list(user_input.get(CONF_EMAIL_TARGETS, []))
                options[CONF_MOBILE_TARGETS] = self._as_list(user_input.get(CONF_MOBILE_TARGETS, []))
                return self.async_create_entry(title="", data=options)

        current = {**self.options, **(user_input or {})}
        schema = vol.Schema({
            vol.Required(
                CONF_REMINDER_INTERVAL,
                default=current[CONF_REMINDER_INTERVAL],
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=1, max=1440, step=1, mode=selector.NumberSelectorMode.BOX
                )
            ),
            vol.Optional(
                CONF_EMAIL_TARGETS,
                default=self._as_list(current[CONF_EMAIL_TARGETS]),
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="notify", integration="smtp", multiple=True)
            ),
            vol.Optional(
                CONF_MOBILE_TARGETS,
                default=self._as_list(current[CONF_MOBILE_TARGETS]),
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=self._mobile_notify_options(),
                    multiple=True,
                    custom_value=True,
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            ),
            vol.Required(
                CONF_TOPIC_PREFIX,
                default=current[CONF_TOPIC_PREFIX],
            ): selector.TextSelector(),
        })
        return self.async_show_form(step_id="settings", data_schema=schema, errors=errors)

    @staticmethod
    def _as_list(value):
        """Normalize legacy comma/newline-separated target settings."""
        if isinstance(value, str):
            return [part.strip() for part in value.replace("\n", ",").split(",") if part.strip()]
        return list(value or [])

    def _mobile_notify_options(self):
        """Return currently registered notify services for the dropdown."""
        services = self.hass.services.async_services().get("notify", {})
        return [
            {"value": f"notify.{name}", "label": f"notify.{name}"}
            for name in sorted(services)
            if name not in {"send_message", "notify"}
        ]
