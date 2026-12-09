# Release v2.4.5

- **Added:** Configuration switch "Timer flag for move commands" for every roller shutter (off by default). When it is on, open, close and set position are sent like FHEM's `up timer` / `position <n> timer`, which according to a FHEM forum report lets the motor use its locally set speed, as for dusk and dawn. Only used while the cover's time automatic is on, otherwise the command is sent as before so the cover still moves. Not verified on hardware yet, feedback welcome.
