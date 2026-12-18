"""rtl_433 MQTT topic matching built from the configurable topic prefix."""
from __future__ import annotations

import re
from dataclasses import dataclass

from .const import GOVEE_MODEL


class InvalidTopicPrefix(ValueError):
    """The configured topic prefix is not a valid MQTT topic filter prefix."""


def validate_topic_prefix(prefix: str) -> str:
    """Return the normalized prefix or raise InvalidTopicPrefix.

    The prefix is an MQTT topic filter that may contain single-level "+"
    wildcards. Multi-level "#" wildcards are not allowed because the Govee
    model, sensor ID and field segments must follow the prefix.
    """
    prefix = str(prefix or "").strip()
    if not prefix:
        raise InvalidTopicPrefix("empty")
    if prefix.startswith("/") or prefix.endswith("/"):
        raise InvalidTopicPrefix("slash")
    if "#" in prefix:
        raise InvalidTopicPrefix("hash")
    for segment in prefix.split("/"):
        if not segment:
            raise InvalidTopicPrefix("empty_segment")
        if "+" in segment and segment != "+":
            raise InvalidTopicPrefix("partial_wildcard")
    return prefix


@dataclass(frozen=True)
class TopicMatch:
    """A parsed rtl_433 Govee-Water topic."""

    instance_id: str
    sensor_number: str
    field: str


class TopicScheme:
    """Match and build rtl_433 Govee-Water topics for one prefix."""

    def __init__(self, prefix: str) -> None:
        self.prefix = validate_topic_prefix(prefix)
        segments = self.prefix.split("/")
        self._has_wildcards = "+" in segments
        pattern = "/".join(
            "([^/]+)" if segment == "+" else re.escape(segment) for segment in segments
        )
        model = re.escape(GOVEE_MODEL)
        self._field_re = re.compile(rf"^{pattern}/{model}/([^/]+)/([^/]+)$")
        self.subscription = f"{self.prefix}/{GOVEE_MODEL}/+/+"

    def _instance_id(self, captures: tuple[str, ...]) -> str:
        # With the default prefix (rtl_433/+/devices) the instance ID is the
        # rtl_433 hostname segment, as in earlier releases, so sensor keys and
        # entity unique IDs are unchanged. A prefix without wildcards
        # identifies a single rtl_433 instance; use the prefix itself.
        return "_".join(captures) if self._has_wildcards else self.prefix

    def match(self, topic: str) -> TopicMatch | None:
        """Parse <prefix>/Govee-Water/<sensor>/<field>."""
        found = self._field_re.match(topic)
        if not found:
            return None
        groups = found.groups()
        *captures, sensor_number, field = groups
        return TopicMatch(self._instance_id(tuple(captures)), sensor_number, field)

    def match_state_topic(self, topic: str) -> TopicMatch | None:
        """Parse a detect_wet state topic from MQTT discovery."""
        parsed = self.match(topic)
        if parsed is None or parsed.field != "detect_wet":
            return None
        return parsed
