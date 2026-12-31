# Changelog

## 0.3.15

- Move Test Notification from a button on every leak sensor to the integration's options (gear icon > **Send test notification**). Notification targets are global, so one test now goes to every saved email and mobile target, and the result says how many targets accepted it. The old per-sensor buttons are removed automatically on upgrade.
- Fix hassfest validation: sort manifest keys, declare the integration as config-entry only, remove HTML-like text from the topic prefix help, and add a 256 px `logo.png` (the 512 px original is now `logo@2x.png`).

## 0.3.14

- Detect whether each rtl_433 instance publishes retained MQTT messages, using a one-off probe subscription after its first live message. If it does not, raise a Home Assistant Repairs issue; the issue clears once retain is enabled.
- Make the rtl_433 device topic prefix configurable in the integration options (default `rtl_433/+/devices`). Existing sensors keep their entity IDs with the default prefix.
- Fix automatic Lovelace resource registration: the retry after startup ran off the event loop and failed; the resource store is now loaded directly.
- Detect Lovelace YAML resource mode correctly (`resource_mode`), so YAML users get the manual-setup message instead of an error.
- Fix config-flow abort messages and remove unused options-menu strings.
- Serialize MQTT discovery processing per sensor so repeated discovery messages cannot add duplicate entities.
- Skip a reminder while the previous reminder for the same sensor is still being sent.
- Write entity state directly from dispatcher signals instead of routing through the executor.
- Use `DeviceEntry.config_entry_id` (the `config_entries` property is deprecated).
- Remove the unused binary sensor platform module.
- Lovelace card: match related entities by integration and role instead of display name, so renamed entities keep working; prefer the battery `device_class`; re-render only when displayed state changes, plus once a minute for relative times.
- Declare the minimum Home Assistant version (2026.11.0) in `hacs.json`.
- Document the rtl_433 retain requirement, the topic prefix option, and that Last Notification includes Home Assistant persistent notifications.
- Add hassfest and HACS validation workflows.

## 0.3.13

- Process retained MQTT messages only for `detect_wet`; ignore retained events, timestamps, battery fields, and all other telemetry.
- Use Home Assistant MQTT message-receipt time for live event timestamps; remove rtl_433 time parsing and the five-second timestamp cache.
- Serialize MQTT field processing per sensor to preserve message arrival order.
- Separate state transitions from notification side effects and discard stale notification work after subsequent Wet/Dry transitions.
- Link each Lovelace sensor heading to its associated Home Assistant device page.
- Correct the manifest documentation and issue-tracker URLs for the HACS repository.

## 0.3.12

- Display the existing rtl_433 device name in the Lovelace card instead of appending the moisture entity label "Water Sensor".
- Process retained and live `event` messages; use the rtl_433 MQTT `time` field for event and wet-report timestamps, with HA reception time as a fallback.
- Keep `detect_wet` as the sole authority for current Wet/Dry state; event messages update history only.
- Reset to Dry publishes retained `detect_wet=0` and retained `event=HA Button Press`.

## 0.3.11

- Do not treat retained rtl_433 event messages replayed at MQTT reconnect as new events; preserve the actual Last Battery Report time across HA restarts. Retained wet/dry state messages continue to be processed.

## 0.3.10

- Refresh persistent and mobile leak alerts at each reminder using the latest wet-detection timestamp; dismissed mobile alerts return until acknowledged.
- Synchronize mobile notification acknowledgment with the Leak Acknowledged switch and clear active notifications when acknowledged.
- Retain the Reset to Dry MQTT state publication so a stale retained wet value is replaced across Home Assistant restarts.
- Add a battery last-report timestamp tooltip when a valid report time exists, and reduce the battery percentage text size.
- Standardize the Last Leak Started entity ID to `sensor.govee_water_leak_monitor_[device_name]_leak_started` while preserving its unique ID.

## 0.3.9
- Lovelace card now automatically displays all discovered Govee leak monitors, each in its own compact card section.
- Removed the per-sensor selection requirement and retained individual acknowledgment and Reset to Dry controls.
- Standardized sensor name, status, Water last detected, and battery text sizing/alignment.

## 0.3.8
- Compact Lovelace card spacing to better match the original automation cards.
- Align Wet/Dry and Water last detected on one baseline with a hyphen separator.
- Center battery percentage vertically with its charge-level icon.

## 0.3.7
- Hide Water last detected on the Lovelace card when the value is Never.
- Include the complete GitHub repository files in the release archive.

## 0.3.6
- Removed Last Leak Started from the Lovelace card.
- Removed the duplicate icon beside Wet/Dry status.
- Removed the circular background behind the large water icon and increased its visual size.
- Battery icon reflects charge level; hide battery when unknown or unavailable.

## 0.3.5
- Fixed card editor selector closing during interaction.
- Removed Test Notification, Last Battery Report, and Last Notification from the card.
- Moved Water last detected onto the Wet/Dry status line.
- Used Material Design icons matching the example card.

## 0.3.4
- Added a standalone Lovelace card and automatic resource registration in storage mode.
- Added manual resource registration instructions for YAML mode.
- Supports one card per sensor and discovers related monitor and rtl_433 battery entities through their shared device association.

## 0.3.3
- Renamed Last Alert to Last Notification.
- Renamed Leak Started to Last Leak Started and retain its timestamp after dry.
- Preserve existing entity registry IDs and migrate the prior Last Alert timestamp.

## 0.3.1
- Fixed device association so monitor entities are linked to the existing rtl_433 MQTT device.
- Preserve monitor state and settings if the MQTT device is deleted; reattach on rediscovery.
- Moved action buttons into the Controls group.
- Fixed notification formatting for devices without an assigned area.

## 0.3.0
- Replaced manual moisture-entity setup with automatic rtl_433 Govee Water MQTT discovery.
- Uses the `detect_wet` MQTT field as the authoritative wet/dry state.
- Reset to Dry publishes `0` to the sensor's real MQTT state topic.
- Prevented repeated wet packets from starting duplicate leak episodes or notifications.
