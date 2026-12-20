# Govee Water Leak Monitor

Home Assistant custom integration for Govee Water sensors decoded by [rtl_433](https://github.com/merbanan/rtl_433) and published through Home Assistant MQTT.

## Features

- Automatically discovers rtl_433 `Govee-Water` sensors through Home Assistant MQTT discovery.
- Adds monitor entities to the existing rtl_433 MQTT device; it does not create a separate device.
- Uses the existing rtl_433 moisture binary sensor / `detect_wet` MQTT state as the authoritative wet/dry condition.
- Sends notifications when a new continuous leak episode starts and supports reminders and acknowledgment.
- Repeated live `detect_wet=1` packets update Last Wet Event without generating duplicate initial alerts.
- Retained MQTT messages are ignored except `detect_wet`, which restores the current Wet/Dry state.
- Provides a Leak Acknowledged switch and Reset to Dry button.
- Reset to Dry publishes retained `detect_wet=0` and retained `event=HA Button Press` to the sensor's actual rtl_433 MQTT topics.
- Exposes Last Wet Event, Last Leak Started, Last Battery Report, Last Notification, and Last Event as integration entities.
- Does not duplicate battery percentage, battery voltage, or signal diagnostics already supplied by rtl_433.
- Reads the existing MQTT device's current name and assigned area for notifications.
- If the MQTT device is deleted, monitor entities become unavailable. Rediscovery reattaches them without losing monitor state or settings.
- Includes a standalone Lovelace card with automatic discovery of related monitor entities and battery level; sensor names link to their Home Assistant device pages.

## Requirements

- Home Assistant 2026.11.0 or newer.
- Home Assistant MQTT integration configured and running.
- rtl_433 publishes topics in the form `<prefix>/Govee-Water/<sensor_id>/<field>`. The prefix defaults to `rtl_433/+/devices` (rtl_433's default device topic) and can be changed in the integration options; see [MQTT topic prefix](#mqtt-topic-prefix).
- rtl_433 publishes its MQTT messages with **retain** enabled; see [rtl_433 retain requirement](#rtl_433-retain-requirement).
- MQTT discovery for the moisture entity identifies the device with `manufacturer: rtl_433`, `model: Govee-Water`, and a device identifier.

### rtl_433 retain requirement

Reset to Dry publishes a retained `detect_wet=0`, so that a stale retained wet state is not restored after a restart. This is only safe if rtl_433 also retains its own messages, so that every real wet report replaces the retained dry state. Enable retain in rtl_433's MQTT output:

```
rtl_433 -F mqtt://HOST:1883,retain=1
```

or, in `rtl_433.conf`:

```
output mqtt://HOST:1883,retain=1
```

Without retain, a leak reported after a Reset to Dry is not stored by the broker. When Home Assistant restarts or reconnects to MQTT, it receives the old retained dry state and the active leak alert is cleared.

The integration checks this automatically. After the first live message from each rtl_433 instance, it makes a one-off MQTT subscription to that message's topic: the broker replays a copy only if rtl_433 retained it, and the copy must match the payload just received. If no copy arrives, a warning appears in **Settings → System → Repairs** naming the rtl_433 instance. After you enable retain, the check runs again within an hour of the next sensor report (or at the next restart) and the warning clears.

### MQTT topic prefix

The **rtl_433 device topic prefix** option is everything before `/Govee-Water/<sensor_id>/<field>`. Use `+` as a single-level wildcard; `#` is not allowed.

| rtl_433 topic | Prefix |
|---|---|
| `rtl_433/<hostname>/devices/Govee-Water/<id>/detect_wet` (default) | `rtl_433/+/devices` |
| `home/rtl433/devices/Govee-Water/<id>/detect_wet` | `home/rtl433/devices` |
| `sdr/<site>/<hostname>/devices/Govee-Water/<id>/detect_wet` | `sdr/+/+/devices` |

The values matched by `+` identify the rtl_433 instance; with no wildcard, the prefix itself does. Monitor entities are keyed by instance and sensor ID, so changing the prefix in a way that changes the instance (for example from `rtl_433/+/devices` to `rtl_433/pi/devices`) creates new monitor entities; remove the old, unavailable ones afterwards.

## Installation

### HACS

1. Add this repository as a custom repository in HACS (Integration category), if it is not already added.
2. Install **Govee Water Leak Monitor**.
3. Restart Home Assistant.
4. Add the integration if it is not already configured.
5. Configure notification targets, reminder frequency, and (if needed) the MQTT topic prefix in the integration options (the gear icon on the integration page, then **Settings**). Choose **Send test notification** from the same menu to check your targets; the test goes to every saved email and mobile target and does not change any leak state.

### Manual

1. Copy `custom_components/govee_water_leak_monitor` into your Home Assistant `custom_components` directory.
2. Restart Home Assistant.
3. Add the integration if it is not already configured.

## Lovelace card

The integration includes a standalone Lovelace card (no Mushroom, stack-in-card, card-mod, or other custom-card dependencies). In the default storage-mode dashboard configuration, the integration serves and registers the card automatically. If Lovelace is configured in YAML mode, add this resource manually:

```yaml
url: /govee_water_leak_monitor/govee-water-leak-card.js?v=0.3.14
type: module
```

Add a single card to display all discovered Govee leak monitors, each in its own compact section:

```yaml
type: custom:govee-water-leak-card
```

The card displays the existing rtl_433 device name (without the moisture entity's trailing “Water Sensor” label), wet/dry state, water-last-detected time (only after a wet report has been received), and battery level when known. While wet, it displays the acknowledgment and Reset to Dry controls. It intentionally omits diagnostic timestamp details. The card automatically discovers the integration-managed moisture sensors and their related battery, acknowledgment, and reset entities, matching the integration's entities by role so that renaming them does not affect the card. No per-sensor selection is required.

## Entity behavior

| Entity | Meaning |
|---|---|
| Existing rtl_433 Water Sensor | Authoritative wet/dry state |
| Leak Acknowledged | Toggle acknowledgment for the current active leak |
| Last Wet Event | Timestamp of the most recent live `detect_wet=1` report; retained state restoration does not change it |
| Last Leak Started | Timestamp when the most recent continuous leak episode began; retained after dry and replaced when a new leak episode starts |
| Last Battery Report | Timestamp of the most recent live `event=Battery Report` message, using Home Assistant message-receipt time |
| Last Notification | Timestamp of the most recent leak notification. A Home Assistant persistent notification counts, so this updates even when no email or mobile targets are configured; it also updates for each email or mobile notification sent successfully |
| Last Event | Most recent live event label, timestamped using Home Assistant message-receipt time; retained events are ignored |
| Reset to Dry | Publishes retained `detect_wet=0` and `event=HA Button Press` |

Battery percentage, battery voltage, and signal measurements remain provided by rtl_433.
