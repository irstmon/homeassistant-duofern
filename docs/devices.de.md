# Unterstützte Geräte & Funktionen

[English](devices.md) | **Deutsch**

Vollständige Matrix der unterstützten Geräte und Funktionen je Plattform. Installation und Konfiguration stehen in der [Haupt-README](../README.de.md).

---

## Unterstützte Geräte

### Covers (Rollläden & Garagentore)

| Bezeichnung | Code | HA-Plattform | Getestet |
|-------------|------|-------------|:------:|
| RolloTron Standard | `0x40` | `cover` | ✅ |
| RolloTron Comfort Slave | `0x41` | `cover` | ❌ |
| Rohrmotor-Aktor | `0x42` | `cover` | ✅ |
| Rohrmotor Steuerung | `0x47` | `cover` | ❌ |
| Rohrmotor | `0x49` | `cover` | ✅ |
| Connect-Aktor | `0x4B` | `cover` | ❌ |
| Troll Basis | `0x4C` | `cover` | ❌ |
| SX5 (Garagentor) | `0x4E` | `cover` | ❌ |
| RolloTron Comfort Master | `0x61` | `cover` | ✅ |
| Troll Comfort DuoFern | `0x70` | `cover` | ❌ |

### Schalter

| Bezeichnung | Code | HA-Plattform | Getestet |
|-------------|------|-------------|:------:|
| Universalaktor (2-Kanal) | `0x43` | `switch` | ✅ |
| Steckdosenaktor (auch Universalaktor 1-Kanal) | `0x46` | `switch` | ✅ |
| Troll Comfort DuoFern (Lichtmodus) | `0x71` | `switch` | ❌ |

### Licht / Dimmer

| Bezeichnung | Code | HA-Plattform | Getestet |
|-------------|------|-------------|:------:|
| Dimmaktor | `0x48` | `light` | ❌ |
| Dimmer (9476-1) | `0x4A` | `light` | ✅ |

### Klima / Heizung

| Bezeichnung | Code | HA-Plattform | Getestet |
|-------------|------|-------------|:------:|
| Raumthermostat | `0x73` | `climate` | ✅ |
| Heizkörperantrieb | `0xE1` | `climate` | ✅ |

### Sensoren & Melder

| Bezeichnung | Code | HA-Plattform | Getestet |
|-------------|------|-------------|:------:|
| Bewegungsmelder | `0x65` | `binary_sensor`, `sensor`, `switch`, `number`, `button` | ❌ |
| Rauchmelder | `0xAB` | `binary_sensor` | ✅ |
| Fenster-Tür-Kontakt | `0xAC` | `binary_sensor` | ✅ |
| Umweltsensor | `0x69` | `sensor`, `binary_sensor`, `cover`, `event`, `number`, `select`, `switch`, `button` | ✅ |
| Sonnensensor | `0xA5` | `binary_sensor` | ✅ |
| Sonnensensor (alt) | `0xAF` | `binary_sensor` | ❌ |
| Sonnen-/Windsensor | `0xA9` | `binary_sensor` | ✅ |
| Markisenwaechter | `0xAA` | `binary_sensor` | ❌ |

