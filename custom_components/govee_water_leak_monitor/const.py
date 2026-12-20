"""Constants for Govee Water Leak Monitor."""
DOMAIN = "govee_water_leak_monitor"
PLATFORMS = ["sensor", "button", "switch"]

CONF_REMINDER_INTERVAL = "reminder_interval"
CONF_EMAIL_TARGETS = "email_targets"
CONF_MOBILE_TARGETS = "mobile_targets"
CONF_TOPIC_PREFIX = "topic_prefix"

DEFAULT_REMINDER_INTERVAL = 10
# rtl_433's default device topic is rtl_433/<hostname>/devices[/type][/model]...
# Sensor topics are matched as <prefix>/Govee-Water/<id>/<field>. MQTT "+"
# wildcards in the prefix identify the rtl_433 instance.
DEFAULT_TOPIC_PREFIX = "rtl_433/+/devices"
GOVEE_MODEL = "Govee-Water"

STORAGE_VERSION = 1
STORAGE_KEY = f"{DOMAIN}_state"
SIGNAL_UPDATE = f"{DOMAIN}_update"

# Repairs issue raised when an rtl_433 instance does not retain its messages.
ISSUE_NO_RETAIN = "rtl433_no_retain"
# Fields published only by rtl_433 (never by Reset to Dry). A retained copy of
# one of these proves that rtl_433 itself publishes with retain enabled.
RTL433_ONLY_FIELDS_EXCLUDED = {"detect_wet", "event"}
# Preferred probe field: its payload changes on every packet, so a matching
# retained copy cannot be a stale leftover.
RETAIN_PROBE_PREFERRED_FIELD = "time"
RETAIN_PROBE_DELAY = 2.0
RETAIN_PROBE_TIMEOUT = 10.0

DEFAULT_OPTIONS = {
    CONF_REMINDER_INTERVAL: DEFAULT_REMINDER_INTERVAL,
    CONF_EMAIL_TARGETS: [],
    CONF_MOBILE_TARGETS: [],
    CONF_TOPIC_PREFIX: DEFAULT_TOPIC_PREFIX,
}
