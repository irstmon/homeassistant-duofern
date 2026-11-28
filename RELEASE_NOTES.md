# Release v2.4.2

- **Added:** Heizkörperantrieb (`0xE1`): the device is shown as unavailable when no status frame arrived for 3 sending intervals, for example with an empty battery or out of radio range. Before, it stayed available with its last values forever. It also starts as unavailable after a restart until it reports again.
- **Changed:** Every device that becomes unavailable is now logged once at info level, and once when it is available again. The warning on every missing ACK is gone.