`0x65` (Bewegungsmelder) wird als zwei Untergeräte angelegt, nach demselben Muster wie der Umweltsensor: Unterkanal "00" trägt den Bewegungsmelder, Unterkanal "01" ist ein Schaltaktor (`%setsSwitchActor` in FHEM) - Ein/Aus, Tasten für Abend-/Morgendämmerung, eine Treppenhauszeit und Automatik-Schalter. Siehe [Switch-Entitäten](#switch-entitäten-universalaktor-steckdosenaktor).

### Fernbedienungen & Wandtaster (nur Ereignisse)

| Bezeichnung | Code | Hinweise | Getestet |
|-------------|------|-------|:------:|
| Wandtaster | `0xA4` | Löst `duofern_event` auf dem HA-Event-Bus aus | ❌ |
| Wandtaster 6fach 230V | `0x74` | Löst `duofern_event` auf dem HA-Event-Bus aus (Unterkanal "00"); Unterkanal "01" ist ebenfalls ein Schaltaktor, wie bei `0x65` oben | ❌ |
| Wandtaster 6fach Bat | `0xAD` | Löst `duofern_event` auf dem HA-Event-Bus aus | ❌ |
| Funksender UP | `0xA7` | Löst `duofern_event` auf dem HA-Event-Bus aus | ❌ |
| Handsender (6 Gruppen / 48 Geräte) | `0xA0` | Löst `duofern_event` auf dem HA-Event-Bus aus | ✅ |
| Handsender (1 Gruppe / 48 Geräte) | `0xA1` | Löst `duofern_event` auf dem HA-Event-Bus aus | ❌ |
| Handsender (6 Gruppen / 1 Gerät) | `0xA2` | Löst `duofern_event` auf dem HA-Event-Bus aus | ❌ |
| Handsender (1 Gruppe / 1 Gerät) | `0xA3` | Löst `duofern_event` auf dem HA-Event-Bus aus | ❌ |
| HomeTimer | `0xA8` | Löst `duofern_event` auf dem HA-Event-Bus aus | ❌ |
| Handzentrale | `0xE0` | Löst `duofern_event` auf dem HA-Event-Bus aus | ❌ |

**USB-Stick:** Rademacher DuoFern USB-Stick 7000 und 9000 (VID: `0x0403`, PID: `0x6001`)

---

## Funktionen je Plattform

### Cover-Entitäten (Rollläden)

- **Öffnen / Schließen / Stopp** - normale Fahrbefehle
- **Position setzen** - auf jede Position fahren (0-100 %)
- **Taste Abenddämmerung** - fährt auf die im Gerät gespeicherte Abenddämmerungsposition mit dem im Gerät eingestellten Geschwindigkeitsprofil. Entspricht `set DEVICE dusk` in FHEM. Nicht beim SX5 (`0x4E`), FHEM hat diesen Befehl dafür nicht.
- **Taste Morgendämmerung** - fährt auf die im Gerät gespeicherte Morgendämmerungsposition. Entspricht `set DEVICE dawn` in FHEM. Nicht beim SX5.
- **Taste Umschalten** - kehrt die aktuelle Bewegung um / wechselt die Richtung. Nicht beim SX5.
- **Timer-Flag für Fahrbefehle** - Konfigurationsschalter, standardmäßig aus. Ist er an, werden Öffnen/Schließen/Position setzen mit dem Timer-Flag gesendet (FHEM `up timer`, `position <n> timer`), wodurch das Gerät laut einem Bericht im FHEM-Forum seine lokal eingestellte Geschwindigkeit verwendet. Ein Befehl mit dem Flag wird nur ausgeführt, solange die Zeitautomatik an ist; bei eingeschalteter Option fährt ein Rollladen mit ausgeschalteter Zeitautomatik (z. B. im manuellen Modus) deshalb nicht. Wird nur in Home Assistant gespeichert. Getestet an einem RolloTron Comfort Master mit Firmware 1.6, andere Geräte und Firmware-Versionen können abweichen. Siehe [Timer-Flag für Fahrbefehle](../README.de.md#timer-flag-für-fahrbefehle).
- **Push-basierte Zustandsänderungen** - Position und Fahrzustand werden in Echtzeit aktualisiert, sobald Statusframes eintreffen
- **Alle Automatik-Flags als Entitätsattribute** - sichtbar in der Detailansicht der Entität und nutzbar in Automationen:
  `dawnAutomatic`, `duskAutomatic`, `sunAutomatic`, `timeAutomatic`, `manualMode`, `sunMode`,
  `ventilatingMode`, `ventilatingPosition`, `sunPosition`, `windAutomatic`, `rainAutomatic`,
  `windMode`, `rainMode`, `windDirection`, `rainDirection`, `blindsMode`, `slatPosition`,
  `slatRunTime`, `tiltInSunPos`, `tiltInVentPos`, `reversal`, `motorDeadTime`, `runningTime`,
  und weitere - je nach Gerätetyp und Statusformat
- **Hindernis- / Blockiererkennung** - Rohrmotor (`0x49`) und SX5 (`0x4E`) bekommen eigene Binärsensor-Entitäten `obstacle` und `block`, direkt als Zustands-Auslöser in Automationen nutzbar. Der SX5 bekommt zusätzlich eine Entität `light_curtain`. Andere Rollladentypen unterstützen das eventuell auch, das ist aber nicht bestätigt - bitte ein Issue eröffnen, wenn ein Gerät in FHEM obstacle/block meldet. Für diese anderen Typen liegen noch keine echten Frames vor.
- **RolloTron-Hinderniserkennung** - RolloTron Standard/Comfort Slave/Comfort Master (`0x40`/`0x41`/`0x61`) bekommen eine eigene Binärsensor-Entität `obstacle`, nutzbar als Zustands-Auslöser. Nicht Teil von FHEM - abgeleitet aus echten Geräteframes eines Comfort Master (`0x61`). Noch keine Entität `block` - für diese Gerätefamilie ist keine Bitposition für die Blockiererkennung bestätigt.
- **SX5 Lichtschranke** - das SX5-Garagentor (0x4E) bekommt zusätzlich eine Binärsensor-Entität `light_curtain`
- **Firmware-Version** - wird nach dem ersten Statusframe in den Geräteinformationen angezeigt und über Neustarts behalten
- **Batteriezustand** - wird, wo vorhanden, als Attribut angezeigt

### Switch-Entitäten (Universalaktor, Steckdosenaktor)

- **Ein / Aus** - normale Schaltbefehle
- **Universalaktor (0x43)** - legt in HA zwei getrennte Geräte an, eines je Kanal, benannt z. B. `DuoFern Universalaktor (43AB12) Channel 01` und `... Channel 02`, jedes mit eigener Switch-Entität. Dieselbe Benennung gilt für die Kanäle von Umweltsensor, Bewegungsmelder und Wandtaster 6fach 230V
- **Alle Automatik-Flags als Attribute** - `dawnAutomatic`, `duskAutomatic`, `sunAutomatic`,
  `timeAutomatic`, `manualMode`, `sunMode`, `stairwellFunction`, `stairwellTime`, `modeChange`
- **Bewegungsmelder (0x65) / Wandtaster 6fach 230V (0x74) - Aktor-Unterkanal "01"** - beide Geräte
  legen zusätzlich ein Schaltaktor-Untergerät an (`%setsSwitchActor` in FHEM), getrennt von ihrem
  Ereignis-Unterkanal "00" (Bewegungserkennung / Tastendrücke - siehe
  [Binary-Sensor-Entitäten](#binary-sensor-entitäten-bewegung-rauch-kontakt) und
  [Ereignis-Entitäten der Fernbedienungen](#ereignis-entitäten-der-fernbedienungen)):
  - Der Aktor-Unterkanal muss getrennt vom Ereignis-Unterkanal am Stick angemeldet werden, sonst reagiert er nicht auf Befehle aus Home Assistant
  - **Ein/Aus-Schalter**, dazu **Tasten Abend-/Morgendämmerung** (siehe [Tasten je Gerät](#tasten-je-gerät))
  - **Zahl Treppenhauszeit** (0-3200 s)
  - **Automatik-Schalter**: `dawnAutomatic`, `duskAutomatic`, `manualMode`, `sunAutomatic`,
    `timeAutomatic`, `sunMode`, `modeChange`, `stairwellFunction`
  - Keine Reset-Tasten - wie beim Aktorkanal des Umweltsensors hat `%setsSwitchActor` keinen
    Befehl `reset:settings,full`, anders als alle anderen Schalter-/Rollladentypen

### Light-Entitäten (Dimmer)

- **Ein / Aus** - ganz an / ganz aus
- **Helligkeitssteuerung** - HA-Helligkeit (0-255) wird auf den DuoFern-Wert (0-100) abgebildet
- **Alle Automatik-Flags als Attribute** - `dawnAutomatic`, `duskAutomatic`, `sunAutomatic`,
  `timeAutomatic`, `manualMode`, `sunMode`, `stairwellFunction`, `stairwellTime`,
  `intermediateMode`, `intermediateValue`, `saveIntermediateOnStop`, `runningTime`

### Climate-Entitäten (Thermostate & Heizkörperantriebe)

- **Solltemperatur** - Wunschtemperatur setzen (4,0-28,0 °C beim HSA und 4,0-40,0 °C beim Raumthermostat in Schritten von 0,5 °C)
- **Ist-Temperatur** - vom Gerät gemessene Temperatur
- **HVAC-Modi** - Heizen und Aus. Aus sendet das Minimum von 4,0 °C, aber ein Sollwert von 4,0 °C ist nicht Aus: Aus wird nur durch Auswählen gesetzt, über Neustarts behalten und durch Heizen, eine neue Solltemperatur oder einen am Gerät eingestellten Sollwert über 4,0 °C beendet. Heizen nach Aus stellt den Sollwert von vor Aus wieder her (20,0 °C, wenn keiner bekannt ist)
- **Alle Messwerte als Attribute** - `temperatureThreshold1-4`, `actTempLimit`, `output`,
  `manualMode`, `timeAutomatic`; beim Heizkörperantrieb zusätzlich: `sendingInterval`
- **Schalter Manueller Modus / Zeitautomatik** - `manualMode` und `timeAutomatic` stehen für
  Raumthermostat (0x73) und Heizkörperantrieb (0xE1) als Konfigurations-Schalter zur Verfügung,
  nach demselben Muster wie bei Rollläden und Schaltern
- **Tasten für Temperaturbereiche** - vier Tasten ("Temperaturbereich 1-4 aktivieren") auf der Gerätekarte
  des Raumthermostats (0x73) aktivieren einen der vier gespeicherten Temperaturbereiche. In Automationen
  nutzbar über `button.press`. Die Schwellwerte lassen sich über die vier Zahl-Regler einstellen
  (`temperatureThreshold1-4`, 4,0-40,0 °C)
- **Sensor Ventil-Öffnungsgrad** - eigene Sensor-Entität (0-100 %) für den Heizkörperantrieb (`0xE1`), auf der Gerätekarte sichtbar
- **Batterie-Sensor** - eigene Diagnose-Sensor-Entität für den Heizkörperantrieb (`0xE1`), liest `batteryPercent` aus dem Statusframe und behält den letzten bekannten Wert über Neustarts
- **Schalter Fenster-offen-Signal** - meldet dem Heizkörperantrieb ein offenes Fenster und zwingt das Ventil sofort auf die Absenktemperatur (4 °C). Der Schalter zeigt den **echten Gerätezustand** - das Gerät meldet den zuletzt gesetzten Wert in jedem Statusframe zurück
- **Boost-Modus** - heizt einen Raum schnell auf, indem das Ventil für eine einstellbare Dauer ganz geöffnet wird:
  - **Schalter Boost** - schaltet den Boost-Modus ein / aus. Zeigt das Boost-Bit aus dem Statusframe, also auch einen am Gerät gestarteten Boost; ein normaler Sollwert von 28 °C ist kein Boost
  - **Zahl Boost-Dauer** (4-60 min) - Dauer vor dem Einschalten einstellen; nur den Regler zu verschieben sendet nichts an das Gerät
  - **Sensor Boost gestartet** (Zeitstempel) - zeigt, wann der letzte Boost eingeschaltet wurde, von HA als "vor 13 Minuten" dargestellt; bleibt über Neustarts erhalten
- **Werte beim Start wiederhergestellt** - alle `0xE1`-Entitäten (Klima-Temperaturen, Ventil-Öffnungsgrad, Sendeintervall, Boost-Dauer) zeigen direkt nach einem HA-Neustart ihre letzten bekannten Werte. Batteriegeräte können mehrere Minuten bis zu ihrem ersten Statusframe brauchen - kein `unbekannt` mehr auf der Gerätekarte
- **Nicht verfügbar nach 3 fehlenden Statusframes** - der Heizkörperantrieb antwortet nicht auf Statusabfragen, deshalb wird er als nicht verfügbar angezeigt, wenn 3 Sendeintervalle lang kein Statusframe kam, und startet nach einem Neustart als nicht verfügbar, bis er sich wieder meldet

### Binary-Sensor-Entitäten (Bewegung, Rauch, Kontakt)

- **Bewegungsmelder (0x65)** - Geräteklasse `motion`, Zustand wird über `duofern_event` aktualisiert; liegt auf Unterkanal "00" (Unterkanal "01" ist ein Schaltaktor, siehe [Switch-Entitäten](#switch-entitäten-universalaktor-steckdosenaktor))
- **Rauchmelder (0xAB)** - Geräteklasse `smoke`, Zustand wird über `duofern_event` aktualisiert; der Batteriestand bleibt über HA-Neustarts erhalten
- **Fenster-Tür-Kontakt (0xAC)** - Geräteklasse `opening`; zwei Entitäten je Gerät: `opened` und `tilted`
- **Batterie-Sensor** - Rauchmelder (`0xAB`) und Fenster-Tür-Kontakt (`0xAC`) bekommen eine eigene Diagnose-Sensor-Entität **Batterie** (0-100 %) auf der Gerätekarte. Der Bewegungsmelder (`0x65`) hängt am Netz (230 V) und hat keine. Der letzte bekannte Wert bleibt über HA-Neustarts erhalten. `battery_state` (ok/low) steht als Attribut an der Batterie-Entität

### Binary-Sensor-Entitäten (Hindernis & Blockierung)

Rollläden mit Hardware zur Hinderniserkennung bekommen je zwei eigene Binärsensor-Entitäten:

| Entität | Geräteklasse | Wird ausgelöst, wenn |
|--------|-------------|----------------|
| Hindernis | `problem` | das Gerät während der Fahrt ein Hindernis erkannt hat |
| Blockierung | `problem` | das Gerät blockiert ist und nicht fahren kann |

Das SX5-Garagentor (0x4E) bekommt zusätzlich:

| Entität | Geräteklasse | Wird ausgelöst, wenn |
|--------|-------------|----------------|
| Lichtschranke | `safety` | die Sicherheits-Lichtschranke aktiv ist |

Geräte mit bestätigter Hinderniserkennung: Rohrmotor (`0x49`), SX5 (`0x4E`). Andere Rollladentypen (Rohrmotor-Aktor `0x42`, Connect-Aktor `0x4B`, Troll Basis `0x4C`, Troll Comfort `0x70`) unterstützen obstacle/block eventuell, das ist aber nicht bestätigt - bitte ein Issue eröffnen, wenn ein Gerät das in FHEM meldet.

RolloTron Standard/Comfort Slave/Comfort Master (`0x40`/`0x41`/`0x61`) bekommen ebenfalls eine eigene Entität `obstacle`, aber keine Entität `block` - diese Gerätefamilie kommt in der FHEM-Protokollreferenz für obstacle/block überhaupt nicht vor, deshalb wurde das rein aus echten Geräteframes eines Comfort Master (`0x61`) abgeleitet, und es gibt nur einen einzigen bestätigten Testfall. Bitte ein Issue eröffnen, wenn du das an deinem Gerät bestätigen kannst oder die Bitposition für die Blockiererkennung findest.

Diese Entitäten sind in HA-Automationen **voll als Zustands-Auslöser nutzbar** - siehe Abschnitt [Automationen](../README.de.md#automationen).

### Binary-Sensor-Entitäten (Sonne & Wind)

Umweltsensoren stellen je nach Funktionsumfang eine oder zwei Binärsensor-Entitäten bereit:

| Gerät | Code | Sonnensensor | Windsensor |
|--------|------|:----------:|:-----------:|
| RolloTron Comfort Master (eingebaut) | `0x61` | ✅ | - |
| Sonnensensor | `0xA5` / `0xAF` | ✅ | - |
| Sonnen-/Windsensor | `0xA9` | ✅ | ✅ |
| Markisenwaechter | `0xAA` | - | ✅ |

Die Zustände von Sonnen- und Windsensor bleiben über `RestoreEntity` über HA-Neustarts erhalten.

### Wetterstation-Entitäten (Umweltsensor 0x69)

Der Umweltsensor stellt zwei Untergeräte bereit: den Wetterstations-Unterkanal ("00", nur lesende Sensoren + Konfiguration) und den Aktor-Unterkanal ("01", ein Ausgang wie bei Rohrmotor/Troll, gesteuert von den Auslösern für Wind/Regen/Sonne/Abend-/Morgendämmerung).

#### Unterkanal "00" - Wetterstation

Eine Sensor-Entität je Messwert, aktualisiert aus dem Wetterframe:

| Sensor | Einheit | Geräteklasse |
|--------|------|-------------|
| Helligkeit | lux | `illuminance` |
| Temperatur | °C | `temperature` |
| Wind | m/s | `wind_speed` |
| Sonnenrichtung | ° | - |
| Sonnenhöhe | ° | - |

- **Regen erkannt** - Binärsensor `moisture`. Wird aus dem Bit `isRaining` in jedem Wetterframe UND aus den Grenzwert-Ereignissen `startRain`/`endRain` (sensorMsg) aktualisiert (dieselbe Grenzwert-Bitmaske wie unten). Das bestätigte Bit aus dem Wetterframe hat immer Vorrang: meldet es keinen Regen, setzt es jeden Zustand aus einem Grenzwert-Ereignis zurück, sodass der Sensor nie länger als ein Wetterframe-Intervall (~1 min) auf "Regen" hängen bleiben kann.
- **Sensoren für aktive Grenzwerte (Sonne / Wind / Temperatur)** - drei Sensoren melden, welche der bis zu 5 eingestellten Auslöseschwellen ("Grenzwerte") gerade aktiv sind, als kommagetrennte Liste (z. B. `"1,3"`), dekodiert aus der Kanal-Bitmaske der sensorMsg. In Automationen lässt sich mit einer Template-Bedingung nach einem bestimmten Grenzwert filtern, z. B. `{{ '3' in states('sensor...wind_grenzwerte').split(',') }}` - oder man nutzt die unten beschriebenen **Geräte-Auslöser** je Grenzwert, die kein Template brauchen.
- **Ereignis-Entität Morgen-/Abenddämmerung** - eine einzelne Ereignis-Entität `Morgen-/Abenddämmerung` löst `dawn` oder `dusk` aus, wenn die zugehörige sensorMsg (0713/0709) eintrifft; FHEM kennt für diese beiden keine "Ende"-Meldung, deshalb sind sie ein kurzes Ereignis und kein dauerhafter Sensor. Welche(r) Grenzwert(e) ausgelöst hat/haben, steht in den Ereignisdaten (`grenzwerte: "1,3"`).
- **Gerätedatum / Geräteuhrzeit** - Diagnose-Sensoren, gefüllt durch Drücken der Taste **Zeit abfragen**; zeigen die interne Uhr des Umweltsensors.
- **Tasten** - **Wetterdaten abrufen**, **Zeit abfragen**, **Konfiguration abrufen**, **Konfiguration schreiben**, **Zeit synchronisieren** (überträgt die aktuelle HA-Zeit an das Gerät), dazu **Status abfragen**, **Fernanmelden** / **Fernabmelden** / **Fernanmelden/-abmelden stoppen** und **Einstellungen zurücksetzen** / **Werksreset** (einmal für den ganzen Umweltsensor, auf diesem Unterkanal).

**Automations-Auslöser für Sonne/Wind/Temperatur/Morgendämmerung/Abenddämmerung**: jede dieser fünf Gruppen bietet 5 (bzw. 10 bei den Start/Ende-Paaren) eigene Geräte-Auslöser - einen je Grenzwert-Platz, klar beschriftet, z. B. "Wind Grenzwert 3 - Start", "Temperatur Grenzwert 1 - Überschritten", "Morgendämmerung Grenzwert 2 - Ausgelöst". Im Automationseditor als Auslöser-Typ "Gerät" wählen, das Wetterstations-Gerät des Umweltsensors auswählen und dann die gewünschte Kombination aus Grenzwert und Untertyp aus der Liste wählen - kein Template nötig. Regen hat nur einen einfachen Start/Ende-Auslöser (keine Grenzwert-Liste, passend zum einzelnen Ein/Aus-Schalter für Regen im Homepilot).

Konfigurations-Entitäten (gelesen über **Konfiguration abrufen**, an das Gerät geschrieben über die Taste **Konfiguration schreiben**). **Konfiguration schreiben** wird verweigert, bis seit dem letzten Laden der Integration alle 8 Konfigurationsseiten mit **Konfiguration abrufen** gelesen wurden, damit keine Einstellung am Gerät mit Nullen überschrieben wird. Nach dem Schreiben wird die Konfiguration automatisch zurückgelesen:

| Entität | Typ | Beschreibung |
|--------|------|-------------|
| Übertragungsintervall | Select | Wie oft das Gerät Wetterframes sendet, oder "Aus" |
| DCF-Zeitsynchronisation | Switch | DCF77-Zeitsynchronisation ein-/ausschalten |
| Regenauslöser | Switch | Regen-Auslöser ein-/ausschalten |
| Breitengrad / Längengrad | Number | Standort für die Berechnung des Sonnenstands |
| Zeitzonenversatz | Number | Zeitzonenversatz (0-23) für die Sonnenberechnung |
| Grenzwert (Wind / Temperatur / Morgendämmerung / Abenddämmerung / Sonne) | Select | Wählt, auf welchen der 5 Auslöse-Plätze sich die Regler darunter beziehen - ein reines Bedienkonzept in HA, wird nicht an das Gerät geschrieben |
| Grenzwert Aktiv | Switch | Den gerade gewählten Grenzwert-Platz ein-/ausschalten (je Gruppe) |
| Wind Zielwert / Temperatur Zielwert / Morgendämmerung Helligkeit / Abenddämmerung Helligkeit / Sonne Helligkeit / Sonne erkennen nach / Schatten erkennen nach / Sonne Ab Temperatur von | Number | Der Schwellwert für den gerade gewählten Grenzwert-Platz |
| Sonnenrichtung Zielrichtung / Sonnenrichtung Bereich, Sonnenhöhe Zielhöhe / Sonnenhöhe Bereich | Select | Feste, vom Homepilot bestätigte Auswahlwerte für den gerade gewählten Sonnen-Grenzwert-Platz |
| Sonne Mit Temperatur verknüpfen | Switch | Koppelt den Sonnen-Auslöser an eine Mindesttemperatur ("Mit Temperatur verknüpfen"). Beim Ausschalten wird die Temperatur am Gerät gelöscht, wie in FHEM; HA merkt sich den letzten Wert bis zum nächsten Neustart und schreibt ihn beim Wiedereinschalten erneut |

#### Unterkanal "01" - Aktor

Verhält sich wie ein Rollladenausgang von Rohrmotor/Troll, gesteuert von den Auslösern des Unterkanals "00":

| Entität | Typ | Beschreibung |
|--------|------|-------------|
| Cover | Cover | Öffnen / Schließen / Stopp / Position setzen, dazu Tasten Abenddämmerung, Morgendämmerung und Umschalten |
| Laufzeit (Rollo) | Number | Laufzeit des Motors (0-100 s) |
| Sonnenposition / Lüftungsposition | Number | Zielpositionen (0-100 %) |
| Windrichtung / Regenrichtung | Select | Fahrtrichtung (`up`/`down`) bei Wind-/Regen-Auslöser |
| Windautomatik / Regenautomatik / Windmodus / Regenmodus / Drehrichtungsumkehr | Switch | Automatik-Flags für Wind/Regen |
| Manueller Modus / Zeitautomatik / Morgendämmerung Automatik / Abenddämmerung Automatik / Sonnenautomatik / Sonnenmodus / Lüftungsmodus | Switch | Übliche Automatik-Flags von Rollläden |

### Tasten je Gerät

| Taste | Geräte | Funktion |
|--------|---------|-------------|
| **Abenddämmerung** | Alle Rollläden außer SX5, Dimmer, dazu Schaltaktoren (Universalaktor, Steckdosenaktor und der Aktor-Unterkanal von 0x65/0x74) | Fährt auf die gespeicherte Abenddämmerungsposition |
| **Morgendämmerung** | Alle Rollläden außer SX5, Dimmer, dazu Schaltaktoren (Universalaktor, Steckdosenaktor und der Aktor-Unterkanal von 0x65/0x74) | Fährt auf die gespeicherte Morgendämmerungsposition |
| **Umschalten** | Alle Rollläden außer SX5 | Kehrt die aktuelle Bewegung um / wechselt die Richtung |
| **Einstellungen zurücksetzen** | Rollläden, Schalter, Dimmer, Raumthermostat. Einmal je physischem Gerät: auf Kanal 01 des Universalaktors (0x43) und auf dem Gerät "00" von Umweltsensor (0x69), Bewegungsmelder (0x65) und Wandtaster 6fach 230V (0x74) | Setzt die Geräteeinstellungen zurück (Kopplung bleibt) |
| **Werksreset** | Rollläden, Schalter, Dimmer, Raumthermostat. Einmal je physischem Gerät: auf Kanal 01 des Universalaktors (0x43) und auf dem Gerät "00" von Umweltsensor (0x69), Bewegungsmelder (0x65) und Wandtaster 6fach 230V (0x74) | Werkseinstellungen (Kopplung geht verloren) |
| **Fernanmelden** | Alle Geräte außer Fernbedienungen und Wandtastern (Ereigniskanal), Sonnen-/Windsensoren, Rauchmelder, Fenster-Tür-Kontakt, dem Bewegungskanal des Bewegungsmelders und dem Heizkörperantrieb | Startet die Fernanmeldung |
| **Fernabmelden** | Dieselben Geräte wie bei Fernanmelden | Hebt die Fernanmeldung auf |
| **Fernanmelden/-abmelden stoppen** | Dieselben Geräte wie bei Fernanmelden | Beendet das Fenster für Fernan-/abmeldung vorzeitig |
| **Status abfragen** | Dieselben Geräte wie bei Fernanmelden | Fragt den aktuellen Status dieses Geräts ab |
| **Temperaturbereich 1-4 aktivieren** | Raumthermostat (0x73) | Aktiviert einen der vier Temperaturbereiche (`actTempLimit`) |

### Ereignis-Entitäten der Fernbedienungen

Jeder gekoppelte Handsender oder Wandtaster bekommt in HA eine eigene **EventEntity**. Beim Drücken einer Taste löst die Entität mit der Aktion (`up`, `stop`, `down`, `stepUp`, `stepDown`, `pressed`, `on`, `off`) und der Kanalnummer aus und ist damit direkt über den **Geräte-Auslöser** im Automationseditor nutzbar - kein YAML nötig. Beim Wandtaster 6fach 230V (0x74) liegt sie auf dem Ereignis-Unterkanal "00"; alle 6 Tasten sind einzeln als Geräte-Auslöser wählbar.

---

## KI-Hinweis
Ja, dieses Projekt nutzt LLMs und Coding-Agenten, und das wird voraussichtlich auch so bleiben. KI wird bewusst und mit Sorgfalt eingesetzt.

Wer KI-Werkzeuge nutzt, sollte das verantwortungsvoll und transparent tun.

Persönlich: dass KI-Werkzeuge eingesetzt werden, heißt nicht, dass dieses Projekt schnell oder mühelos entstanden ist. Es steckt viel Zeit und Hingabe darin.
