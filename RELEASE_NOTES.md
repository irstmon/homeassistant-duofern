# Release v2.4.3

- **Fixed:** The integration reloads itself when the connection to the stick is lost, for example when a `ser2net` server or an ESP32 stick emulation restarts or a USB stick is unplugged. Before, commands went nowhere until the integration was reloaded by hand. If the stick is not back yet, Home Assistant retries automatically.
- **Fixed:** A crash of the stick's send queue also reloads the integration instead of a single reconnect attempt.
