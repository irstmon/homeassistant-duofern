# Release v2.4.3

- **Fixed:** The integration reloads itself when the connection to the stick is lost, for example when a `ser2net` server or an ESP32 stick emulation restarts or a USB stick is unplugged. Before, commands went nowhere until the integration was reloaded by hand. If the stick is not back yet, Home Assistant retries automatically.
- **Fixed:** A crash of the stick's send queue also reloads the integration instead of a single reconnect attempt.
- **Fixed:** `ser2net` / `socket://` connections are monitored (TCP keepalive and user timeout): a server that disappears silently is detected after about 60 s, or about 30 s if a command is waiting, instead of 15 minutes or more.
- **Fixed:** If the stick does not answer 3 commands in a row, the integration reloads, also when the connection itself still looks open.
