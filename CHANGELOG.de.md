# Changelog

[English](CHANGELOG.md) | **Deutsch**

## [v2.4.5]

### Hinzugefügt
- Rollläden: Konfigurationsschalter **"Timer-Flag für Fahrbefehle"** je Rollladen (standardmäßig aus, nur in Home Assistant gespeichert). Ist er an, werden Öffnen, Schließen und Position setzen mit dem Timer-Flag gesendet (`tt` = `01` in `0701tt...`, `0703tt...`, `0707ttnn...`), wie FHEM `set <device> up|down|position <n> timer`; vorher wurden diese Befehle immer mit `00` gesendet. Abend- und Morgendämmerung tragen im selben Byte immer `01`. Laut einem Bericht im FHEM-Forum (Thema 40076, Antwort #946) verwendet das Gerät dann seine lokal eingestellte Geschwindigkeit; bestätigt an einem RolloTron Comfort Master mit Firmware 1.6, der sonst mit voller Geschwindigkeit fährt. Andere Geräte und Firmware-Versionen können sich anders verhalten. Laut FHEM-Commandref wird ein solcher Befehl nur bei eingeschalteter Zeitautomatik ausgeführt. Bei eingeschalteter Option wird das Flag immer gesendet, deshalb fährt ein Rollladen mit ausgeschalteter Zeitautomatik, zum Beispiel im manuellen Modus (der die Zeitautomatik ausschaltet), bei Öffnen, Schließen oder Position setzen aus Home Assistant nicht. Wie in FHEM zeigen Öffnen und Schließen mit Flag nur dann "Wird geöffnet"/"Wird geschlossen", wenn `timeAutomatic` an ist (oder unbekannt). Stopp, Umschalten, Abend- und Morgendämmerung sind unverändert.

## [v2.4.4]

### Geändert
- Gerätebeschreibungen verwenden die Dataclass `DeviceInfo` von Home Assistant statt des veralteten Zugriffs wie auf ein Dictionary. Home Assistant 2026.12 loggte "Detected that custom integration 'duofern' sets `DeviceInfo['sw_version']`" (`entity.py`) und "calls `DeviceInfo.keys()` or unpacks it" (`__init__.py`, Registrierung der gekoppelten Geräte beim Start); der Zugriff wie auf ein Dictionary funktioniert ab Home Assistant 2027.12 nicht mehr. Die Firmware-Version wird jetzt als Attribut gesetzt, und die gekoppelten Geräte werden mit `async_get_or_create_from_info()` registriert. Beides gibt es seit Home Assistant 2026.11, der Mindestversion der Integration. Keine Änderung im Verhalten.
- Tests lesen Gerätebeschreibungen als Attribute oder über `as_dict()`. Unter Home Assistant 2026.12 schlugen 22 Tests fehl, weil sie sie als Dictionary lasen, und einer wegen der Warnungen oben.

## [v2.4.3]

### Hinzugefügt
- Option **"Rollladen-Befehle überspringen, die schon erfüllt sind"** (Dialog "Konfigurieren", standardmäßig aus): Öffnen/Schließen, Morgendämmerung und Abenddämmerung werden nicht an einen Rollladen gesendet, der schon in der Position steht, in die der Befehl ihn fahren würde (ganz offen, ganz geschlossen oder bei Morgendämmerung mit eingeschaltetem Sonnenmodus auf seiner Sonnenposition). Manche Motoren zucken bei so einem Befehl kurz. Verwendet wird die zuletzt bekannte Position; bei unbekannter Position wird der Befehl immer gesendet.

### Behoben
- Die Integration lädt sich jetzt selbst neu, wenn im laufenden Betrieb die Verbindung zum Stick verloren geht, zum Beispiel wenn ein serieller Netzwerkserver (`ser2net`, ESP32-Stick-Emulation) die TCP-Verbindung zurücksetzt ("Serial connection lost: [Errno 104] Connection reset by peer") oder ein USB-Stick abgezogen wird. Vorher wurde der Fehler nur geloggt: Befehle gingen an den geschlossenen Anschluss und endeten in "ACK timeout"-Warnungen, bis die Integration von Hand neu geladen wurde. Der Reload öffnet den Anschluss erneut und führt die vollständige Stick-Initialisierung aus. Ist der Stick noch nicht erreichbar, wiederholt Home Assistant die Einrichtung mit wachsender Pause (5 s, 10 s, 20 s und so weiter, höchstens alle 10 Minuten); alle Entitäten sind in der Zwischenzeit nicht verfügbar.
- `socket://`-Verbindungen werden jetzt per TCP überwacht: Keepalive (`SO_KEEPALIVE`, Leerlauf 60 s, Intervall 10 s, 3 Proben) und ein TCP-User-Timeout von 30 s. Vorher bemerkte das Betriebssystem einen seriellen Netzwerkserver, der verschwand, ohne die Verbindung zu schließen (ausgeschaltet, Netz weg), erst nach seinem TCP-Wiederholungs-Timeout, mit der Linux-Voreinstellung mindestens etwa 15 Minuten, und nur, wenn überhaupt etwas gesendet wurde. Gemessen mit einer nicht erreichbaren Gegenstelle: eine ruhende Verbindung wird nach etwa 60 s geschlossen, eine Verbindung mit einem unbeantworteten Befehl nach etwa 30 s; beide laden danach die Integration wie oben neu. Lokale serielle Anschlüsse und `rfc2217://` sind nicht betroffen.
- Rollläden bleiben nicht mehr auf "Wird geöffnet"/"Wird geschlossen" stehen nach einem Befehl, der sie nicht bewegt, z. B. Schließen bei einem schon geschlossenen Rollladen, Öffnen bei einem offenen Rollladen oder Morgendämmerung bei eingeschaltetem Sonnenmodus, wenn der Rollladen auf seiner Sonnenposition steht. Der Rollladen fährt nicht, sendet also keinen Statusframe am Fahrtende, und der Zustand blieb bis zur nächsten echten Fahrt stehen (über Nacht an einem echten Rollladen beobachtet). Der optimistische Fahrzustand wird jetzt nur gesetzt, wenn der Rollladen fahren wird, wie in FHEM (`DUOFERN_Set`): hoch bei einer Position über 0, runter bei einer Position unter 100, Morgen-/Abenddämmerung nur mit eingeschalteter dawnAutomatic/duskAutomatic; bei unbekannter Position wird nichts gesetzt. Zusätzlich, abweichend von FHEM: kein Fahrzustand für Morgen-/Abenddämmerung im manuellen Modus und keiner für Morgendämmerung bei eingeschaltetem Sonnenmodus auf der Sonnenposition (an einem echten Rollladen beobachtet). Die Befehle selbst werden wie bisher gesendet.
- Rollläden werden jetzt auch nach einem Befehls-ACK (`810003CC`) nachgepollt, alle 120 s, höchstens 4-mal, bis ein Statusframe kommt (FHEM pollt jedes Gerät außer `0xE1`). Vorher waren Rollläden ausgenommen, sodass ein verlorener Frame am Fahrtende Fahrzustand und Position stehen ließ. Das Intervall ist länger als die 30 s bei anderen Geräten, weil ein Rohrmotor (`0x49`) eine Statusabfrage während der Fahrt mit seiner aktuellen Position und "moving" stop beantwortet (ein RolloTron `0x61` antwortet erst, wenn die Fahrt endet); ein Poll nach 120 s findet den Rollladen normalerweise im Stillstand. Nach einem abgelehnten Befehl (`810100BB`) wird ein Rollladen, der als fahrend angezeigt wird, mit demselben Intervall von 120 s gepollt (BB bedeutet nicht sicher, dass der Befehl nicht ausgeführt wurde); ohne Fahrt bleibt es beim Intervall von 30 s.
- Beantwortet der Stick 3 Befehle in Folge nicht (überhaupt kein `0x81`-Frame, "ACK timeout"), lädt die Integration neu, als wäre die Verbindung verloren. Das deckt einen Stick oder seriellen Netzwerkserver ab, der hängt, während die Verbindung offen bleibt. Fehlende ACKs eines Geräts (`810108AA`) sind Antworten des Sticks und zählen nicht.
- Ein Absturz der Sendewarteschlange des Sticks lädt die Integration ebenfalls neu. Vorher wurde ein einzelner Reconnect versucht; schlug er fehl, erreichte kein Befehl mehr den Stick, bis die Integration von Hand neu geladen wurde.

## [v2.4.2]

### Hinzugefügt
- Heizkörperantrieb (`0xE1`): das Gerät wird als nicht verfügbar markiert, wenn 3 Sendeintervalle lang kein Statusframe kam. Vorher blieb ein Gerät mit leerer Batterie, außer Funkreichweite oder entfernt für immer mit seinen letzten Werten verfügbar: es antwortet nicht auf Statusabfragen, ist nicht Teil des Start-Polls, und ein fehlendes ACK (`810108AA`) kommt praktisch nie vor, weil Befehle nur als Antwort auf seine eigenen Statusframes gesendet werden. Jeder Statusframe startet den Timer neu (3 x `sendingInterval` wie vom Gerät gemeldet; solange ein geändertes Intervall ansteht, der größere Wert aus gemeldetem und anstehendem Wert). Der erste Timer nach einem Neustart verwendet den wiederhergestellten Wert der Entität Sendeintervall, oder 60 min (das größte Intervall), wenn keiner wiederhergestellt wird. Das Gerät wird in die gespeicherte Liste stummer Geräte aufgenommen (`.storage/duofern.<entry_id>.missing_status`) und startet nach einem Neustart bis zu seinem nächsten Statusframe als nicht verfügbar. Das Ende des Start-Polls entfernt keine Einträge von Gerätetypen mehr, die beim Start nicht gepollt werden.

### Geändert
- Nicht verfügbare Geräte werden so geloggt, wie es die Regel `log-when-unavailable` der Quality Scale verlangt: einmal auf Info-Ebene, wenn ein Gerät nicht verfügbar wird (fehlendes ACK, kein Status nach dem Start-Poll, Timeout des Heizkörperantriebs, beim Start als stumm gespeichert), und einmal, wenn sein nächster Statusframe es wieder verfügbar macht. Vorher wurde ein fehlendes ACK bei jedem `810108AA` als Warnung geloggt (mit der Status-Poll-Schleife bis zu 4-mal je Ausfall), der Start-Poll loggte eine Zeile mit allen stummen Geräten, und die Rückkehr wurde gar nicht geloggt.

## [v2.4.1]

### Behoben
- Heizkörperantrieb (`0xE1`): ein Sollwert von 28,0 °C wurde als Boost gewertet, und von da an erreichte kein niedrigerer Sollwert aus Home Assistant mehr das Gerät. Der Boost-Zustand wurde aus Status-Byte 4 gelesen (`0xF0` = Boost), aber die Bits 0-5 dieses Bytes sind die Wunschtemperatur (FHEM statusId 180): ein Boost meldet 28,0 °C (`0xF0`), ein normaler Sollwert von 28,0 °C ebenso. Beobachtet mit einem Klima-Regler, der 28,0 °C setzte: Home Assistant zeigte Boost an, reihte jeden neuen Sollwert ein, sendete ihn aber nie (in einem Boost-Frame wird nur ein Boost-Aus gesendet), und zeigte den eingereihten Wert als Solltemperatur, während das Ventil auf 100 % blieb. Der Boost-Zustand wird jetzt aus Bit 6 von Status-Byte 12 gelesen, das in jedem Boost-Frame gesetzt und ohne Boost gelöscht ist, auch bei 28,0 °C (echte Frames eines Antriebs: Boost über die Gerätetaste `4E`/`CE`, Sollwert 28,0 °C ohne Boost `0E`, erster Frame nach dem Boost `0E`). Bit 7 desselben Bytes ist `forceResponse` (FHEM statusId 187), die Bits 0-5 sind die Boost-Dauer. Das Senden von Boost ein/aus ist unverändert.
- Heizkörperantrieb (`0xE1`): ein während eines Boosts geänderter Sollwert wurde beim ersten Statusframe nach dem Boost mit Änderungs-Flag 0 gesendet, deshalb ignorierte das Gerät ihn und behielt seinen vorherigen Sollwert, während Home Assistant den neuen zeigte. Der Vergleich "hat das Gerät den Wert seit dem Einreihen der Änderung selbst geändert" verwendete die Messwerte, nachdem die Boost-Behandlung den eingereihten Wert hineingeschrieben hatte, nicht die vom Gerät gemeldeten Werte. Die Gerätewerte werden jetzt vor all dem kopiert (`_handle_status()`). Dasselbe betraf jeden Frame, in dem die Boost-Behandlung die Messwerte ändert.
- Climate-Entitäten (`0x73`, `0xE1`): ein Sollwert von 4,0 °C wird nicht mehr als Modus "Aus" angezeigt. "Aus" ist jetzt ein eigener Modus: er wird nur durch Auswahl von "Aus" in Home Assistant gesetzt (was weiterhin 4,0 °C sendet), über Neustarts behalten und endet mit "Heizen", jeder neuen Temperatur aus Home Assistant oder einem am Gerät eingestellten Sollwert über 4,0 °C. "Heizen" nach "Aus" stellt den Sollwert von vor "Aus" wieder her (20,0 °C, wenn keiner bekannt ist); "Heizen" ohne vorheriges "Aus" sendet nichts (vorher: 20,0 °C, sobald der Sollwert 4,0 °C war). Ein Temperatur-Aufruf mit `hvac_mode: off` setzt jetzt "Aus". Der Statusframe kann "Aus" und 4,0 °C nicht unterscheiden, deshalb startet eine Entität, die vor dem Update "Aus" zeigte (Sollwert 4,0 °C), als "Aus".
- Kommentare und Dokumentation zum `0xE1`-Statusframe und zu `duoSetHSA` korrigiert: Byte 4 ist die Wunschtemperatur, kein Frame-Untertyp, die Bits 7-6 von Byte 12 sind kein umlaufender Zähler, und `setValue` ist Big-Endian (der Docstring von `build_hsa_command()` sagte Little-Endian; die Frames wurden immer Big-Endian gebaut).

## [v2.4.0]

### Hinzugefügt
- **"Gerät per Code anmelden" funktioniert jetzt mit 10-stelligen Gerätecodes.** Geräte, die seit etwa 2020 gebaut werden, tragen statt des klassischen 6-stelligen Codes einen 10-stelligen Code (z. B. `431234ABCD`) und ließen sich bisher nur mit der Set-Taste anmelden. Die frühere Annahme, für diese Geräte sei ein unbekannter Schlüssel nötig, war falsch: die letzten 4 Stellen sind ein 2-Byte-Anmeldepasswort, das im Klartext im Code-Pair-Frame gesendet wird (USB-Bytes 4-5: `0D FF 06 01 pw pw ...`), alles andere im Funkframe (Nonce, Wiederholungszähler, Prüfsumme) erzeugt der Stick. Bestätigt mit rtl_433-Mitschnitten gegen Homepilot und mit einem echten 10-stelligen Gerät, das den Frame mit der Pair-Antwort `0602` beantwortete. Das Feld "Gerätecode-Eingabe", die Taste "Gerät per Code anmelden" und die Aktion `duofern.pair_device_by_code` nehmen 6 oder 10 Hex-Ziffern an. Die 10-stellige Form dient nur dem Anmelden: das Gerät wird mit seinem 6-stelligen Code angesprochen, gespeichert und angezeigt, die Aktion gibt den 6-stelligen Code zurück, und die Gerätelisten in den Dialogen für Einrichtung und Optionen bleiben 6-stellig. Das Anmelden mit einem 6-stelligen Code ist unverändert (gleicher Frame, Bytes 4-5 `0000`).

### Behoben
- Jeder Reload der Integration (nach dem An- oder Abmelden, nach dem Ändern der Optionen, "Neu laden" in der Oberfläche) schlug unter Home Assistant 2026.11 beim ersten Versuch mit `Could not exclusively lock port /dev/ttyUSB0` fehl und wurde von Home Assistant 5 s später wiederholt. Home Assistant 2026.11 öffnet serielle Anschlüsse exklusiv, und `disconnect()` kehrte zurück, sobald das Schließen des Anschlusses angestoßen war; der Anschluss selbst wird ein paar Millisekunden später im Hintergrund geleert und geschlossen. `disconnect()` wartet jetzt, bis der Anschluss freigegeben ist (höchstens 2 s).
- Die Firmware-Version eines Geräts verschwindet nicht mehr nach jedem Neustart oder Reload von der Geräteseite, bis sich das Gerät wieder meldet. Die Integration übergab "unknown" als Version, solange noch kein Statusframe angekommen war, und löschte damit den gespeicherten Wert. Die Version wird jetzt nur noch geschrieben, wenn sie bekannt ist (`entity.py`).
- Entity-IDs und Gerätenamen hängen nicht mehr von der Reihenfolge ab, in der Home Assistant die Plattformen lädt. Alle gekoppelten Geräte werden registriert, bevor die Plattformen eingerichtet werden (`__init__.py`); vorher konnte eine Entität, die nur auf ihr Gerät verweist, zuerst registriert werden und bekam dann eine Entity-ID, die aus dem Titel des Konfigurationseintrags statt aus dem Gerätenamen abgeleitet war (möglich bei der Ersteinrichtung und bei neu angemeldeten Geräten). Der Schalter von Mehrkanal-Geräten (Universalaktor, Bewegungsmelder, Wandtaster 6fach) beschrieb sein Gerät als "... (43ABCD) Channel 01", alle anderen Entitäten desselben Geräts als "... (43ABCD01)"; die zuletzt registrierte Form gewann. Alle Entitäten verwenden jetzt die erste Form, für jeden Kanal eines Mehrkanal-Geräts (auch beim Umweltsensor und beim Kanal `00`). Bestehende Entity-IDs und vom Benutzer umbenannte Geräte werden nicht angefasst.
- Statusframes mit einem Format-Byte, für das es in `STATUS_GROUPS` keine Definition gibt (und keine Ausnahme je Gerätetyp), wurden mit dem Ersatzformat `21` geparst, und das Ergebnis ersetzte den Gerätezustand. Ein Wandtaster 6fach 230V (`0x74`) sendet solche Frames (Format `0x28`, z. B. `0FFF0F28341896969600000004002674304EFFFFFF01`): sein Relaiskanal verlor bei jedem davon seinen Pegel und bekam fremde Rollladen-Messwerte (`position`, `sunPosition`, `manualMode`, ...). Neu ist `DuoFernDecoder.has_known_status_format()`; bei einem unbekannten Format behält `_handle_status()` jetzt die letzten bekannten Messwerte und aktualisiert nur Firmware-Version, Verfügbarkeit und `last_seen`, genau wie FHEM, das seine Parse-Schleife überspringt, wenn das Format nicht in `%statusGroups` steht. Die ausdrückliche Ablehnung der Formate `0x26`, `0x2A` und `0x2C` in `is_status_response()` ist unverändert.
- Umweltsensor (`0x69`): jeder Aktor-Statusframe (`0FFF0F23...`) ersetzte den kompletten Zustand des Wetterstations-Kanals `00`, deshalb gingen Helligkeit, Sonnenrichtung, Sonnenhöhe, Temperatur, Wind, Regen, Gerätedatum/-uhrzeit und alle dekodierten Konfigurationswerte verloren, bis der nächste Wetterframe oder `getConfig` kam. Der Aktorstatus wird jetzt nur auf den Aktorkanal `01` angewendet; auf Kanal `00` aktualisiert er nur Firmware-Version, Verfügbarkeit und `last_seen`.
- Der Ersatz-Status-Poll, der nach einem Befehls-ACK (`810003CC`) oder einem fehlenden ACK (`810108AA`) startet, wurde beim Eintreffen des Statusframes nie beendet, weil `_handle_status()` `_cancel_status_timeout()` nicht aufrief (die Docstrings beschrieben es schon so). Schalt- und Dimmaktoren wurden deshalb nach jedem Befehl noch `STATUS_RETRY_COUNT`-mal gepollt. Die Schleife wird jetzt durch den ersten Statusframe des Geräts beendet.
- Universalaktor (`0x43`) Kanal `02`: alle Befehle außer Ein/Aus wurden mit Kanal-Byte `01` gesendet und wirkten deshalb auf Kanal 1. Betroffen: die Automatik-Schalter, Treppenhauszeit, Tasten Abend-/Morgendämmerung und Moduswechsel. `_send_generic()` und `_send_cover()` nehmen das Kanal-Byte jetzt über die neue Hilfsfunktion `_frame_channel()` aus einem Gerätecode mit Kanal (FHEM: `$chanNo = $hash->{chanNo}`). Die Automatik-Schalter (`switch.py`) und die Zahl Treppenhauszeit (`number.py`) des Universalaktors übergeben jetzt diesen Code mit Kanal; vorher übergaben sie den reinen 6-stelligen Code und sendeten für Kanal `02` weiterhin `0D01`. Frames für Geräte ohne Kanal und für die Kanäle `00`/`01` sind Byte für Byte gleich wie vorher.
- Dienst `duofern.pair_device_by_code`: eine erfolgreiche Anmeldung endete mit `AttributeError: 'NoneType' object has no attribute 'get'`, weil der Handler ein Ergebnis-Dictionary erwartete, das `async_pair_device_by_code()` nie zurückgab. Außerdem hielt der Handler den Coordinator des Einrichtungslaufs fest, der den Dienst registriert hatte, sodass nach dem ersten Reload der Integration (der nach jeder Anmeldung passiert) jeder Aufruf mit "pair_no_input" fehlschlug. Der Handler sucht den geladenen Konfigurationseintrag jetzt beim Aufruf und gibt `{"device_code": ..., "result": "paired"}` zurück; Fehler lösen dieselben übersetzten Fehlermeldungen aus wie die Taste "Gerät per Code anmelden".
- Gerät per Code anmelden: beantwortete das Gerät beide Code-Pair-Frames und kam die zweite Pair-Antwort (`0602`) an, bevor die erste vollständig verarbeitet war, wurde die zweite wie eine Anmeldung per Set-Taste behandelt. Der Konfigurationseintrag wurde geschrieben und die Integration neu geladen, bevor `StopPair` an den Stick ging. Eine wiederholte Pair-Antwort für das Gerät, das gerade per Code angemeldet wird, wird jetzt ignoriert.
- Schlug der Init-Handshake mit dem Stick bei der Einrichtung fehl, wurde der schon geöffnete serielle Anschluss nicht geschlossen, sodass jede automatische Wiederholung der Einrichtung eine weitere offene Verbindung zum Anschluss zurückließ. `async_setup_entry()` trennt den Coordinator jetzt, bevor `ConfigEntryNotReady` ausgelöst wird.
- Umweltsensor (`0x69`): die Geräte-Auslöser "Regen Start" / "Regen Ende" lösten bei jedem Wetterframe aus (etwa einmal pro Minute) statt nur, wenn Regen beginnt oder aufhört. `_handle_weather_data()` löst `startRain`/`endRain` jetzt nur aus, wenn sich das Regen-Bit ändert; beim ersten Wetterframe nach einem Start (kein vorheriger Wert) wird `startRain` ausgelöst, wenn es in dem Moment regnet, `endRain` nicht. Der Regen-Binärsensor ist nicht betroffen, er liest das Regen-Bit direkt.
- Laufzeit Lamellen (`slatRunTime`, Jalousietypen `0x42`/`0x4B`/`0x4C`/`0x70`): die Entität wird als 0,1-5,0 s angezeigt, aber der Wert wurde unskaliert gesendet und angezeigt. Eingestellte 1,4 s sendeten den Rohwert 1, und ein Gerätewert von 14 wurde als 14 s angezeigt. Die Zahl-Entität rechnet jetzt zwischen Sekunden und dem Rohwert des Geräts 0-50 um (ein Rohschritt = 0,1 s). Nicht an einem Gerät geprüft: zum Testen stand kein Jalousieaktor zur Verfügung.
- Ablauf "Neu konfigurieren" (Wechsel des seriellen Anschlusses): `async_update_reload_and_abort()`, das Home Assistant für Integrationen, die zusätzlich einen Update-Listener registrieren, als veraltet markiert hat (Log-Meldung "breaks in 2026.12"), ersetzt durch `async_update_entry()` + `async_abort(reason="reconfigure_successful")`. Den Reload übernimmt der Update-Listener; bei unverändertem Anschluss wird der Reload ausdrücklich eingeplant.
- Die Integration lud nach dem Anmelden eines Geräts mit der Stick-Taste, nach "Gerät per Code anmelden", nach dem Abmelden und nach dem Bestätigen eines entdeckten Geräts zweimal neu: einmal über den Update-Listener und einmal über ein zusätzliches ausdrückliches `async_reload()`. Die ausdrücklichen Reloads wurden entfernt, sodass der Stick nur einmal neu initialisiert wird.
- Umweltsensor (`0x69`) "Konfiguration schreiben": waren vorher nicht alle 8 Konfigurations-Registerseiten vom Gerät gelesen worden (zum Beispiel direkt nach einem Neustart oder nach dem Ändern einer einzelnen Einstellung ohne "Konfiguration abrufen"), wurden die fehlenden Seiten als Nullen geschrieben und überschrieben diesen Teil der Gerätekonfiguration. `async_write_weather_config()` verweigert das Schreiben jetzt, bis alle 8 Seiten empfangen wurden (`weather_config_pages_read`), und löst den neuen übersetzten Fehler `write_config_incomplete` aus.
- Aufräumen veralteter Entitäten: schlug bei der Einrichtung eine einzelne Plattform fehl, wurden alle ihre Entitäten aus der Entity-Registry entfernt (mit Verlust von Namen, Bereichen und Deaktiviert-Markierungen), weil der bestehende Schutz nur den Fall abdeckte, dass keine Plattform irgendetwas registriert hat. Entitäten einer Domain, die im aktuellen Einrichtungslauf nichts registriert hat, bleiben jetzt erhalten, und eine Warnung wird geloggt. Das Entfernen wirklich veralteter Entitäten (einschließlich des Falls Number -> Select mit wiederverwendeter `unique_id`) und nicht mehr gekoppelter Geräte ist unverändert.
- Select Motor-Totzeit (`motorDeadTime`): der Zustand war `unknown`, sobald das Gerät "short" oder "long" meldete, weil der Statuswert die Texte `short(160ms)` / `long(480ms)` verwendet, die Optionen der Entität aber `short` / `long` sind. Der Wert wird jetzt auf die Option abgebildet.
- Wandtaster 6fach 230V (`0x74`): das Aktor-Gerät (Kanal `01`) bot die sechs Tasten-Geräte-Auslöser an, obwohl Tastenereignisse immer nur für das Gerät `00` ausgelöst werden, sodass darauf gebaute Automationen nie laufen konnten. Die Auslöser werden jetzt nur noch am Gerät `00` angeboten. Bestehende Automationen werden nicht geändert.
- Fehlende Übersetzungen für `binary_sensor.rain_detected`, `sensor.device_date` und `sensor.device_time` ergänzt (Englisch und Deutsch).
- Raumthermostat (`0x73`) Tasten "Temperaturbereich 1-4 aktivieren" (`actTempLimit`): die Befehlsvorlage `081Ett0000x000000000` wurde an der Stelle `tt` mit dem Gerätetyp (`73`) gefüllt. In FHEM ist `tt` das Timer-Flag (`$buf =~ s/tt/$timer/`, `00` ohne Timer), dasselbe Byte, das `build_desired_temp_command()` schon als `00` sendet. Die Tasten senden jetzt `081E00...`. Die ungenutzten `async_temp_up()` / `async_temp_down()` hatten denselben Fehler und wurden ebenfalls korrigiert. Nicht an einem Gerät geprüft: zum Testen stand kein Raumthermostat zur Verfügung.
- Pair-Antworten (`0602`) und Unpair-Antworten (`0603`) des Sticks wurden jederzeit verarbeitet. Ein `0603` außerhalb eines Abmeldefensters entfernte das Gerät aus dem Konfigurationseintrag und lud die Integration neu; ein `0602` außerhalb eines Anmeldefensters fügte das Gerät hinzu. Sie werden jetzt nur noch verarbeitet, solange das passende Fenster (oder ein Ablauf "Gerät per Code anmelden") aktiv ist, wie in FHEM (`Dispatch(...) if ($hash->{pair})` / `if ($hash->{unpair})` in `10_DUOFERNSTICK.pm`).
- Ereignisse für Hindernis / Blockierung / Lichtschranke (`duofern_event` mit `event: obstacle|block|lightCurtain`) wurden bei jedem Statusframe erneut ausgelöst, solange das Bit gesetzt war. Sie werden jetzt einmal ausgelöst, wenn der Wert aktiv wird, und erst wieder, nachdem er zwischendurch zurückgesetzt wurde.
- Dimmer (`0x48`/`0x4A`): Einschalten mit Helligkeit 1 (von 255) wurde auf Pegel 0 gerundet und schaltete den Dimmer aus. Der Pegel ist jetzt mindestens 1.
- `validate_system_code()` / `validate_device_code()` nahmen Codes mit Leerzeichen an (z. B. `6F  12`), weil `bytes.fromhex()` Leerzeichen überspringt; der Code scheiterte dann später mit einem `ValueError`. Beide verwenden jetzt ein strenges Muster (Systemcode: `6F` + 4 Hex-Ziffern, wie in `10_DUOFERNSTICK.pm`; Gerätecode: 6 Hex-Ziffern).
- Textfeld für "Gerät per Code anmelden": ein leerer Wert wurde als ungültig abgelehnt, sodass sich das Feld nach der Eingabe eines Codes nicht mehr leeren ließ.
- README: das Badge "HA Version" verlinkte auf das Changelog eines Forks; es verlinkt jetzt auf dieses Repository.
- Veraltete Kommentare und Dokumentation korrigiert: HSA-Mechanismus im Modul-Docstring von `climate.py`, TODO zum Regensensor in `binary_sensor.py`, Hinweis zur Sonnenrichtung in `number.py`, Befehle für Abend-/Morgendämmerung im Modul-Docstring von `button.py`, Gerätegruppierung des Universalaktors und Tastentabellen in `docs/devices.md`.
- Zwei ungenutzte Importe aus `device_trigger.py` entfernt.

### Hinzugefügt
- Dimmer (`0x48`/`0x4A`): Tasten "Abenddämmerung" und "Morgendämmerung" (`dusk` / `dawn` sind Teil von FHEMs `%setsDimmer`).
- Tasten "Einstellungen zurücksetzen" / "Werksreset" für Umweltsensor (`0x69`), Bewegungsmelder (`0x65`) und Wandtaster 6fach 230V (`0x74`), am Gerät "00". FHEM bietet `reset` für diese Typen am Basisgerät an. Nicht an einem Gerät geprüft.
- `docs/devices.md`: Hinweis, dass der Aktor-Unterkanal von `0x65`/`0x74` getrennt am Stick angemeldet werden muss.

- Mehrkanal-Geräte (Universalaktor `0x43`, Bewegungsmelder `0x65`, Umweltsensor `0x69`, Wandtaster 6fach 230V `0x74`): Befehls-ACK (`810003CC`), fehlendes ACK (`810108AA`) und `BB` wurden bei ihnen ignoriert, weil diese Frames nur den 6-stelligen Gerätecode tragen, die Gerätezustände aber je Kanal (Code + Kanal) gespeichert sind. Das neue `_states_for()` findet die Zustände der Kanäle. Auswirkungen: nach einem Befehl an einen Schaltkanal läuft der Ersatz-Status-Poll jetzt wie bei Einkanal-Geräten (nicht für den Rollladenkanal des Umweltsensors, Rollläden melden sich selbst); nach einem fehlenden ACK werden die Aktorkanäle bis zum nächsten Statusframe als nicht verfügbar markiert (FHEM setzt "MISSING ACK" auf allen Kanälen). Der Unterkanal `00` (Tasten-/Bewegungsereignisse, Wetterdaten) wird nicht als nicht verfügbar markiert.
- Ein nicht erreichbarer Schalter, Dimmer oder Raumthermostat wurde nach einem einzigen Befehl endlos alle 30 s gepollt: das fehlende ACK (`810108AA`) startete die Status-Poll-Schleife, die eigene Statusabfrage der Schleife wurde wieder mit einem fehlenden ACK beantwortet, und das startete die Schleife neu, bevor sie herunterzählen konnte. Eine negative Antwort (`810108AA`, `BB`/`DD`) startet eine schon laufende Schleife nicht mehr neu, und die Schleife wartet vor dem Ende auf die Antwort auf ihre letzte Abfrage. Ein nicht erreichbares Gerät wird jetzt höchstens `STATUS_RETRY_COUNT` (4) Mal gefragt; es bleibt nicht verfügbar, bis es wieder einen Statusframe sendet. Ein Befehls-ACK (`810003CC`) startet die Schleife weiterhin wie bisher neu.
- Heizkörperantrieb (`0xE1`): das Bit `forceResponse` des Statusframes (StatusID 187) wurde für sich allein nie beantwortet. `_send_hsa_if_pending()` kehrte früh zurück, wenn keine Änderung anstand, sodass die Prüfung von `forceResponse` weiter unten nicht erreicht wurde. Ein Statusframe mit gesetztem `forceResponse` bekommt jetzt eine `duoSetHSA`-Antwort mit Setzwert 0, auch wenn nichts ansteht, wie in FHEM (`if(($setValue + $statusValue{forceResponse}) > 0)`). Die Schutzbedingungen für das Empfangsfenster beim Boost sind unverändert und entscheiden weiterhin, ob bei einem Frame überhaupt etwas gesendet wird. Lehnt das Gerät eine solche Antwort mit `BB` ab, wird der Frame zum Lösen des Sticks gesendet wie nach einem abgelehnten Boost-Frame. Nicht an einem Gerät geprüft: in keinem der mitgeschnittenen Frames ist das Bit gesetzt.

### Geändert
- Intern: neues Modul `entity.py` mit der Basisklasse `DuoFernEntity` und den Hilfsfunktionen `device_description()` / `device_link()`. Alle 11 Entitäts-Plattformen verwenden sie, statt die Geräteinformationen und den Abgleich der Firmware-Version jeweils selbst zu bauen (49 Stellen). Keine sichtbare Änderung: Entitäten, Namen, Unique-IDs, Geräteeinträge und Zustände sind vorher und nachher gleich (für alle Gerätetypen verglichen).
- Einrichtung und "Neu konfigurieren": nachdem sich der Anschluss öffnen ließ, sendet die Integration jetzt den ersten Init-Frame und prüft, ob ein DuoFern-Stick antwortet (22 Bytes, beginnend mit `0x81`). Der Stick hat 2 s Zeit für die Antwort an einem lokalen Anschluss und 5 s hinter einem seriellen Netzwerkserver (`socket://`, `rfc2217://`, z. B. ser2net). Ein Anschluss mit einem anderen Gerät dahinter wird mit dem neuen Fehler "Das Gerät an diesem Anschluss antwortet nicht wie ein DuoFern-USB-Stick" abgelehnt, statt später bei der Einrichtung zu scheitern. Bei "Neu konfigurieren" wird der Anschluss, den die geladene Integration gerade verwendet, gar nicht geprüft: dieser Stick ist in Betrieb, und Home Assistant öffnet serielle Anschlüsse exklusiv, sodass ein zweites Öffnen desselben Anschlusses fehlschlägt ("Could not exclusively lock port") und sich der Dialog mit unverändertem Anschluss nicht schließen ließ.
- Die Aktion `duofern.pair_device_by_code` wird jetzt beim Laden der Integration registriert (`async_setup`) statt bei der Einrichtung des Konfigurationseintrags, wie Home Assistant es für Aktionen von Integrationen verlangt. Sie existiert deshalb auch, solange der Konfigurationseintrag nicht geladen ist (fehlgeschlagene Einrichtung, deaktivierter Eintrag); ein Aufruf in diesem Zustand löst einen Validierungsfehler mit der neuen Meldung "Die DuoFern-Integration ist nicht geladen" aus (`ServiceValidationError`, Schlüssel `not_loaded`) statt des irreführenden "Bitte einen gültigen 6-stelligen Hex-Gerätecode eingeben". Fehler beim Anmelden (keine Bestätigung, abgelehnt, Timeout) werden wie bisher gemeldet. `CONFIG_SCHEMA` erklärt die Integration als reine UI-Integration.
- Optionsdialog: das Feld "Gerätecodes" hat jetzt eine Beschreibung, wie dasselbe Feld bei der Ersteinrichtung (`strings.json`, `en.json`, `de.json`). README: die Aktion `duofern.pair_device_by_code` und die Schritte zum Entfernen der Integration sind dokumentiert.
- Umweltsensor (`0x69`) Sonnen-Grenzwert: das Ausschalten von "Mit Temperatur verknüpfen" löscht jetzt auch den Temperaturwert im Konfigurationsregister, so wie FHEM ihn schreibt (`set triggerSun` ohne Temperatur: Flag `0x40` und Bits 7-11 sind 0). Vorher wurde nur das Flag gelöscht und der Wert blieb im Register, eine Kombination, die FHEM nie schreibt und deren Wirkung auf das Gerät nicht bekannt ist. Die Integration merkt sich die Temperatur und schreibt sie beim Einschalten der Verknüpfung wieder; eine Änderung der Temperatur bei ausgeschalteter Verknüpfung ändert nur den gemerkten Wert. Von früheren Versionen geschriebene Register (Verknüpfung aus, Wert noch vorhanden) werden als gemerkter Wert gelesen. Verglichen mit FHEM `30_DUOFERN.pm`: alle 8 geschriebenen Register-Frames sind für diese Fälle jetzt identisch.
- **Mindestversion von Home Assistant ist jetzt 2026.11.0** (`hacs.json`, README-Badge). Heizkörperantrieb (`0xE1`) und Raumthermostat (`0x73`) verwenden die `native_*`-Temperatur-API, die Home Assistant 2026.11 für Climate-Entitäten eingeführt hat: `_attr_temperature_unit` -> `_attr_native_temperature_unit`, `current_temperature` -> `native_current_temperature`, `target_temperature` -> `native_target_temperature` (`climate.py`). Damit entfallen die drei Deprecation-Warnungen, die seit Home Assistant 2026.11 beim Start geloggt werden ("provides the deprecated ... this will stop working in Home Assistant 2027.11"). Die neuen Namen gibt es vor 2026.11 nicht; auf einem älteren Home Assistant lösen die Climate-Entitäten dieser Version einen Fehler aus, deshalb dort nicht installieren. Angezeigte Werte, Grenzen (4-28 °C / 4-40 °C), Schrittweite und das Wiederherstellen der letzten Temperaturen nach einem Neustart sind unverändert.
- Die Statusbehandlung beim Start folgt jetzt FHEM: die zusätzliche Statusabfrage an alle 15 s nach dem Start entfällt. Stattdessen wird jeder Aktor, der keinen Statusframe gesendet hat, nach 30 s direkt gefragt und nach 60 s noch einmal (`DUOFERN_Define`: Timer 30 s, Anzahl 2, Gerätetypen `40 41 42 43 46 47 48 49 4A 4B 4C 4E 61 62 65 69 70 71 73 74`). Geräte, die die Statusabfrage an alle am Ende der Stick-Initialisierung beantwortet haben, werden nicht noch einmal gefragt. Ein fehlendes ACK (`810108AA`) auf eine dieser Startabfragen markiert das Gerät als nicht verfügbar, startet aber nicht die normale Poll-Schleife. Ein Gerät, das nach der zweiten Abfrage keinen Statusframe gesendet hat, wird als nicht verfügbar markiert (FHEM: Zustand `MISSING STATUS`), weil der Stick nur bestätigt, dass er eine Statusabfrage angenommen hat, und kein `810108AA` meldet, wenn das Gerät stumm bleibt. Der nächste Statusframe macht das Gerät wieder verfügbar; seine Tasten, auch "Status abfragen", bleiben nutzbar. Bei Mehrkanal-Geräten bleibt der Unterkanal `00` außen vor, wie bei einem fehlenden ACK. Die Liste der Geräte, die nicht geantwortet haben, wird in `.storage/duofern.<entry_id>.missing_status` gespeichert (`homeassistant.helpers.storage.Store`): ein solches Gerät startet nach dem nächsten Neustart als nicht verfügbar, statt noch 90 s lang seine wiederhergestellten Werte zu zeigen (FHEM behält `MISSING STATUS` in seinem Statefile). Nur Geräte auf dieser Liste sind betroffen, alle anderen Geräte starten wie bisher als verfügbar. Ein Statusframe entfernt das Gerät aus der Liste, und die Datei wird zusammen mit dem Konfigurationseintrag gelöscht. Die Abfragen einer Runde werden im Abstand von 1 s gesendet (FHEM sendet sie ohne Pause): die Geräte antworten 0,2-0,3 s, nachdem der Stick eine Abfrage angenommen hat, und bei direkt aufeinanderfolgenden Abfragen wurde ein erreichbares Gerät wiederholt nicht gehört und landete als nicht verfügbar.
- SX5 (`0x4E`): die Tasten "Abenddämmerung", "Morgendämmerung" und "Umschalten" entfallen. FHEMs `%setsSX5` enthält keinen dieser Befehle.
- Universalaktor (`0x43`): die Reset-Tasten gibt es nur einmal je physischem Gerät, auf Kanal 01 (FHEM bietet `reset` am Basisgerät an, nicht je Kanal). Die beiden Reset-Tasten auf Kanal 02 entfallen.
- Verzeichnis `tools/` entfernt (`pair_duofern.py`, `test_duofern.py`); die Skripte waren gegen eine ältere interne API geschrieben.
- Umweltsensor (`0x69`) Sensoren "aktive Grenzwerte" (Sonne / Wind / Temperatur) stellen ihren letzten Zustand nach einem Neustart oder Reload nicht mehr wieder her. Die Liste wird nur aus Start-/Ende-Ereignissen gebildet, und Ereignisse, die passieren, während Home Assistant nicht läuft, gehen verloren, deshalb könnte eine wiederhergestellte Liste einen Grenzwert als aktiv zeigen, der längst beendet ist. Der Zustand ist jetzt `unknown`, bis das erste Start-/Ende-Ereignis dieses Typs empfangen wurde.
- Batterie-Sensor: der Bewegungsmelder (`0x65`) bekommt keine Batterie-Entität mehr. Er hängt am Netz (230 V, Rademacher-Anleitung des 9484), es ist also kein Batteriestand zu erwarten und die Entität blieb immer `unknown`; eine vorhandene wird beim nächsten Start entfernt. Der Batterie-Sensor wird jetzt genau für die Gerätetypen angelegt, von denen bekannt ist, dass sie einen Batteriestand melden: Rauchmelder (`0xAB`) und Fenster-Tür-Kontakt (`0xAC`) über den Batterie-Frame `0FFF1323`, Heizkörperantrieb (`0xE1`) über seinen Statusframe. Die zusätzliche Bedingung "Batteriedaten schon gespeichert" entfällt: diese Daten liegen nur im Speicher und sind beim Einrichten der Plattformen leer, deshalb wurde darüber nie ein Sensor angelegt. Batterie-Frames anderer Geräte werden wie bisher gespeichert (wie in FHEM, ohne Typprüfung) und als Attribute `battery_level` / `battery_state` angezeigt. Kommentare in `sensor.py` korrigiert.

## [v2.3.10]

Internes Update - keine Änderungen

## [v2.3.9]

### Hinzugefügt
- Raumthermostat (0x73): die Climate-Entität meldet jetzt `hvac_action`, sodass die Thermostat-Karte von HA und HomeKit (über die HomeKit Bridge) anzeigen, ob das Thermostat gerade heizt. Abgeleitet aus dem vorhandenen Wert `output` (Format 27, StatusID 166, Wortposition 0, Bit 3): `on` → `heating`; `off` → `idle`, oder `off`, wenn die Solltemperatur auf dem Minimum von 4,0 °C steht (HVACMode.OFF). `output` wird zuerst ausgewertet, sodass ein Relais, das bei einem Soll von 4,0 °C eingeschaltet ist (z. B. durch den Frostschutz des Geräts), trotzdem als `heating` gemeldet wird. Bestätigt mit echten RX/TX-Mitschnitten eines 0x73 mit Firmware 2.2: das Bit wechselte in beiden Richtungen genau mit dem hörbaren Klicken des Relais, bei Sollwertänderungen aus HA und über die Gerätetasten, mit manualMode an und aus, und das Gerät sendet jede Änderung ungefragt innerhalb von 1-2 s, sodass kein Polling nötig ist. Geräte ohne den Wert `output` (0xE1, Format 29) geben `None` zurück, ihr Verhalten ist also unverändert. Danke an @apfelflo89 für den Vorschlag und die ausführlichen Frame-Mitschnitte.

### Behoben
- Die Docstrings in `climate.py` beschrieben HVACMode.OFF als "manualMode=on with desired-temp at minimum (FHEM behaviour)" und "equivalent to FHEM off". Der Code setzt nur desired-temp auf 4,0 °C und fasst manualMode nicht an, und FHEMs `%setsThermostat` hat keinen Befehl `off`. Docstrings korrigiert, keine Funktionsänderung.

## [v2.3.8]

### Behoben
- Rollläden mit Rohrmotor-Aktor (0x42) wurden nach jeder Statusabfrage `unknown` und verloren alle Attribute, auch nach der Statusabfrage an alle, die bei der Stick-Initialisierung nach einem Neustart von Home Assistant gesendet wird. Auf eine Statusabfrage antworten 0x42-Geräte (geprüft mit Firmware 3.3) mit einem vollständigen Statusframe `0x23`, gefolgt etwa 1,3 s später von einem zweiten Frame im Format `0x26` (Ziel `FFFFFF`, keine Positionsdaten). `DuoFernDecoder.is_status_response()` nahm den `0x26`-Frame an, und da `STATUS_GROUPS["26"]` leer ist, gab `parse_status()` einen leeren `ParsedStatus` zurück, den `_handle_status()` über den gerade vom `0x23`-Frame gesetzten Zustand speicherte. `is_status_response()` lehnt das Format `0x26` jetzt genauso ab wie `0x2A` und `0x2C`, deshalb wird der Frame in `_dispatch()` verworfen (keine andere Prüfung passt auf ihn). Das entspricht FHEM, wo `%statusGroups{"26"}` leer ist und für dieses Format weder Messwerte noch Zustand geschrieben werden. Geprüft mit den gemeldeten Frames: vor der Änderung erzeugte der `0x26`-Frame `position None` und leere Messwerte, nach der Änderung wird er nicht mehr als Statusframe behandelt, während der `0x23`-Frame weiterhin vollständig geparst wird (position 100, runningTime 20, Version 3.3, alle Automatik-Flags). Danke an @apfelflo89 für die Analyse, die Frame-Mitschnitte und den getesteten Fix.

## [v2.3.7]

### Behoben
- Alle Stellen mit dem veralteten Muster `device_registry.async_get_or_create(via_device=...)` durch `via_device_id` ersetzt, entsprechend der Migration der Geräte-Registry in HA (veraltet seit 2026.8, entfernt in 2027.8). Die eigene `DeviceEntry.id` des Sticks, die beim Anlegen des USB-Stick-Geräts in `__init__.py` zurückgegeben wird, wird jetzt am Coordinator gespeichert (`coordinator.stick_device_id`) und von der `DeviceInfo` jeder Entität verwendet statt der Suche über das Identifier-Paar. Betroffen: `binary_sensor.py`, `climate.py`, `cover.py`, `event.py`, `light.py`, `sensor.py`, `switch.py` (13 Aufrufstellen).
- Alle Stellen mit dem veralteten `device_registry.async_get_device(identifiers=...)` durch `async_get_device_by_identifier((DOMAIN, hex_code), config_entry_id)` ersetzt, nach derselben HA-Migration. Betroffen waren dieselben 7 Plattform-Dateien (insgesamt 9 Aufrufstellen), alle in der Abgleichslogik für sw_version/serial_number in `_handle_coordinator_update`/`async_added_to_hass`.
- Keine Funktionsänderung an der Struktur von Geräten und Entitäten - es ist eine reine API-Migration, um die Deprecation-Warnungen beim Start zu beseitigen; geprüft gegen die offiziellen Beiträge im Home-Assistant-Entwicklerblog zur Migration der Geräte-Registry auf einen einzelnen Konfigurationseintrag (2026-07-21) und zur Fortsetzung (2026-08-24).

## [v2.3.6]

### Behoben
- `build_desired_temp_command` (protocol.py) schrieb den Wert der Wunschtemperatur (`ww`) in die Frame-Bytes 8-9 statt 7-8 - ein Versatz um eins gegenüber der FHEM-Vorlage `"0722tt0000wwww000000"`. Dadurch lag der 16-Bit-Temperaturwert auf der Leitung ein Byte zu weit rechts, und der Raumthermostat (0x73) dekodierte einen Rohwert nahe null und fiel auf seinen Frostschutz-Standardwert zurück (desired-temp=4,0 °C, angezeigt als HVACMode.OFF), sobald eine Temperatur über die Climate-Karte von HA gesetzt wurde. Behoben, indem in f[7]/f[8] statt f[8]/f[9] geschrieben wird. Geprüft gegen einen echten TX/RX-Mitschnitt - die korrigierte Kodierung erzeugt für einen Sollwert von 17,0 °C Byte für Byte den von FHEM erwarteten Frame. build_level_command und build_hsa_command verwenden andere Codepfade und haben diesen Fehler nicht.

## [v2.3.5]

- **Behoben: optimistischer Ein/Aus-Zustand nach einem Schaltbefehl lief bei Schalttypen mit Kanal still ins Leere** - die optimistische Zustandsänderung von `_set_level()` vor dem Statusframe suchte das Gerät über den reinen `hex`, aber `DuoFernSwitch`-Instanzen für Gerätetypen mit Kanal (die Kanäle von `0x43` und der Aktor auf Kanal "01" von `0x65`/`0x74`) stehen in `self.data.devices` unter `full_hex` (hex + Kanal). Die Suche über den reinen `hex` fand nichts, deshalb zeigte der Schalter kurz den falschen Zustand, bis der nächste echte Statusframe kam. Dieselbe Fehlerklasse wie bei `_set_moving()`, das für Rollläden schon in v2.3.4 auf dieselbe Weise behoben wurde. `DuoFernSwitch` trägt jetzt auch den Gerätecode mit Kanal, damit der Fix tatsächlich greift; Schalttypen ohne Kanal (`0x46`/`0x71`) sind nicht betroffen, da `full_hex` bei ihnen gleich `hex` ist.

- **Behoben: die Rollladenkarte des SX5 (`0x4E`) zeigte fünf Werte doppelt** - `automaticClosing`, `openSpeed`, `2000cycleAlarm`, `backJump` und `10minuteAlarm` hatten je eine eigene Select-/Switch-Entität, erschienen aber zusätzlich noch als rohes Attribut auf der Rollladenkarte. Dieselbe Art Doppelung war für obstacle/block/lightCurtain schon vermieden, wurde beim Hinzufügen dieser Entitäten aber nicht angewendet. `wicketDoor`/`light` bleiben zu Recht reine Attribute (es gibt keinen Setz-Befehl dafür).

- **Neu: Hinderniserkennung für RolloTron (`0x40`/`0x41`/`0x61`)** - eine neue `binary_sensor`-Entität "Hindernis", voll als Zustands-Auslöser in Automationen nutzbar, wie der vorhandene Hindernissensor von Rohrmotor/SX5. Nirgends in FHEMs `30_DUOFERN.pm` dokumentiert - das Statusformat des RolloTron ("21") hat in FHEMs eigenen `%statusGroups` überhaupt kein Feld für obstacle/block, und selbst die Wortposition, die Rohrmotor/SX5 für obstacle/block nutzen (Wortposition 2), ist hier schon vollständig mit `ventilatingPosition`/`ventilatingMode` belegt. Gefunden in echten Geräteframes (RolloTron Comfort Master, `0x61`): im High-Byte der Wortposition 4 wechselt Bit 7 (Bit 15 des 16-Bit-Worts) genau dann von 0 auf 1, wenn Homepilot den Rollladen als "Hindernis erkannt" meldet, und blieb bei fremden Positionsänderungs-Frames eines zweiten Geräts 0. Dafür wurde eine neue eigene StatusID `900` (nicht aus FHEM) angelegt. Bewusst nur Hindernis - keine Entität `block`, da keine echten Daten eine Bitposition für die Blockiererkennung in dieser Gerätefamilie bestätigen, und eine unbestätigte Entität würde dauerhaft "unbekannt" bleiben. Eingeschaltet für alle drei RolloTron-Varianten (`0x40`, `0x41`, `0x61`), da sie dasselbe Statusformat haben, auch wenn nur `0x61` real geprüft ist. Vielen Dank an @hipp0o für die Frame-Mitschnitte, die das möglich gemacht haben!

## [v2.3.4] - 2026-08-04

- **Behoben: die Kodierung des Winkels für `triggerSunDirection` war für die meisten Kombinationen aus Winkel und Bereich falsch** - die Formel (übersetzt aus dem `wCmds`-Set-Handler von FHEM) verwendete einfaches Abschneiden auf Ganzzahl und eine reduzierende Begrenzung für Werte, die das 4-Bit-Winkelfeld überlaufen. Beides war falsch: Pythons `int()` schneidet negative Zwischenwerte anders ab als positive (22,5° und 45° fielen auf denselben internen Index), und das echte Gerät nutzt natürlichen 4-Bit-Überlauf, nicht die Begrenzung von FHEM - bestätigt durch Dekodieren eines echten mitgeschnittenen Registerbytes für 22,5°/Bereich 90° (`0xA1`), das die alte Begrenzungslogik zu `0xAD` (292,5°) verfälscht hätte. Behoben mit `math.floor()` statt `int()` und Überlauf mit `& 0x0F` statt der Begrenzung. Geprüft gegen alle 14 bestätigten gültigen Homepilot-Winkel × 4 bestätigte gültige Bereiche (56 Kombinationen) ohne Abweichung, dazu alle 3 zuvor mitgeschnittenen echten Gerätebytes.
- **Behoben: mehrere Wertebereiche des Umweltsensors waren falsch oder unbestätigt** - "Sonne erkennen nach" / "Schatten erkennen nach" von 1-30 auf die bestätigten 1-32 korrigiert (ein Fehler um zwei bei der ursprünglichen Herleitung aus der Bitbreite). Die Zielrichtung "Sonnenrichtung" von einer stufenlosen Zahl (0-337,5° in Schritten von 22,5° - die stillschweigend ungültige Werte zugelassen hätte) in ein Select mit genau 14 bestätigten Homepilot-Werten umgewandelt. Alle anderen bisher unbestätigten Bereiche (Sonne Helligkeit 1-100, Wind, Temperatur, Helligkeit Morgen-/Abenddämmerung, "Ab Temperatur von") sind jetzt anhand der echten Homepilot-Regler als richtig bestätigt - die aktualisierte Tabelle steht in der README.
- **7 tote Coordinator-Methoden entfernt** - die ursprünglichen Setter mit durch Leerzeichen getrennten Strings (`async_set_trigger_wind/temperature/dawn/dusk/sun/sun_direction/sun_height`) hinter den inzwischen entfernten Auslöser-Entitäten aus `text.py` hatten keinen Aufrufer mehr, nachdem die strukturierte Oberfläche (v2.3.3) sie ersetzt hatte, und enthielten noch eine aktive Kopie des oben beschriebenen Fehlers bei der Winkelkodierung. Entfernt, statt sie als ungenutzten toten Code liegen zu lassen.
- **Behoben: mehrere neue Umweltsensor-Entitäten zeigten nur den Gerätenamen ("Wetterstation") ohne unterscheidende Bezeichnung** - die drei Sensoren für aktive Grenzwerte, die Ereignis-Entität Morgen-/Abenddämmerung und alle neuen Grenzwert-Entitäten vom Typ Number/Switch/Select hatten einen `translation_key`, aber keinen passenden Eintrag in `strings.json`/`en.json`/`de.json`, deshalb zeigte Home Assistant ersatzweise nur den Gerätenamen. Der Fix lief über zwei Schritte: zuerst wurde ein ausdrückliches `_attr_name` als Ersatz hinzugefügt, was die leeren Namen beseitigte, aber - da die Namensauflösung von `Entity.name` in HA `_attr_name` *vor* `translation_key` prüft und es direkt verwendet, sobald es ein String ungleich `None` ist (siehe home-assistant/core#98993 und die Entwicklerdoku von HA dazu) - die neu hinzugefügten Übersetzungen in `strings.json`/`en.json`/`de.json` stillschweigend wirkungslos machte, sodass unabhängig von der eingestellten Sprache von HA immer Englisch erschien. Korrigiert, indem jedes ausdrückliche `_attr_name` an diesen Entitäten entfernt wurde und nur noch `translation_key` + die Übersetzungsdateien verwendet werden, was tatsächlich nötig ist (deutsche Sprache in HA, deutsche Namen).
- **Behoben: die beiden Grenzwert-Zahlen "Sonne erkennen nach" / "Schatten erkennen nach" hatten kein funktionierendes Min/Max, keine Schrittweite, keine Einheit und keine Lese-/Schreibanbindung** - bei der Korrektur ihres Bereichs auf die bestätigten 1-32 (siehe oben) verloren die Einträge ihre Felder `native_step`, `native_unit_of_measurement`, `get_method` und `set_method`, die in `DuoFernGrenzwertNumberDescription` keine Standardwerte haben. Wiederhergestellt: Schritte von 1 Minute, Einheit `min` und angebunden an `get_trigger_sun_slot` / `async_set_trigger_sun_slot_sun_minutes` (bzw. `..._shadow_minutes`), sodass die beiden Regler das Gerät tatsächlich lesen und schreiben.
- **Neu: Automations-Auslöser je Grenzwert-Platz** - Sonne, Wind, Temperatur, Morgendämmerung und Abenddämmerung bieten jetzt je 5 (bzw. 10 bei den Start/Ende-Paaren) eigene Geräte-Auslöser, einen je Grenzwert-Platz, klar beschriftet (z. B. "Wind Grenzwert 3 - Start", "Temperatur Grenzwert 1 - Überschritten", "Morgendämmerung Grenzwert 2 - Ausgelöst"), sodass sich ein bestimmter Platz direkt aus der Liste im Automationseditor wählen lässt - kein Template nötig. Geräte-Auslöser legen keine neuen Entitäten an (es sind reine Metadaten für den Automationseditor), auf der Gerätekarte kommt also nichts dazu.
  - Hinweis zur Umsetzung: die Standard-Weitergabe von Geräte-Auslösern in Home Assistant (`event_trigger.async_attach_trigger`) unterstützt nur exakte Übereinstimmung der Ereignisdaten, nicht "ist Bit N dieser Bitmaske gesetzt" - `_handle_sensor_event` im Coordinator wurde so erweitert, dass es zusätzlich je gerade aktivem Grenzwert-Platz ein exakt vergleichbares `duofern_grenzwert_event` auslöst (neben dem vorhandenen `duofern_event`, das völlig unverändert bleibt), damit die neuen Auslöser das übliche, dokumentierte Weitergabe-Muster nutzen können statt eines eigenen Listeners auf dem Event-Bus.
  - Regen behält seinen bisherigen einfachen Start/Ende-Auslöser (keine Aufteilung je Platz) - die eigene "Regen"-Seite im Homepilot hat nur einen einzelnen Ein/Aus-Schalter, keine Liste Grenzwert 1-5 wie die anderen vier Gruppen.
  - Sensorgeräte außer dem Umweltsensor (0x61/`0xA5`/`0xAF`/`0xA9`/`0xAA`) sind nicht betroffen - sie behalten ihre ursprünglichen einfachen Sonne/Wind-Auslöser, da sie überhaupt kein Konzept von Grenzwerten oder mehreren Plätzen haben.

- **Neu: Bewegungsmelder (`0x65`) und Wandtaster 6fach 230V (`0x74`) unterstützen jetzt ihren zweiten Unterkanal** - beide Gerätetypen waren nur unter Kanal "01" registriert (dem vorab festgelegten Aktor-/Relais-Untergerät), deshalb erreichten ihre `sensorMsg`-Ereignisse (Bewegung Start/Ende, die 6 Tastendrücke) nie eine Entität, denn `30_DUOFERN.pm` leitet sie tatsächlich auf ein eigenes Untergerät "00" um - dasselbe Muster, das beim Umweltsensor (`0x69`) schon in einem früheren Release behoben wurde. `DEVICE_CHANNELS` registriert jetzt `["00", "01"]` für beide, und die Umleitung auf "00" in `_handle_sensor_event` deckt jetzt alle drei Gerätetypen ab (`if($code =~ m/^(65|69|74).*/)`, exakt wie FHEM) statt nur `0x69`.
  - Kanal "01" (`%setsSwitchActor` in FHEM) steht jetzt auch als richtiger Schaltaktor bereit: Ein/Aus (`switch`), Tasten Abend-/Morgendämmerung, eine Zahl Treppenhauszeit (0-3200 s) und 7 Automatik-Schalter (Morgen-/Abenddämmerung Automatik, Manueller Modus, Sonnenautomatik/-modus, Zeitautomatik, Moduswechsel, Treppenhausfunktion). Die Tasten Einstellungen zurücksetzen/Werksreset sind für diesen Kanal zu Recht ausgenommen, passend zu `%setsSwitchActor` in `30_DUOFERN.pm` (das - wie der Aktorkanal des Umweltsensors - keine Reset-Befehle hat, anders als alle anderen Schalter-/Rollladentypen).
  - `DuoFernId.is_switch`/`is_binary_sensor`/`is_remote` berücksichtigen jetzt bei `0x65`/`0x74` den Kanal, genauso wie `is_cover` es schon bei `0x69` tat: Kanal "01" gilt als Schaltaktor, Kanal "00" (oder eine ID ohne Kanal) als Sensor/Fernbedienung.
- **Behoben: Wandtaster 6fach 230V (`0x74`) hatte nur für 1 seiner 6 Tasten einen Geräte-Auslöser** - `_REMOTE_CHANNELS` führte für `0x74` nur `["01"]`; der baugleiche `0xAD` (Wandtaster 6fach Bat) führte schon korrekt alle 6. Korrigiert auf `["01", "02", "03", "04", "05", "06"]`.
- **Neu: der Aktor-Unterkanal ("01") des Umweltsensors wird jetzt als eigener Rollladentyp erkannt**, statt mit den allgemeinen Rohrmotor-/Troll-Rollläden zusammengefasst zu werden. `30_DUOFERN.pm` gibt ihm den einfachen Befehlssatz im RolloTron-Stil (`%setsDefaultRollerShutter` + `%setsUmweltsensor01`), der - anders als alle anderen Rollladentypen - keinen Befehl `reset:settings,full` hat; die Reset-Tasten sind für ihn jetzt zu Recht ausgenommen. `DuoFernId.is_cover` und die Einrichtungsschleifen für Rollläden und Tasten berücksichtigen bei `0x69` den Kanal, genauso wie an anderer Stelle schon bei der Trennung von Wetterstation und Aktor.
  - Behoben: die optimistische Zustandsänderung von `_set_moving()` vor dem Statusframe suchte das Gerät über den reinen Hex-Code, was beim Aktor des Umweltsensors (registriert als `<hex>01`) bedeutete, dass der Rollladen kurz den falschen Fahrzustand zeigte, bis der nächste echte Statusframe kam. Verwendet jetzt das `full_hex` mit Kanal.
- **Behoben: eine Entität konnte eine Domain-Migration überleben und verwaisen** - das Aufräumen veralteter Entitäten in `__init__.py` verglich reine `unique_id`-Strings, aber `unique_id` ist in der Entity-Registry von HA nur *innerhalb* einer Domain eindeutig. Als `sun_direction_angle` von einer `number`-Entität in eine `select`-Entität mit demselben `unique_id`-String migriert wurde (siehe oben), wurde die verwaiste `number.xxx_sun_direction_angle` nie entfernt, weil die neue Entität aus `select.py` denselben reinen String beisteuerte und die Aufräumprüfung glauben ließ, die alte sei noch aktuell. Alle 11 Plattformen registrieren jetzt Tupel `(domain, unique_id)` statt reiner Strings; das Aufräumen behält zur Sicherheit einen Rückfall auf reine Strings für alte Einträge.
- **Neu: das Feld für die Codes gekoppelter Geräte in der Einrichtung ist jetzt optional** - eine Einrichtung von Grund auf ohne FHEM-Export und ohne Homepilot-Zugang lässt sich jetzt mit leerer Geräteliste abschließen, die Geräte kommen danach über die Anmeldetaste (bei Erfolg automatisch hinzugefügt) oder über **Konfigurieren**/Optionen dazu. Vorher war das Feld Pflicht, und ohne mindestens einen schon bekannten Gerätecode ließ sich die Einrichtung nicht abschließen.
- **Dokumentation: Anleitung zur Wahl eines eigenen Systemcodes ergänzt** - für Benutzer ohne FHEM-Vorgeschichte und ohne Möglichkeit, den Code aus der aktuellen Homepilot-Firmware auszulesen, erklärt die README jetzt das Muster mit Präfix `6F` und 6 Hex-Ziffern, das der Stick annimmt, und die Vor- und Nachteile, jedes Gerät von Hand neu anzumelden oder zuerst über die Fernanmeldung des Homepilot zu überbrücken.
- **Behoben: die Binärsensoren "Geöffnet" und "Gekippt" des Fenster-Tür-Kontakts (`0xAC`) konnten auf an hängen bleiben** - jeder Sensor schaltete sich nur bei einem Ereignis `closed` aus (`_EVENTS_OFF = {"closed"}`); ging das Fenster direkt von `opened` nach `tilted` (oder umgekehrt) ohne Ereignis `closed` dazwischen, bekam der andere Sensor nie ein Aus-Ereignis und blieb neben dem neuen auf `on` hängen, obwohl ein Fenster immer nur in genau einem der drei Zustände sein kann. Beide Sensoren berechnen ihren Zustand jetzt bei jedem relevanten Ereignis (`opened`/`closed`/`tilted`) neu, sodass immer nur der richtige Sensor auf `on` bleibt.
- **Behoben: Umweltsensor (0x69): Maske für die Mantisse der Helligkeit war 1 Bit zu schmal.** - `parse_weather_data()` dekodiert die Helligkeit als 16-Bit-Rohwert, aufgeteilt in ein Skalierungs-Flag (Bit 10, `0x0400`: ×1 oder ×1000) und eine Mantisse. Die Maske zum Herauslösen der Mantisse war `0x01FF` (9 Bits, 0-511) - identisch mit FHEMs `30_DUOFERN.pm` (`$brightness = (hex(...) & 0x01FF) * $brightnessExp`). Echte RX-Frames über komplette Übergänge von Morgen- und Abenddämmerung zeigen, dass die rohe Mantisse gleichmäßig über 511 steigt, während das Skalierungs-Flag noch nicht gesetzt ist. Die 9-Bit-Maske verwarf Bit 9 stillschweigend, sodass jeder Wert im Bereich 512-1023 genau an dieser Grenze auf einen kleinen falschen Wert umsprang - sichtbar als scharfer Einbruch der Helligkeit im unteren Bereich um 511 lx. Maske auf `0x03FF` geändert (10 Bits, 0-1023), passend zur Bitposition des Skalierungs-Flags. Das ist eine bewusste Abweichung von FHEMs Formel - sehr wahrscheinlich auch dort ein lange bestehender, unbemerkter Fehler. Geprüft gegen ~40 echte Wetterframes eines laufenden Geräts, sowohl im unteren Bereich (bis 898, kein Sprung) als auch im Bereich ×1000 (sechs unabhängige Werte von 2.000 bis 63.000 lx, die eine physikalisch plausible Tageskurve der Helligkeit ergeben). Kein anderer Gerätetyp oder Wert ist betroffen - dieses Paar aus Maske und Flag wird im Code an genau einer Stelle verwendet.

Vielen Dank an @geraldeberle1234 für die Hilfe und das Testen!

## [v2.3.3] - 2026-08-01

- **Strukturierte Oberfläche für die Auslöser des Umweltsensors (0x69) ersetzt die 7 Texteingabefelder** - die bisherigen Text-Entitäten "Wind Trigger", "Temperature Trigger", "Dawn Trigger", "Dusk Trigger", "Sun Direction Trigger", "Sun Height Trigger" packten jeweils alle 5 Grenzwerte (Auslöse-Plätze) in einen durch Leerzeichen getrennten String (z. B. `off 15 off off off`), passend zum rohen `wCmds`-Eingabeformat von FHEM, aber umständlich in der HA-Oberfläche zu bearbeiten. Sie wurden entfernt und durch einen richtigen Satz von Bedienelementen je Platz ersetzt:
  - Eine **Auswahl des Grenzwert-Platzes** (1-5) je Auslösergruppe (Wind, Temperatur, Morgendämmerung, Abenddämmerung, Sonne) wählt, auf welchen der 5 Plätze sich die anderen Bedienelemente darunter beziehen. Diese Auswahl ist ein reines Bedienkonzept in HA und wird nicht an das Gerät geschrieben.
  - Eine **Number**-Entität je Gruppe zeigt/bearbeitet den Zielwert (z. B. Windgeschwindigkeit, Temperatur) für den gerade gewählten Platz, mit Min/Max/Schrittweite aus FHEMs `wCmds`-Tabelle, wo bestätigt, oder aus der Bitbreite des Registers abgeleitet, wo noch nicht an einem echten Gerät bestätigt.
  - Eine **Switch**-Entität je Gruppe schaltet den gerade gewählten Platz aktiv/inaktiv ("Aktiv"/"nutzen" in FHEM).
  - Neue eigene Selects für die Felder von Sonnenrichtung und Sonnenhöhe mit festen, vom Homepilot bestätigten Auswahlwerten: **Sonnenrichtung Zielrichtung**, **Sonnenrichtung Bereich** (0/45/90/135/180°), **Sonnenhöhe Zielhöhe** und **Sonnenhöhe Bereich**.
  - Alle schreiben weiterhin in dieselben Konfigurationsregister und denselben `writeConfig`-Versand wie bisher - nur die Darstellung in der Oberfläche hat sich geändert.

- **Bekannte Einschränkung** - die Min/Max-Bereiche mehrerer neuer Felder (Sonne Helligkeit/Verzögerung, "Ab Temperatur von") sind aus der Bitbreite des Registers abgeleitet statt an einem echten Homepilot-Regler bestätigt und müssen nach der Prüfung an echter Hardware eventuell erweitert oder eingeengt werden.

## [v2.3.2] - 2026-08-01

- **Auslöse-Ereignisse Morgen-/Abenddämmerung des Umweltsensors** - zwei neue Ereignis-Entitäten ("Dawn"/"Dusk") lösen auf dem Unterkanal "00" aus, wenn die `dawn`/`dusk`-sensorMsg des Geräts (0713/0709) empfangen wird. Anders als bei Sonne/Wind/Temperatur/Regen hat FHEMs `30_DUOFERN.pm` für diese beiden keine passende "Ende"-Meldung, deshalb sind sie als kurzzeitige `EventEntity`-Auslöser umgesetzt statt als dauerhafter Ein/Aus-Sensor. Der oder die aktiven Grenzwert-Plätze (1-5) werden aus der Kanal-Bitmaske des Ereignisses dekodiert und als zusätzliche Ereignisdaten übergeben.

- **Sensoren für aktive Grenzwerte bei Sonne/Wind/Temperatur** - drei neue Sensoren je Umweltsensor melden, welche der bis zu 5 eingestellten Auslöseschwellen ("Grenzwerte") gerade aktiv sind, als kommagetrennte Liste (z. B. `"1,3"`) statt als einfacher Boolean. Vorher waren das einfache Ein/Aus-Binärsensoren; `30_DUOFERN.pm` kodiert das Kanal-Byte der sensorMsg tatsächlich als 5-Bit-Bitmaske der ausgelösten Plätze, nicht als Gerätekanal, deshalb konnte ein einfacher Schalter mehrere gleichzeitig aktive Schwellen nicht richtig darstellen.

- **Regen-Binärsensor reagiert jetzt auch auf Schwellen-Ereignisse** - der Sensor "Regen erkannt" las bisher nur das fortlaufende Bit `isRaining` aus den Wetterframes. Er dekodiert jetzt auch die Schwellen-Ereignisse `startRain`/`endRain` (sensorMsg, gleicher Grenzwert-Bitmasken-Mechanismus wie oben) und verknüpft beide Quellen mit ODER. Das bestätigte Bit aus dem Wetterframe hat immer Vorrang: meldet es keinen Regen, wird auch jeder Zustand aus Schwellen-Ereignissen zurückgesetzt, sodass ein unbestätigter oder fehlender `endRain`-Frame den Sensor nie länger als ein Wetterframe-Intervall (~1 min) auf "Regen" hängen lassen kann.

- **Coordinator-Fix: sensorMsg-Ereignisse des Umweltsensors werden jetzt auf den Unterkanal "00" umgeleitet** - `30_DUOFERN.pm` leitet alle sensorMsg-Werte des Umweltsensors (und der Familie Wetterstation/Raumthermostat, Gerätetypen `0x65`/`0x69`/`0x74`) unabhängig vom rohen Kanal-Byte des Frames auf das Geräteobjekt von Kanal "00" um. Der Coordinator suchte diese Ereignisse bisher unter dem reinen Gerätecode (und löste sie dort aus), deshalb erreichten sie nie die Entitäten des Unterkanals "00". In diesem Release wurde nur `0x69` behoben; `0x65`/`0x74` haben wahrscheinlich dasselbe Problem, bleiben aber bis zu einer eigenen Untersuchung unverändert.

- **Bekannte Einschränkung** - die Funktionen Morgen-/Abenddämmerung und aktive Grenzwerte des Umweltsensors sind direkt aus `30_DUOFERN.pm` übersetzt, aber noch nicht an einem echten Gerät geprüft (es wurde noch kein echter Frame 0711/0712/0713/0709/0708/070A/070D/070E/071C/071D mitgeschnitten, der die Dekodierung der Bitmaske bestätigt).

## [v2.3.1] - 2026-08-01

- **Bekannte Einschränkung** - die Kommunikation mit dem Umweltsensor (Lesen/Schreiben der Konfigurationsregister) funktioniert korrekt, aber die Darstellung seiner Konfiguration in Oberfläche und Entitäten ist noch grob und wird verbessert.

- **Sensoren Gerätedatum/Geräteuhrzeit** - zwei neue Diagnose-Sensoren, "Device Date" und "Device Time", werden auf dem Unterkanal "00" des Umweltsensors gefüllt, wenn die Taste **Zeit abfragen** gedrückt wird. Dekodiert aus dem BCD-kodierten Antwortframe für die Zeit (`0F..1020…`), übersetzt aus `30_DUOFERN.pm`.

- **Vollständiges Schreiben der Konfigurationsregister für Breitengrad/Längengrad/Zeitzone/DCF/Regenauslöser** - diese nutzten bisher einen Platzhalter (`async_set_umweltsensor_number`), der den Wert nur loggte, oder speicherten einfache Wert-Strings, die nie in die Register kodiert wurden, die `writeConfig` tatsächlich sendet. Sie schreiben jetzt direkt in die richtigen Registerbits (`weather_config_registers`), passend zum Bit-Aufbau von `%wCmds` in `30_DUOFERN.pm`.

- **`writeConfig` neu geschrieben** - liest jetzt aus dem Speicher `weather_config_registers` je Kanal auf dem Unterkanal "00" (vorher wurden veraltete Werte `.reg0`-`.reg7` vom reinen Gerätecode gelesen), mit Prüfung der Länge je Register vor dem Senden.

- **7 neue Text-Entitäten für Auslöseschwellen** - Wind-, Temperatur-, Morgendämmerungs-, Abenddämmerungs-, Sonnen-, Sonnenrichtungs- und Sonnenhöhen-Auslöser stehen jetzt als durch Leerzeichen getrennte 5-Kanal-Textfelder auf Kanal "00" bereit, passend zum eigenen Eingabeformat von FHEM (z. B. `off 15 off off off`). Die Werte werden direkt in die Konfigurationsregister kodiert und über die Taste writeConfig an das Gerät übertragen.

- **Gebündelte Register-Aktualisierungen** - neue Hilfsfunktionen `_raw_update_reg_byte`/`_raw_update_reg_word32` + `_flush_weather_config` erlauben den 5-Kanal-Auslöser-Settern, zuerst alle Bytes im Speicher zu aktualisieren und dann eine einzige Benachrichtigung an Coordinator/HA auszulösen statt einer je Kanal.

- **Aktor-Unterkanal ("01") des Umweltsensors bekommt Entitäten wie ein Rollladen** - Zahlen Sonnenposition und Lüftungsposition, dazu die Automatik-Schalter Manueller Modus, Zeitautomatik, Morgendämmerung Automatik, Abenddämmerung Automatik, Sonnenautomatik, Sonnenmodus und Lüftungsmodus, da sich der Aktor-Unterkanal wie ein Rohrmotor-/Troll-Rollladen verhält.

- **Fenster-Tür-Kontakt** - die gekippte Stellung funktioniert jetzt.

## [v2.3.0] - 2026-07-29

- **Regen-Binärsensor für den Umweltsensor (0x69)** - ein neuer Binärsensor `moisture` ("Regen erkannt") wird auf dem Wetterstations-Unterkanal ("00") angelegt. Er wird aus dem Bit `isRaining` aktualisiert, das in jedem Wetterframe (~1 Minute) dekodiert wird, und reagiert sofort auf die Coordinator-Ereignisse `startRain`/`endRain`. Der letzte bekannte Zustand wird über HA-Neustarts wiederhergestellt.

- **Dekodierung der Wetter-Konfigurationsregister** - der Coordinator verarbeitet jetzt `getConfig`-Antworten (`0FFF1B2[1-8]`). Die 8 Konfigurations-Registerseiten des Geräts werden gesammelt und nach jedem Eintreffen dekodiert (übersetzt aus `DUOFERN_DecodeWeatherSensorConfig()` in `30_DUOFERN.pm`). Die dekodierten Werte (interval, DCF, timezone, latitude, longitude, triggerRain/Wind/Temperature/Dawn/Dusk/Sun) landen auf dem Unterkanal "00" und füllen sofort die passenden Konfigurations-Entitäten.

- **Entitäten des Aktor-Unterkanals ("01")** - der Aktor des Umweltsensors hat jetzt einen eigenen Satz Entitäten passend zu `%setsUmweltsensor01`: Zahl Laufzeit (0-100 s), Selects Windrichtung / Regenrichtung und Schalter Windautomatik / Regenautomatik / Windmodus / Regenmodus / Drehrichtungsumkehr.

- **Kanaltrennung (channel_filter)** - ein Feld `channel_filter` wurde zu `DuoFernNumberDescription`, `DuoFernSelectDescription` und `DuoFernAutomationSwitchDescription` hinzugefügt. Die Konfigurations-Entitäten des Umweltsensors sind jetzt fest auf "00" gelegt und die Aktor-Entitäten auf "01", damit entfallen Doppelungen, die vorher auf beiden Unterkanälen erschienen.

- **Kanal der Regen-Ereignisse korrigiert** - die Ereignisse `startRain` / `endRain` aus `_handle_weather_data()` wurden mit `device_code = bare_hex` und `channel = "01"` ausgegeben. Korrigiert auf `device_code = bare_hex + "00"` mit `channel = "00"`, damit der Regen-Binärsensor zu seinem eigenen hex_code passt.

## [v2.2.9] - 2026-07-29

- **Wetterwerte und Batteriestatus des Umweltsensors (0x69) korrigiert** - der Batteriestand von Untergeräten mit Kanal und die Wetterdaten von Umweltsensoren gingen verloren, weil der Coordinator sie unter dem reinen Gerätecode suchte statt unter dem Schlüssel mit Kanal-Endung ("00"), den diese Kanal-Geräte tatsächlich verwenden. Die Wetterdaten werden jetzt korrekt dem Unterkanal "00" zugeordnet, der Batteriestatus wird auf alle Unterkanäle eines Kanal-Geräts gespiegelt, und auf dem Aktor-Unterkanal ("01") des Umweltsensors werden keine toten Sensor-Entitäten mehr angelegt.

## [v2.2.8] - 2026-07-27

- **Serielle Verbindung neu konfigurierbar** - der serielle Anschluss oder die Netzwerk-URL lässt sich nach der Ersteinrichtung jetzt über **Einstellungen → Geräte & Dienste → DuoFern → ⋮ → Neu konfigurieren** ändern. Das Formular ist mit dem aktuellen Wert vorausgefüllt, zeigt gefundene USB-Anschlüsse als Vorschläge und prüft die Verbindung vor dem Speichern. Systemcode und Liste der gekoppelten Geräte bleiben unverändert.

## [v2.2.7] - 2026-07-27

- **Serielle Verbindung über Netzwerk mit ser2net** - die Integration nimmt jetzt neben lokalen seriellen Pfaden (z. B. `/dev/ttyUSB0`) auch Verbindungs-URLs `socket://host:port` und `rfc2217://host:port` an. Nützlich, wenn Home Assistant in einer VM läuft, während der DuoFern-USB-Stick an einem anderen Rechner im lokalen Netz hängt. `socket://` nutzt denselben schnellen asynchronen Transport wie eine direkte USB-Verbindung; `rfc2217://` nutzt einen Transport mit Worker-Thread, um die blockierende RFC2217-Umsetzung von PySerial zu bedienen. Bestehende USB-Einrichtungen sind überhaupt nicht betroffen. Das Feld für die serielle Verbindung in der Einrichtung zeigt jetzt gefundene USB-Anschlüsse als Vorschläge in einer Liste und erlaubt trotzdem die freie Eingabe einer Netzwerk-URL. Danke an [@MBj1703](https://github.com/MBj1703) für den ursprünglichen PR.

## [v2.2.6] - 2026-05-18

- **Weiterer Versuch, 0x49 mit Firmware < 1.4 zu beheben, das immer offen meldet** - 0x2C-Frames werden komplett ignoriert.

## [v2.2.5] - 2026-05-17

- **0x49 mit Firmware < 1.4 meldet immer offen - behoben** - offenbar senden Firmware-Versionen vor 1.4 nach dem Ende der Fahrt einen 0x2C-Frame ohne Positionsbytes.


## [v2.2.4] - 2026-03-30

- **Bereich der Rollladen-Laufzeit korrigiert: jetzt 2-255 Sekunden (wie im Homepilot)**

- **Bereich der Lamellen-Laufzeit korrigiert: jetzt 0,1-5 Sekunden in Schritten von 0,1 s (wie im Homepilot)**

## [v2.2.3] - 2026-03-27

- **Positionseinstellungen von Rollläden wurden nicht richtig übernommen und Werte waren invertiert - behoben**

- **SunMode funktionierte bei Rollläden nicht - behoben**

## [v2.2.2] - 2026-03-26

Das war nur eine erneute Veröffentlichung von v2.2.1 mit korrigierter Versionsnummer. Ein Fehler im Workflow hatte die Versionsnummer nicht aktualisiert.

## [v2.2.1] - 2026-03-25

### Release mit Code-Review & HACS-Konformität + Verbesserungen am Raumthermostat

Vollständiges Code-Review der gesamten Integration in 3 Sitzungen, mit Gegenprüfung durch einen zweiten
unabhängigen Prüfer. 23 Befunde ermittelt, 17 behoben. Alle Verbesserungen der Konformität ändern bei
bestehenden Geräten nichts an der Funktion. Dieses Release enthält zusätzlich funktionale Verbesserungen
für den Raumthermostat (0x73), auf Basis der ersten Tests an einem echten Gerät.

### Raumthermostat (0x73) - Erste Tests am echten Gerät

- **Temperaturbereich korrigiert** - der Regler für die Solltemperatur reicht jetzt von 4,0 bis 40,0 °C (vorher 28,0 °C),
  passend zur Original-Oberfläche von Rademacher und zum tatsächlichen Bereich des Geräts. Der Heizkörperantrieb (0xE1) behält
  seinen bisherigen Bereich von 4,0-28,0 °C unverändert.
- **Bereich der Temperaturschwellen korrigiert** - die Regler `temperatureThreshold1-4` reichen jetzt von 4,0 bis
  40,0 °C (vorher -40,0 bis 40,0 °C). Negative Schwellwerte sind bei diesem Gerät nicht gültig.
- **`actTempLimit` durch 4 Tasten ersetzt** - die Select-Entität "Active Temp Limit" (die immer
  "unbekannt" zeigte, weil das Gerät den gewählten Wert nicht zurückmeldet) wurde durch vier eigene
  Tasten ersetzt: "Activate Zone 1" bis "Activate Zone 4". Der zugrunde liegende Coordinator-Befehl
  (`async_set_act_temp_limit`) ist unverändert - nur die Darstellung in der Oberfläche wurde ersetzt.
- **Schalter `manualMode` und `timeAutomatic` hinzugefügt** - per rtl_433 über Funk bestätigt: das sind übliche
  Automatik-Befehle (`0x0806 FD/FE` und `0x0804 FD/FE`), gleich dem Muster bei Rollläden/Schaltern. Beide
  Schalter werden jetzt für den Raumthermostat angelegt, zusätzlich zu den vorhandenen Schaltern des Heizkörperantriebs.
- **Tasten Temp +/- entfernt** - die Tasten zum Erhöhen/Verringern wurden entfernt. Der Regler für die Solltemperatur
  ist die richtige Eingabemethode, wie beim Heizkörperantrieb.

### Verbesserungen

- **ConfigEntryNotReady** - Verbindungsfehler bei der Einrichtung lösen jetzt `ConfigEntryNotReady` aus und ermöglichen
  so die automatische Wiederholung von HA mit exponentiell wachsender Pause. Vorher wurde eine allgemeine Exception weitergereicht.
- **Lebenszyklus des DataUpdateCoordinator** - `config_entry` wird jetzt an `super().__init__()` übergeben, wodurch
  Listener beim Entladen automatisch aufgeräumt werden (HA 2024.8+). Alle Verweise von `self._config_entry`
  auf `self.config_entry` umgestellt.
- **Tasks beim Trennen aufräumen** - `async_disconnect()` bricht jetzt alle laufenden Tasks ab (Countdown fürs Anmelden,
  Countdown fürs Abmelden, Status-Timeout-Schleifen je Gerät), bevor der Stick getrennt wird. Vorher konnten diese
  Tasks das Entladen überleben und beim Reload der Integration asyncio-Warnungen auslösen.
- **unique_id bei der USB-Erkennung** - `async_step_usb` setzt jetzt eine `unique_id` aus der USB-Seriennummer,
  was doppelte Erkennungseinträge verhindert und die Erkennungskarte korrekt unterdrückt, wenn schon
  eingerichtet.
- **Funktionen der Climate-Entität** - `ClimateEntityFeature.TURN_ON` und `TURN_OFF` zu `supported_features` hinzugefügt,
  wie seit HA 2024.2 für Entitäten verlangt, die `HVACMode.OFF` anbieten.
- **HomeAssistantError für Gerät per Code anmelden** - die gesamte Fehlerbehandlung von "Gerät per Code anmelden" nutzt jetzt `HomeAssistantError`
  mit `translation_key` statt alter `persistent_notification`-Dienstaufrufe. Fehler erscheinen als
  übersetzte Toast-Meldungen in der HA-Oberfläche.
- **Wiederherstellen des Zustands von Sonnen-/Windsensoren** - `DuoFernEnvBinarySensor` (Sonnen- und Winderkennung externer
  Sensoren und des RolloTron Comfort Master) erbt jetzt von `RestoreEntity` und behält den letzten bekannten
  Zustand über HA-Neustarts.
- **Schutz bei der Migration** - `async_migrate_entry` gibt jetzt bei unbekannten künftigen Konfigurationsversionen `False` zurück
  (Downgrade-Fall), statt sie stillschweigend anzunehmen.
- **Datenschutz in der Diagnose** - `CONF_PAIRED_DEVICES` (physische Gerätecodes) wird im Diagnose-Download jetzt
  zusammen mit seriellem Anschluss und Systemcode geschwärzt.
- **CI-Workflow** - neuer GitHub-Actions-Workflow `release.yaml`, der das Feld `version`
  in `manifest.json` automatisch aus dem Git-Release-Tag aktualisiert.

### Aufräumen im Code

- 15 ungenutzte Importe in 12 Dateien entfernt (per AST-Analyse geprüft)
- Späte Importe mit `# noqa: PLC0415` an den Modulanfang verschoben; doppelte Importe von `CONF_PAIRED_DEVICES` entfernt
- `services.yaml` auf das reine Schema reduziert - `name` und `description` kommen jetzt ausschließlich aus
  `strings.json` (Standard ab HA 2024.4)
- Fest eingebauter deutscher String `"Kanal"` in den Namen von Mehrkanal-Schalter-Entitäten durch `"Channel"` ersetzt
- Block `TYPE_CHECKING` ans Ende des Importbereichs verschoben (Konvention von PEP 8 / isort)
- Gruppierung von `import re` korrigiert (keine Leerzeile zwischen Importen der Standardbibliothek)
- Log-Ebene der USB-Erkennung von INFO auf DEBUG geändert
- Typ-Annotation des Callbacks von `object` auf `Callable[[DuoFernId], None] | None` verbessert

---

## [v2.2.0] - 2026-03-24

### Neue Funktionen

#### Code-Pairing (Gerät per Code anmelden)

DuoFern-Geräte durch direkte Eingabe ihres 6-stelligen Gerätecodes in der Oberfläche von Home Assistant anmelden - kein
Tastendruck am Gerät nötig. Das entspricht der Funktion "Code anmelden" des Rademacher Homepilot.

Das Gerät muss in seinem Anmeldefenster sein (Modus RemotePair oder innerhalb von 2 Stunden nach dem Einschalten). Nur 6-stellige
Gerätecodes werden unterstützt; 10-stellige Geräte (ab 2020) müssen zuerst über den Homepilot angemeldet und dann über die
automatische Erkennung übernommen werden.

**Details zum Protokoll:** Die Umsetzung wurde per Reverse Engineering durch Vergleich von Funkmitschnitten zwischen dem
Homepilot und unserer Integration mit rtl_433 auf 434,5 MHz erarbeitet. Die entscheidende Entdeckung war, dass USB-Frame-Byte 21
(das Flag-Byte) `pay[0]` im Funkframe steuert - der Wert `0x01` schaltet den Anmeldemodus ein. Dieses
Byte war in der FHEM-Referenzumsetzung nicht dokumentiert, die immer `0x00` verwendet.

Vollständiger Anmeldeablauf: SetPairs (0x03) → StartPair (0x04) → CodePair ×2 (0x0D mit f[1]=0xFF,
f[21]=0x01) → auf die Pair-Antwort 0x06 warten → StopPair (0x05) → Konfiguration speichern → Integration neu laden.

#### Automatisches Abmelden

Wird ein Gerät während eines offenen Abmeldefensters abgemeldet, wird es jetzt automatisch aus dem
Konfigurationseintrag entfernt und die Integration neu geladen - spiegelbildlich zum automatischen Hinzufügen beim Anmelden. Vorher musste
der Gerätecode von Hand im Optionsdialog entfernt werden.

Ablauf: Unpair-Antwort 0603 empfangen → StopUnpair (0x08) → aus der Konfiguration entfernen → Reload.

#### Taste zum Stoppen von An-/Abmelden

Neue Taste auf der Gerätekarte des USB-Sticks, die ein offenes An- oder Abmeldefenster vorzeitig beendet. Nur
verfügbar (aktiv), solange gerade ein An- oder Abmeldefenster offen ist.

#### Getrennte Befehle RemotePair und CodePair

`build_remote_pair()` und `build_code_pair()` sind jetzt zwei getrennte Methoden in `protocol.py`. RemotePair
(FHEM-Original: f[1]=0x01, f[21]=0x00) bringt ein Gerät per Funk in den Anmeldemodus. CodePair (neu:
f[1]=0xFF, f[21]=0x01) meldet ein Gerät per Code an. Mit dem falschen Flag-Byte schlug RemotePair fehl -
gefunden durch Vergleich der Funkmitschnitte.

### Fehlerbehebungen

- **Alter Pair-Antwortframe verworfen** - `0x06`-Pair-Antwortframes von 6-stelligen (alten) Geräten wurden
  stillschweigend verworfen. Der serielle Parser erwartete für alle `0x06`-Meldungen 38-Byte-Frames (Protokoll ab 2020),
  aber alte Geräte senden 22-Byte-Frames. Der Parser wartete auf 16 weitere Bytes, die nie kamen, und
  leerte den Puffer dann beim Timeout. Behoben mit einem Rückfall auf 22 Bytes, wenn der Puffer einen vollständigen
  alten Frame enthält.
- **Race Condition bei "Gerät per Code anmelden"** - eine erfolgreiche Code-Anmeldung löste sofort über
  `_on_new_device_paired()` einen Reload der Konfiguration aus und trennte den Stick, bevor `StopPair` gesendet werden konnte. Der Stick blieb
  bis zum nächsten Reconnect im Anmeldemodus. Behoben, indem der Pfad der Code-Anmeldung getrennt wurde: die Pair-Antwort `0602`
  erfüllt jetzt nur das Future (kein Reload), und `async_pair_device_by_code` übernimmt den gesamten
  Ablauf - zuerst StopPair, dann Konfiguration speichern, dann Reload.
- **Doppelter Reload beim An- und Abmelden** - sowohl die Code-Anmeldung als auch das automatische Abmelden lösten den Reload der Integration
  zweimal aus. Der Timer-Task `_pairing_countdown` lief nach dem ersten Reload weiter und sendete
  ein weiteres StopPair und eine Zustandsänderung, die einen zweiten Reload auslösten. Behoben, indem alle aktiven
  Countdown-Tasks vor dem Reload abgebrochen werden.
- **Falscher Stopp-Befehl beim Timeout des Abmeldens** - `_pairing_countdown` sendete bei Ablauf des Timers immer `StopPair` (0x05),
  auch beim Abmelden. Richtig wäre `StopUnpair` (0x08) gewesen. Behoben durch einen neuen
  Parameter `unpairing` für `_pairing_countdown`, damit der richtige Stopp-Befehl gesendet wird.

---

## [v2.1.0] und [v2.1.1] - 2026-03-13

### Release mit Code-Review & Qualität

Vollständiges Code-Review der gesamten Integration. 42 Befunde im ersten Durchgang ermittelt und behoben,
10 weitere Probleme in zwei nachfolgenden Prüfrunden gefunden und behoben. v2.1.1 ist dasselbe
Release wie v2.1.0 - nur erneut veröffentlicht, nachdem Tests für HACS hinzugefügt wurden.

### Fehlerbehebungen

- **Temperaturregler verlor die Genauigkeit von 0,5 °C** - `int(value)` in `number.py` schnitt halbe Grad
  beim Raumthermostat (`0x73`) ab. Eingestellte 22,5 °C wurden stillschweigend zu 22 °C. Auf `float(value)` geändert.
- **HomeTimer (`0xA8`) und Handzentrale (`0xE0`) fehlten in `REMOTE_DEVICE_TYPES`** - beide waren
  fälschlich als Aktoren eingestuft. Sie bekamen Tasten `remotePair`/`remoteUnpair`/`remoteStop`
  (die es an diesen Geräten nicht gibt), und ihre `duofern_event`-Ereignisse wurden von `event.py`
  und `device_trigger.py` nicht richtig verarbeitet.
- **5 Phantom-Sensor-Entitäten je Sonnen-/Windsensor** - `SENSOR_DEVICE_TYPES` enthielt
  `0xA5`/`0xA9`/`0xAA`/`0xAF`, aber nur der Umweltsensor (`0x69`) sendet tatsächlich Wetterframes.
  Alle 5 Sensor-Entitäten (Helligkeit, Temperatur, Wind, Sonnenrichtung, Sonnenhöhe) waren bei den anderen Typen dauerhaft
  nicht verfügbar. Aufgeteilt in `SENSOR_DEVICE_TYPES = {0x69}` mit dokumentierter Begründung.
- **Tasten der Wetterstation des Umweltsensors (`0x69`) wurden nie angelegt** - `DEVICE_CHANNELS[0x69]` führte nur
  Kanal `"01"`. Kanal `"00"` (die Wetterstation) wurde nie registriert, deshalb wurden die Tasten `getWeather`,
  `getTime`, `getConfig`, `writeConfig` und `setTime` nie angelegt.
- **Optionsdialog lud mit veralteten Daten neu** - ein ausdrücklicher Aufruf von `async_reload` vor
  `async_create_entry` verursachte einen doppelten Reload, den ersten mit den alten Optionen (auto_discover noch nicht gespeichert).
- **HVAC-Modus zeigte nach einem Neustart OFF** - `hvac_mode` wurde aus `self.target_temperature` abgeleitet, das
  vor dem ersten echten Frame auf `TEMP_MIN` (4,0 °C) zurückfiel. Verwendet jetzt nur echte Daten und fällt
  sicher auf `HEAT` zurück.
- **obstacle/block/lightCurtain von Rollläden doppelt angezeigt** - diese Werte erschienen sowohl als eigene
  `BinarySensorEntity`-Instanzen als auch als zusätzliche Attribute an der Rollladen-Entität.
- **Doppelter Schlüssel `modeChange` in `AUTOMATION_COMMANDS`** - Python verwendete stillschweigend den letzten Eintrag.
  Beide hatten identische Nutzdaten, es war also harmlos, aber ein verstecktes Risiko für künftige Änderungen.
- **Überflüssige Zustandssuche in `_handle_weather_data`** - `state` wurde innerhalb derselben Funktion zweimal aus demselben
  Dictionary geholt.
- **Zeitstempel mit falschem Zeitzonenversatz angezeigt** - `datetime.now()` liefert eine naive Ortszeit,
  aber `dt_util.as_local()` interpretierte sie als UTC. Alle Zeitstempel (`last_seen`, `boost_start`) verwenden jetzt
  das zeitzonenbewusste `dt_util.now()`.
- **Korrekturen an den Übersetzungen:**
  - `boost_duration` stand in `de.json` unter `entity.select` statt unter `entity.number`
  - `boost_duration` fehlte in `en.json` und `strings.json` komplett
  - 7 Select-Entitäten (`motorDeadTime`, `windDirection`, `rainDirection`, `automaticClosing`,
    `openSpeed`, `actTempLimit`, `interval`) hatten keine Übersetzungen der Zustände - die Auswahllisten zeigten Rohwerte
  - `running_time_cover` und `running_time_dimmer` hatten denselben Anzeigenamen
  - `window_contact_automatic` hieß "Window open" (klingt nach einem Zustand, nicht nach einer Einstellung) - umbenannt
    in "Window Open Signal"
  - Verwaister Schlüssel `window_contact` aus den Übersetzungen von `entity.switch` entfernt

### Verbesserungen

- **Schutz beim Reconnect** - Flag `_reconnecting` hinzugefügt, um mehrere parallele Reconnect-Tasks zu verhindern, wenn
  der Stick kurz hintereinander mehrere `NOT_INITIALIZED`-Frames (81010C55) sendet
- **Erkennung eines Absturzes der Sendewarteschlange** - `DuoFernStick` verwendet jetzt einen `done_callback` am Warteschlangen-Task.
  Stürzt `_process_send_queue` ab, wird der Fehler sofort geloggt und der Coordinator stößt über
  `error_callback` einen Reconnect an. Vorher war ein Absturz völlig still - die Integration schien
  verbunden, aber es wurde nichts gesendet
- **Sicherheit beim Aufräumen veralteter Entitäten** - ist `registered_unique_ids` nach der Einrichtung der Plattformen leer (wahrscheinlich
  ein Ladefehler einer Plattform), wird das Aufräumen mit einer Warnung komplett übersprungen, statt alle Entitäten zu löschen
- **Zustand des Fenster-Tür-Kontakts wird beim Neustart wiederhergestellt** - `DuoFernWindowSensor` (`0xAC`) verwendet jetzt
  `RestoreEntity`. Vorher zeigte er nach einem Neustart immer "geschlossen" bis zum nächsten Ereignis
- **Select-Entitäten werden beim Neustart wiederhergestellt** - `DuoFernSelect` verwendet jetzt `RestoreEntity`, sodass der letzte
  bekannte Wert sofort angezeigt wird statt "unbekannt"
- **Zusammenfassung von SetPairs-Fehlern** - Geräte, die bei der Initialisierung nicht bestätigen, werden jetzt in einer Liste gesammelt
  und nach der Schleife in einer einzigen Warnung zusammengefasst
- **Prüfung `available` in Select-Entitäten** - prüft jetzt auch `coordinator.last_update_success`, damit
  Entitäten nicht verfügbar erscheinen, wenn die serielle Verbindung unterbrochen ist
- **Warnung bei Geräte-Auslösern** - `async_attach_trigger` loggt jetzt eine Warnung, wenn ein Gerät nicht gefunden wird,
  statt stillschweigend einen wirkungslosen Auslöser zurückzugeben
- **Alle asyncio-Tasks vom Lebenszyklus von HA verwaltet** - alle direkten Aufrufe von `asyncio.create_task` durch
  `hass.async_create_task` ersetzt, damit sie beim Entladen der Integration sauber abgebrochen werden
- **Späte Importe aufgeräumt** - `import datetime` in `async_set_time`, `import os`/`import serial`
  in `_check_serial_port` und 4× `from homeassistant.util import dt` in Sensor-Properties
  wurden alle auf Modulebene verschoben
- **Ungenutzter Code entfernt** - Parameter `entry_id` in `DuoFernLight`, `DuoFernSwitch`, `DuoFernCover`;
  ungenutzte Variable `dev_type` in `button.py`; doppelte Menge `EVENT_ONLY_SENSOR_TYPES` in `const.py`;
  doppelte Definitionen `_ALL_COVERS`/`_TROLL_TYPES` nach `const.py` verschoben
- **Alle Kommentare im Quellcode ins Englische übersetzt** - nach Projektkonvention
- **Irreführende Kommentare korrigiert** - Docstring des Hindernissensors, Frame-Vorlage in button.py,
  Kommentar zu `TROLL_COVER_TYPES`, Docstring des Status `windowContact`

---

## [v2.0.5] - 2026-03-11

### Fehlerbehebungen

- **Boost des Heizkörperantriebs** - Boost funktioniert jetzt wie vorgesehen - danke für die Rückmeldungen. Ich habe versucht,
 alle Randfälle zu finden, aber jemand hat noch mehr gefunden.


## [v2.0.4] - 2026-03-10

### Fehlerbehebungen

- **Taste Fernabmelden warf bei allen Gerätetypen `AttributeError`** - `build_remote_unpair()`
  fehlte in `DuoFernEncoder` in `protocol.py`. Ein Druck auf "Remote Unpair" schlug unabhängig vom Gerätetyp mit
  `type object 'DuoFernEncoder' has no attribute 'build_remote_unpair'` fehl.
  Behoben durch Umsetzung der Methode (`f[2]=0x06, f[3]=0x02`, aus `remoteUnpair` in `30_DUOFERN.pm`).

### Neue Funktionen

#### Taste zum Stoppen der Fernanmeldung

Eine neue Taste **"Stop Remote Pairing"** kommt zu allen Geräten mit Fernanmelden / Fernabmelden dazu
(alle Aktoren außer Fernbedienungen, Binärsensoren, Umweltsensoren und `0xE1`).

Ein Druck darauf beendet das Fenster für Fernan- oder -abmeldung vorzeitig, ohne auf den Timeout zu warten.
Per RTL-SDR über Funk bestätigt: `f[2]=0x06, f[3]=0x03`.

#### Live-Status des Fensterkontakts (0xE1)

Der Schalter `Window Open` des Heizkörperantriebs (`0xE1`) zeigt jetzt den **echten Gerätezustand**,
statt sich nur auf `RestoreEntity` zu verlassen. Das Gerät meldet den zuletzt über `duoSetHSA` gesetzten
Wert `windowContact` in jedem Statusframe zurück (Format 29, `byte[8] bit 5`).

Neue StatusId **188**: `pos=4, bits 5-5, map=onOff`. Bestätigt per USB-Log + RTL-SDR:
`byte[8]=0x82` → aus, `byte[8]=0xA2` → an. Das Gerät aktualisiert sich direkt nach dem CC-ACK.

`RestoreEntity` bleibt als Absicherung für die Lücke zwischen HA-Start und dem ersten Frame.

### Verbesserungen

#### Letzte bekannte Werte beim Start wiederherstellen (0xE1)

Batteriegeräte wie der Heizkörperantrieb können mehrere Minuten bis zu ihrem
ersten Statusframe brauchen. Alle `0xE1`-Entitäten zeigen jetzt direkt nach einem
HA-Neustart ihre letzten bekannten Werte statt `unknown`:

| Entität | Was wiederhergestellt wird |
|--------|-----------------|
| Climate | Solltemperatur + Ist-Temperatur |
| Sensor Ventil-Öffnungsgrad | Letzte Position (%) |
| Zahl Sendeintervall | Letzter Reglerwert |
| Zahl Boost-Dauer | Letzter Reglerwert |
| Batterie, Zuletzt gesehen, Boost gestartet | Wurden schon vorher wiederhergestellt ✓ |
| manualMode, timeAutomatic, Window Open (Schalter) | Wurden schon vorher wiederhergestellt ✓ |

Wiederhergestellte Werte dienen **nur der Anzeige** - auf ihrer Grundlage wird nichts an das Gerät gesendet.
Der erste echte Frame des Geräts überschreibt sie.

`RestoreEntity` gilt jetzt für alle `DuoFernNumber`-Entitäten (nicht nur `0xE1`) - bei
Geräten mit Netzversorgung hat das praktisch keine Wirkung, da echte Frames schnell kommen.

---

## [v2.0.3] - 2026-03-10

### Neue Funktionen

#### Boost-Modus für den Heizkörperantrieb (0xE1) - Vollständige bidirektionale Steuerung

Der Heizkörperantrieb unterstützt jetzt den **Boost-Modus**: das Ventil öffnet für eine einstellbare
Dauer ganz, um einen Raum schnell aufzuheizen.

##### Neue Entitäten

Drei neue Entitäten kommen zu allen `0xE1`-Geräten dazu:

| Entität | Typ | Beschreibung |
|--------|------|-------------|
| **Boost** | Switch | Schaltet den Boost-Modus ein / aus |
| **Boost-Dauer** | Number (4-60 min) | Dauer, die vor dem Einschalten des Boosts eingestellt wird. Nur den Regler zu verschieben sendet **nichts** an das Gerät - der Wert wird erst übertragen, wenn der Schalter Boost eingeschaltet wird |
| **Boost gestartet** | Sensor (Zeitstempel) | Wann der aktuelle (oder letzte) Boost gestartet wurde. HA stellt das als "vor 13 Minuten" dar. Bleibt über Neustarts per RestoreEntity erhalten |

##### Protokoll (per RTL-SDR über Funk bestätigt)

Die Boost-Frames wurden per Reverse Engineering aus Live-Funkmitschnitten des Homepilot ermittelt, mit:

```bash
rtl_433 -s 2.0M -f 434.5M -g 30 \
  -X "n=duofern,m=FSK_MC_ZEROBIT,s=10,r=100,preamble={10}fd4,invert" \
  -S known
```

| Frame | `f[8]` | `f[11]` | Hinweise |
|-------|--------|---------|-------|
| Boost EIN  | `0x40 \| duration_min` | `0x03` | Bit 6 = Aktiv-Flag, Bits 5-0 = Minuten (4-60) |
| Boost AUS | `0x00` | `0x02` | `f[11]=0x02` ist entscheidend - bei `0x00` ignoriert das Gerät den Befehl stillschweigend |

Der Boost-EIN-Frame kodiert außerdem die aktuelle `desired-temp` in `set_value`, damit
das Gerät den Befehl nicht ablehnt (`BB`), wenn der Sollwert von außen geändert wurde
(z. B. über den Homepilot).

##### Fehlerbehebungen (alle im Zusammenhang mit Boost)

- **Regler löste HSA-Frames aus** - das Verschieben des Reglers für die Dauer sendet keinen
  `duoSetHSA`-Frame mehr. Die Dauer wird lokal gespeichert und erst beim Einschalten des Boosts
  übertragen.
- **Wunschtemperatur hing bei 28 °C** - während eines Boosts meldet das Gerät in jedem Frame
  `desired-temp=28°C`. Der echte Sollwert des Benutzers bleibt jetzt erhalten und wird korrekt
  wiederhergestellt, auch beim ersten Frame nach dem Ende des Boosts.
- **Boost EIN nach Sollwertänderung von außen abgelehnt (BB)** - `set_value=0` im
  Boost-Frame wurde nur angenommen, wenn das Gerät noch seinen ursprünglichen Sollwert hatte. Die
  aktuelle `desired-temp` wird jetzt immer in `set_value` kodiert.
- **Regler für die Dauer sprang zurück** - das Gerät meldet im Statusframe immer die zuletzt verwendete
  Boost-Dauer und überschrieb damit den Regler. Der Reglerwert bleibt jetzt aus
  `pending_boost_duration` erhalten, solange kein Boost aktiv ist.
- **Flackern der Anzeige ("bos" / normal / "bos")** - nach dem Boost-Frame wurde wegen
  `forceResponse > 0` ein zweiter leerer HSA-Frame gesendet. Boost-Frames werden jetzt
  immer allein gesendet, genau wie beim Homepilot.
- **Boost AUS ignoriert** - bei `f[11]=0x00` ignorierte das Gerät den Abschaltbefehl
  stillschweigend. Korrigiert auf `f[11]=0x02` (über Funk bestätigt).
- **Schalter Boost sprang nach AUS wieder auf EIN** - Statusabfragen, die nach dem
  AUS-Befehl gesendet wurden, lösten Antworten des Geräts aus, die noch einen aktiven Boost zeigten. Ein neues
  Flag `boost_deactivating` unterdrückt diese F0-Frames und reiht das AUS erneut ein,
  bis das Gerät bestätigt, dass es aufgehört hat.
- **Abgelehnte Befehle (BB) gingen still verloren** - `0x81`-Frames außer CC/AA/55
  wurden nicht behandelt. Ein neues `_handle_unknown_ack()` reiht den Boost-Befehl
  für einen neuen Versuch beim nächsten Kontakt mit dem Gerät erneut ein.

---

## [v2.0.2] - 2026-03-05

### Neue Funktionen

#### Automatische Geräteerkennung (optional)
Unbekannte DuoFern-Geräte, die Frames senden, aber noch nicht in der Geräteliste stehen, können jetzt automatisch unter **Entdeckt** in Home Assistant erscheinen (`Einstellungen → Geräte & Dienste → Entdeckt`).

- Die Funktion einschalten unter **Einstellungen → Geräte & Dienste → Rademacher DuoFern → Konfigurieren → Unbekannte Geräte automatisch entdecken**
- Ein Gerät erscheint nur dann unter "Entdeckt", wenn sein Typ erkannt wird (also ein bekannter Rademacher-Gerätetyp ist, kein Funkrauschen)
- **Hinzufügen** übernimmt den Gerätecode in die Liste der gekoppelten Geräte und lädt die Integration automatisch neu
- **Ignorieren** blendet dieses Gerät dauerhaft aus - Home Assistant erledigt das selbst, es taucht nie wieder auf

#### Neu angemeldete Geräte automatisch hinzufügen
Wird ein neues Gerät über die Anmeldetaste des DuoFern-Sticks angelernt, wird sein Hex-Code jetzt automatisch in die Geräteliste der Integration geschrieben und die Integration neu geladen. Vorher musste man den Code von Hand über den Optionsdialog hinzufügen.

#### Batterie-Sensor-Entität
Batteriegeräte (Rauchmelder `0xAB`, Fenster-Tür-Kontakte `0xAC`, Bewegungsmelder `0x65` und der Heizkörperantrieb `0xE1`) bekommen jetzt eine eigene Sensor-Entität **Batterie**, sichtbar auf der Geräteseite im Abschnitt *Diagnose*. Der letzte bekannte Wert wird über Neustarts von Home Assistant wiederhergestellt.

Der Raumthermostat `0x73` ist bewusst nicht in der festen Liste der Batterie-Entitäten, weil es ihn in einer Variante mit Batterie und einer mit 230 V gibt. Er bekommt eine Batterie-Entität dynamisch, sobald ein Batterie-Frame beobachtet wurde.

### Fehlerbehebungen

- **Aufräumen veralteter Entitäten funktioniert jetzt richtig** - Entitäten, die in einer früheren Version der Integration entfernt wurden (z. B. Tasten, die für einen Gerätetyp nicht mehr gelten), werden beim Start jetzt richtig aus der Registry gelöscht. Vorher verglich die Aufräumlogik die Registry mit sich selbst, sodass nie etwas entfernt wurde.
- **Binärsensoren zeigen keine Tasten für Fernanmeldung / Statusabfrage mehr** - Rauchmelder (`0xAB`), Fensterkontakte (`0xAC`) und Bewegungsmelder (`0x65`) senden nur Ereignisse und haben keine Setz-Befehle; diese Tasten sind bei ihnen jetzt korrekt ausgenommen.
- **Attributfehler `device_type_name` behoben** - ein Frame von einem unbekannten Gerät führt nicht mehr zu einem Absturz mit `AttributeError` im Coordinator.

## [v2.0.1] - 2026-03-04

### Heizkörperantrieb (0xE1) - Komplett überarbeitet

Die Kommunikation mit dem Heizkörperantrieb wurde vollständig neu umgesetzt, passend zum tatsächlichen, vom Gerät ausgelösten HSA-Protokoll aus dem FHEM-Quellcode.

#### Protokoll-Fix: vom Gerät ausgelöstes HSA-Protokoll

Der Heizkörperantrieb nutzt ein besonderes Kommunikationsmodell: Einstellungen werden **nicht** sofort gesendet, sondern eingereiht, bis sich das Gerät mit einem Statusframe meldet. Erst dann antwortet die Integration mit einem `duoSetHSA`-Frame, der alle anstehenden Änderungen enthält. Das bildet die FHEM-Umsetzung (`%commandsHSA` / `HSAold` / `HSAtimer`) genau nach.

- **Neu:** `_schedule_hsa_update()` - Änderungen werden als anstehend gespeichert, die Oberfläche wird optimistisch aktualisiert, und an das Gerät wird sofort **nichts** gesendet
- **Neu:** `_send_hsa_if_pending()` - wird beim nächsten eingehenden Statusframe des Geräts aufgerufen, baut den `duoSetHSA`-Frame und sendet ihn
- **Neu:** `build_hsa_command()` in `protocol.py` - korrekter Frame-Aufbau `0D011D80nnnnnn...yyyyyy00` (kein Feld für den Systemcode, anders als bei anderen Frame-Typen)
- **Fix:** Temperatur, Sendeintervall, manueller Modus und Zeitautomatik werden jetzt alle korrekt über den HSA-Mechanismus übertragen
- **Fix:** Logik von `changeFlag` korrekt umgesetzt - Werte werden nur übernommen, wenn das Gerät noch den erwarteten alten Wert meldet (wie FHEM Zeile 1227)
- **Fix:** `device_readings_snapshot` wird **vor** dem optimistischen erneuten Anwenden erstellt, sodass `changeFlag` mit den echten Gerätewerten verglichen wird, nicht mit den eigenen gespeicherten

#### Temperatur setzen - Fehlerbehebungen

- **Fix:** `async_set_temperature` rief `async_set_level` auf und kodierte die Temperatur fälschlich als Pegel von 0-100 %. Ruft jetzt korrekt `async_set_desired_temp` auf
- **Fix:** `_schedule_hsa_update` aktualisiert jetzt auch `state.status.desired_temp` (nicht nur `readings["desired-temp"]`), sodass die Climate-Entität den neuen Wert sofort zeigt, ohne zurückzuspringen
- **Fix:** Kommt ein neuer Statusframe, werden anstehende Werte nach dem Parsen erneut auf `readings` und `desired_temp` angewendet, sodass die Oberfläche stabil bleibt, bis das Gerät die Änderung bestätigt

#### Sendeintervall - Fehlerbehebung

- **Fix:** Kodierungsfehler behoben: `sendingInterval` wurde mit `min=2` kodiert (`raw = value - 2`), aber FHEM verwendet `min=0` (`raw = value`). Dadurch wurden z. B. `3 min` als `raw=1` übertragen
- **Fix:** Minimum in der Oberfläche auf 2 Minuten gesetzt

#### Neue Entitäten für 0xE1

- **Neu:** Sensor **"Valve Position"** (`valvePosition`, 0-100 %) - aus StatusId 186 des Formats 29 gelesen, auf der Gerätekarte angezeigt
- **Neu:** Sensor **"Battery"** - liest `batteryPercent` aus dem Statusframe des Formats 29 (StatusId 185), mit `RestoreEntity` zum Erhalt über Neustarts
- **Neu:** Sensor **"Last Seen"** (`SensorDeviceClass.TIMESTAMP`) - zeigt, wann das letzte Signal des Geräts empfangen wurde, für alle Gerätetypen verfügbar, mit `RestoreEntity`
- **Neu:** Schalter **"Window Open"** (`windowContact`) - meldet dem Gerät ein offenes Fenster und zwingt das Ventil zu schließen (Absenkung auf 4 °C). Umbenannt von "Window Contact", um die tatsächliche Funktion besser zu beschreiben. Verwendet `RestoreEntity`, da das Gerät diesen Wert in seinem Statusframe nie zurückmeldet

#### Aufräumen der Tasten

- **Fix:** Tasten `tempUp`/`tempDown` werden jetzt nur für den Raumthermostat 0x73 angelegt, nicht für den 0xE1 - der Climate-Regler ist die richtige Eingabemethode für den Heizkörperantrieb
- **Fix:** Tasten `remotePair`, `remoteUnpair` und `getStatus` werden beim 0xE1 nicht mehr angezeigt (diese Befehle gibt es in `%setsHSA` nicht)
- **Fix:** Tasten bei Rauchmeldern (0xAB), Fenster-Tür-Kontakten (0xAC) und Bewegungsmeldern (0x65) korrekt ausgenommen - diese senden nur Ereignisse und haben keine Setz-Befehle

---

### Allgemein

#### Automatisches Anmelden neuer Geräte

- **Neu:** Wird ein neues Gerät über die Anmeldetaste des USB-Sticks angemeldet, wird sein Hex-Code automatisch in den Konfigurationseintrag zurückgeschrieben und die Integration neu geladen. Vorher musste der Hex-Code von Hand aus den Logs geholt und eingetragen werden

#### Aufräumen veralteter Entitäten - Überarbeitung

- **Fix:** Veraltete Entitäten (z. B. nach dem Entfernen eines Geräts aus der Konfiguration) wurden nicht zuverlässig entfernt. Die alte Umsetzung las die Liste der "aktuellen" Entitäten aus der Registry selbst - und löschte deshalb nie etwas
- **Neu:** Jede Plattform trägt die von ihr angelegten Unique-IDs in `coordinator.data.registered_unique_ids` ein. `_async_cleanup_stale_devices` vergleicht diese Menge mit der Registry und entfernt nur wirklich veraltete Einträge
- **Entfernt:** Plattformspezifischer Aufräumcode in `number.py` - ersetzt durch den zentralen Mechanismus

#### Weitere Korrekturen

- **Fix:** Zweite Statusabfrage an alle 15 Sekunden nach dem Start, um Geräte zu erreichen, die die erste Abfrage verpasst haben
