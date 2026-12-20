"""Tests for topic prefix parsing."""
import pytest

from custom_components.govee_water_leak_monitor.topics import (
    InvalidTopicPrefix,
    TopicScheme,
    validate_topic_prefix,
)


def test_default_prefix_matches_previous_behaviour():
    scheme = TopicScheme("rtl_433/+/devices")
    assert scheme.subscription == "rtl_433/+/devices/Govee-Water/+/+"
    match = scheme.match("rtl_433/pi/devices/Govee-Water/123/detect_wet")
    assert (match.instance_id, match.sensor_number, match.field) == ("pi", "123", "detect_wet")
    assert scheme.match_state_topic("rtl_433/pi/devices/Govee-Water/123/detect_wet")
    assert scheme.match_state_topic("rtl_433/pi/devices/Govee-Water/123/time") is None
    assert scheme.match("rtl_433/pi/devices/Acurite/123/detect_wet") is None
    assert scheme.match("other/pi/devices/Govee-Water/123/time") is None


def test_literal_and_multi_wildcard_prefixes():
    literal = TopicScheme("home/rtl433/devices")
    assert literal.match("home/rtl433/devices/Govee-Water/5/time").instance_id == "home/rtl433/devices"
    multi = TopicScheme("sdr/+/+/devices")
    assert multi.match("sdr/site/host/devices/Govee-Water/5/time").instance_id == "site_host"


def test_prefix_regex_special_characters_are_literal():
    scheme = TopicScheme("rtl.433/+/devices")
    assert scheme.match("rtlX433/pi/devices/Govee-Water/1/time") is None
    assert scheme.match("rtl.433/pi/devices/Govee-Water/1/time")


@pytest.mark.parametrize(
    "prefix", ["", " ", "/rtl_433", "rtl_433/", "rtl_433/#", "rtl_433//devices", "rtl_433/a+/devices"]
)
def test_invalid_prefixes(prefix):
    with pytest.raises(InvalidTopicPrefix):
        validate_topic_prefix(prefix)
