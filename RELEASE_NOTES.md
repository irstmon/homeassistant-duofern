# Release v2.4.5

## English

- **Added:** Configuration switch "Timer flag for move commands" for every roller shutter (off by default). When it is on, open, close and set position are sent like FHEM's `up timer` / `position <n> timer`, which according to a FHEM forum report lets the motor use its locally set speed, as for dusk and dawn. Such a command is only executed while the cover's time automatic is on: with the option on, a cover with time automatic off (for example in manual mode) does not move on open, close or set position from Home Assistant. Tested on a RolloTron Comfort Master with firmware 1.6; other devices and firmware versions may behave differently, feedback welcome.

---

## Deutsch

- **Hinzugefügt:** Konfigurationsschalter "Timer-Flag für Fahrbefehle" für jeden Rollladen (standardmäßig aus). Ist er an, werden Öffnen, Schließen und Position setzen wie FHEMs `up timer` / `position <n> timer` gesendet, wodurch der Motor laut einem Bericht im FHEM-Forum seine lokal eingestellte Geschwindigkeit verwendet, wie bei Abend- und Morgendämmerung. Ein solcher Befehl wird nur ausgeführt, solange die Zeitautomatik des Rollladens an ist: bei eingeschalteter Option fährt ein Rollladen mit ausgeschalteter Zeitautomatik (zum Beispiel im manuellen Modus) bei Öffnen, Schließen oder Position setzen aus Home Assistant nicht. Getestet an einem RolloTron Comfort Master mit Firmware 1.6; andere Geräte und Firmware-Versionen können sich anders verhalten, Rückmeldungen sind willkommen.
