# Release v2.4.4

- **Changed:** Removed the warnings "Detected that custom integration 'duofern' sets `DeviceInfo['sw_version']`" and "calls `DeviceInfo.keys()` or unpacks it" in the Home Assistant log. The integration uses the new device description API of Home Assistant; the old one stops working in Home Assistant 2027.12. No change in behaviour.
