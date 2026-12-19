# Rademacher DuoFern Integration für Home Assistant

[English](README.md) | **Deutsch**

[![Marketplace](https://img.shields.io/badge/Marketplace-Default-41BDF5.svg)](https://www.home-assistant.io/integrations/marketplace/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Version](https://img.shields.io/badge/HA%20Version-%3E%3D%202026.11-18bcf2)](https://github.com/irstmon/homeassistant-duofern/blob/main/CHANGELOG.de.md)

[![Öffne deine Home-Assistant-Instanz und dieses Repository im Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=irstmon&repository=homeassistant-duofern&category=integration)

Eine Custom-Integration für Home Assistant für **Rademacher DuoFern**-Geräte über den DuoFern-USB-Stick.
Sie spricht direkt mit dem USB-Stick über sein serielles Protokoll - per lokalem USB oder über einen seriellen Netzwerkserver - **keine Cloud, kein Gateway, vollständig lokal**.

Entstanden als Fork von @MSchenkl und weitgehend neu geschrieben mit dem Ziel einer vollständigen Neuimplementierung auf Basis der FHEM-Module `10_DUOFERNSTICK.pm` und `30_DUOFERN.pm`, mit nahezu demselben Funktionsumfang wie das FHEM-DuoFern-Modul und der Homepilot / die SmartHome Box.

> **Neu in v2.4.0: "Gerät per Code anmelden" funktioniert jetzt mit 10-stelligen Codes.** Geräte, die seit etwa 2020 gebaut werden, haben einen 10-stelligen Code (z. B. `431234ABCD`). Alle 10 Stellen in das Feld **Gerätecode-Eingabe** eingeben und **Gerät per Code anmelden** drücken: das Gerät wird ohne Tastendruck angemeldet, wie ein 6-stelliges Gerät. Überall sonst (Geräteliste in Einrichtung und Optionen, Gerätenamen) wird ein Gerät immer nur über seine **ersten 6 Stellen** identifiziert. Siehe [Gerät per Code anmelden](#gerät-per-code-anmelden-code-pairing).

📋 **[Unterstützte Geräte & Funktionen](docs/devices.de.md)** - vollständige Gerätematrix und Entitäten je Plattform
🔧 **[Protokoll-Referenz](docs/protocol.de.md)** - Frame-Format, Init-Sequenz, Details zu Boost und Pairing

---

## Installation

**Voraussetzungen:** Home Assistant **2026.11 oder neuer** (seit v2.4.0) und ein Rademacher DuoFern-USB-Stick, lokal angeschlossen oder über einen seriellen Netzwerkserver (siehe [Serielle Verbindung über Netzwerk (ser2net)](#serielle-verbindung-über-netzwerk-ser2net)).

### Marketplace (empfohlen)

Seit Home Assistant 2026.11 ist HACS als **Marketplace** in Home Assistant eingebaut. Diese Integration steht im Standardkatalog, ein benutzerdefiniertes Repository ist nicht nötig.

1. **Einstellungen → Marketplace** öffnen (nur Administratoren; beim ersten Mal muss der Warnhinweis bestätigt werden) oder den Button oben auf dieser Seite verwenden
2. Nach **Rademacher DuoFern** suchen und öffnen
3. **Installieren** wählen, die Version prüfen und erneut **Installieren** wählen
4. Der Einrichtungsdialog öffnet sich meist direkt nach der Installation. Wird er geschlossen, lässt sich die Integration später unter **Einstellungen → Geräte & Dienste** hinzufügen. Ein Neustart ist nur nötig, wenn der Marketplace danach fragt

**Updates** erscheinen unter **Einstellungen → Updates**, zusammen mit den Release Notes. Nach dem Installieren eines Updates Home Assistant neu starten.

**Umstieg von HACS:** Beim Update von Home Assistant auf 2026.11 wird alles, was mit HACS installiert wurde, automatisch in den Marketplace übernommen und bekommt weiter Updates. Es muss nichts neu installiert werden.

### Manuell

`duofern.zip` aus dem [neuesten Release](https://github.com/irstmon/homeassistant-duofern/releases/latest) herunterladen und in das HA-Konfigurationsverzeichnis entpacken, oder den Ordner `custom_components/duofern/` dieses Repositorys dorthin kopieren:
```
/config/custom_components/duofern/
```
Danach Home Assistant neu starten.

---

## Konfiguration

### Schritt 1: Verbindung

**Einstellungen → Geräte & Dienste → Integration hinzufügen → Rademacher DuoFern** öffnen

- **Serielle Verbindung** - einen lokalen USB-Stick (z. B. `/dev/ttyUSB0`) aus der Liste wählen oder eine `ser2net`-Netzwerk-URL eintippen, z. B. `socket://192.168.1.20:2000` oder `rfc2217://192.168.1.20:2000`. Die Integration öffnet den Anschluss und prüft, ob dort ein DuoFern-Stick antwortet (sie wartet bis zu 2 s bei einem lokalen Anschluss, 5 s bei `socket://` und `rfc2217://`). Antwortet kein DuoFern-Stick, bricht die Einrichtung mit "kein DuoFern-Stick" ab
- **Systemcode** - die 6-stellige Hex-Seriennummer des Dongles (beginnt mit `6F`, z. B. `6F1A2B`). Sie steht in der bisherigen FHEM-Konfiguration (`ATTR dongle CODE`) oder auf dem Aufkleber des Sticks. Damit alle bestehenden Kopplungen erhalten bleiben, muss derselbe Code wie bisher verwendet werden! Sonst müssen alle Geräte neu angemeldet werden

#### Ich habe kein FHEM und finde meinen Systemcode nirgends

Ältere Homepilot-Versionen zeigten den Systemcode irgendwo in den Einstellungen, aber soweit bekannt **zeigt die aktuelle Homepilot-Firmware ihn nirgends mehr in der Oberfläche an**. Wer nie FHEM genutzt hat und den Code in keinem alten Export findet, kann den *ursprünglichen* Code, an den die Geräte gerade gekoppelt sind, nicht wiederherstellen - daran führt kein Weg vorbei.

Man kann **selbst einen neuen Systemcode wählen und jedes Gerät neu anmelden.** Ein Code ist gültig, solange er demselben Muster folgt, das Rademacher für seine Dongles verwendet: 6 Hex-Zeichen, beginnend mit `6F`, gefolgt von 4 beliebigen Hex-Ziffern - z. B. `6FA51C`, `6F0001`, `6FDEAD`. Jeder Wert nach diesem Muster wird akzeptiert. **Das ist nicht der Code, an den die Geräte bereits gekoppelt sind**, deshalb muss jedes einzelne Gerät komplett neu angemeldet werden ([Druck auf die Anmeldetaste am Gerät](#anmelden-per-set-taste) oder [Gerät per Code anmelden](#gerät-per-code-anmelden-code-pairing) mit dem auf dem Gerät aufgedruckten Code: 6 Stellen, oder alle 10 Stellen bei Geräten, die seit etwa 2020 gebaut werden), bevor es auf diese Integration reagiert.

**Läuft Homepilot noch und ist erreichbar**, lässt sich für die meisten Geräte die Fernanmeldung nutzen, statt alles von Hand neu anzumelden. Ein Gerät über Homepilot in den Fernanmeldemodus versetzen, dann - sobald der Stick in HA eingerichtet ist - den Stick ebenfalls in den Anmeldemodus versetzen und die Geräte so nacheinander hinzufügen. Einige Geräte haben gar keine Fernanmeldetaste, und noch weniger Geräte können nicht an zwei Zentralen gleichzeitig gebunden werden - der Heizkörperantrieb ist eine solche Ausnahme. So ist ein Gerät, solange Homepilot noch läuft, an beide Codes gekoppelt, die man selbst kontrolliert, bevor Homepilot außer Betrieb geht.

So oder so ist das Neuanmelden selbst sicher und umkehrbar - es braucht kein FHEM und ändert sonst nichts am Gerät. Wer einen bestehenden Code hat und ihn ohne Neuanmelden weiterverwenden will, findet unten unter [Umstieg von FHEM](#umstieg-von-fhem) alles Nötige.


### Schritt 2: Gekoppelte Geräte

Die 6-stelligen Hex-Codes der gekoppelten DuoFern-Geräte durch Kommas getrennt eingeben:

```
40AB12, 42CD34, 46EF56, 43A1B2
```

Die Gerätecodes stehen in der FHEM-Konfiguration (`ATTR device CODE`) oder auf den beiliegenden Aufklebern.

> **Hier nur 6 Stellen.** Ein Gerät wird immer über seinen 6-stelligen Code identifiziert. Zeigt der Aufkleber einen 10-stelligen Code (Geräte, die seit etwa 2020 gebaut werden, z. B. `431234ABCD`), in dieser Liste nur die **ersten 6 Stellen** (`431234`) eingeben. Ein 10-stelliger Code wird hier abgelehnt. Alle 10 Stellen werden nur für [Gerät per Code anmelden](#gerät-per-code-anmelden-code-pairing) gebraucht.

Dieses Feld ist optional - man kann es leer lassen und die Einrichtung ohne Geräte abschließen und sie danach
über **Einstellungen → Geräte & Dienste → DuoFern → Konfigurieren**, [Anmelden per Taste](#anmelden-per-set-taste) oder
[Gerät per Code anmelden](#gerät-per-code-anmelden-code-pairing) hinzufügen. Nützlich für eine Einrichtung von Grund auf ohne FHEM-Export oder
Homepilot-Zugang, aus dem sich bestehende Codes auslesen ließen - siehe [Ich habe kein FHEM und finde meinen
Systemcode nirgends](#ich-habe-kein-fhem-und-finde-meinen-systemcode-nirgends) oben.

### Geräte nach der Einrichtung verwalten

Unter **Einstellungen → Geräte & Dienste → DuoFern → Konfigurieren** lassen sich Gerätecodes hinzufügen oder entfernen (6 Stellen, gleiche Regel wie oben) und die [automatische Geräteerkennung](#automatische-geräteerkennung) ein- oder ausschalten. Die Integration wird danach automatisch neu geladen.

Im selben Dialog gibt es die Option **"Rollladen-Befehle überspringen, die schon erfüllt sind"** (standardmäßig aus). Ist sie an, werden Öffnen/Schließen, Morgendämmerung und Abenddämmerung nicht an einen Rollladen gesendet, der schon dort steht, wohin der Befehl ihn fahren würde: ganz offen bei Öffnen und Morgendämmerung, ganz geschlossen bei Schließen und Abenddämmerung, und auf seiner Sonnenposition bei Morgendämmerung mit eingeschaltetem Sonnenmodus. Manche Motoren zucken bei so einem Befehl kurz. Entschieden wird anhand der Position, die Home Assistant aus dem letzten Statusframe kennt; ist keine Position bekannt, wird der Befehl immer gesendet. Befehle, die das Gerät aus anderen Gründen ignoriert (Morgen-/Abenddämmerungsautomatik aus, manueller Modus an), werden weiterhin gesendet.

### Serielle Verbindung ändern

Um den seriellen Anschluss oder die Netzwerk-URL nach der Ersteinrichtung zu ändern: **Einstellungen → Geräte & Dienste → DuoFern → ⋮ → Neu konfigurieren**. Das Formular ist mit dem aktuellen Wert vorausgefüllt. Ein neuer Anschluss oder eine neue URL wird vor dem Speichern geöffnet und auf einen DuoFern-Stick geprüft. Bleibt der Anschluss, den die Integration gerade verwendet, wird er ohne Prüfung übernommen (Home Assistant öffnet serielle Anschlüsse exklusiv, deshalb lässt sich der Anschluss der laufenden Integration kein zweites Mal öffnen) und die Integration wird neu geladen. Systemcode und Liste der gekoppelten Geräte bleiben unverändert.

### Serielle Verbindung über Netzwerk (ser2net)

Hängt der DuoFern-USB-Stick an einem anderen Rechner als dem, auf dem Home Assistant läuft (z. B. an einem Proxmox-Host, während HA in einer VM läuft), lässt er sich mit `ser2net` über das Netzwerk bereitstellen.

Eine minimale `ser2net.yaml` für eine reine TCP-Verbindung:

```yaml
connection: &duofern
  accepter: tcp,2000
  connector: serialdev,/dev/ttyUSB0,115200n81,local
  options:
    kickolduser: true
```

Dann bei der Einrichtung im Feld **Serielle Verbindung** eingeben:

```
socket://192.168.1.20:2000
```

Für RFC2217 den Accepter auf `telnet(rfc2217),tcp,2000` ändern und Folgendes verwenden:

```
rfc2217://192.168.1.20:2000
```

Reines TCP (`socket://`) wird empfohlen - es nutzt denselben schnellen asynchronen Transport wie eine direkte USB-Verbindung. Es sollte immer nur ein Client gleichzeitig auf den Stick zugreifen. Die Beispiele oben enthalten keine Verschlüsselung und keine Authentifizierung; die Verbindung sollte in einem vertrauenswürdigen Netz bleiben.

### Automatische Geräteerkennung

Ist in den Optionen **"Unbekannte Geräte automatisch entdecken"** eingeschaltet, erscheint jedes DuoFern-Gerät, das einen Frame sendet, aber noch nicht in der Liste der gekoppelten Geräte steht, automatisch unter **Einstellungen → Geräte & Dienste → Entdeckt**:

- Das Gerät wird nur angezeigt, wenn sein Typ erkannt wird (bekanntes Rademacher-Gerät - kein Funkrauschen)
- **Hinzufügen** übernimmt es in die Liste der gekoppelten Geräte und lädt die Integration neu
- **Ignorieren** blendet es dauerhaft aus - HA erledigt das selbst, es taucht nie wieder auf

Das ist nützlich, wenn bei der Einrichtung ein Gerätecode vergessen wurde, oder um den Hex-Code eines Geräts herauszufinden, ohne in FHEM nachzusehen.

---

## Umstieg von FHEM

1. Systemcode und alle Gerätecodes aus FHEM notieren (`list TYPE=DUOFERN`)
2. Diese Integration installieren und bei der Einrichtung dieselben Codes eingeben
3. Die Kopplung ist in den DuoFern-Geräten selbst gespeichert und an den Systemcode gebunden - **solange bei der Einrichtung derselbe Systemcode verwendet wird, reagieren alle bisher gekoppelten Geräte ohne Neuanmeldung. Kein Neuanmelden nötig**
4. Alle Gerätezustände werden über die Statusabfrage beim Start automatisch aktualisiert; Geräte, die nicht antworten, werden einzeln nochmals gefragt (siehe [Allgemein](#allgemein))

---

## Weitere Funktionen

### Tasten des Sticks

Diese Tasten erscheinen auf der **Gerätekarte des DuoFern-Sticks**:

| Taste | Funktion |
|--------|-------------|
| **Kopplung starten** | Öffnet ein 60-Sekunden-Anmeldefenster. Die Anmeldetaste an einem neuen DuoFern-Gerät drücken, um es hinzuzufügen. Bei Erfolg wird das Gerät automatisch in die Konfiguration übernommen. |
| **Entkopplung starten** | Öffnet ein 60-Sekunden-Abmeldefenster. Die Abmeldetaste an einem gekoppelten Gerät drücken, um es zu entfernen. Bei Erfolg wird das Gerät automatisch aus der Konfiguration entfernt. |
| **Kopplung/Entkopplung stoppen** | Beendet ein offenes An- oder Abmeldefenster vorzeitig. Nur verfügbar, solange ein Fenster offen ist. |
| **Statusabfrage** | Sendet eine Statusabfrage an alle gekoppelten Geräte und aktualisiert alle Zustände in HA. |

### Gerät per Code anmelden (Code-Pairing)

DuoFern-Geräte durch Eingabe ihres **6- oder 10-stelligen** Gerätecodes anmelden - **ohne Tastendruck am Gerät**. Das entspricht der Funktion "Code anmelden" des Rademacher Homepilot.

**So geht's:**

1. Das Gerät in den Anmeldemodus versetzen (innerhalb von 2 Stunden nach dem Einschalten oder per Fernanmeldung)
2. Den auf dem Gerät aufgedruckten Hex-Code in das Textfeld **"Gerätecode-Eingabe"** auf der Gerätekarte des Sticks eingeben: 6 Stellen (z. B. `40AB12`) oder alle 10 Stellen bei Geräten, die seit etwa 2020 gebaut werden (z. B. `431234ABCD`)
3. Die Taste **"Gerät per Code anmelden"** drücken
4. Bei Erfolg wird das Gerät automatisch (mit seinem 6-stelligen Code) hinzugefügt und die Integration neu geladen. Steht der Code schon in der Geräteliste, ändert sich nichts und die Integration wird nicht neu geladen

**10-stellige Codes:** die ersten 6 Stellen sind der Gerätecode, die letzten 4 Stellen ein Anmeldepasswort, das nur mit der Anmeldeanfrage gesendet und nicht gespeichert wird. Nach dem Anmelden erscheint das Gerät überall mit seinem 6-stelligen Code (Geräteliste, Gerätenamen, Entitäten). Die 10-stellige Form wird nur beim Anmelden per Code angenommen (Textfeld, Taste und Aktion); die Gerätelisten in Einrichtung und Optionen nehmen nur 6 Stellen.

**Aktion `duofern.pair_device_by_code`**

Dieselbe Funktion gibt es als Aktion für Skripte und Automationen:

```yaml
action: duofern.pair_device_by_code
data:
  device_code: "40AB12"
```

| Feld | Pflicht | Beschreibung |
|---|---|---|
| `device_code` | ja | 6- oder 10-stelliger Hex-Code des anzumeldenden Geräts. Kleinbuchstaben werden akzeptiert. |

Bei Erfolg gibt die Aktion `device_code` (immer der 6-stellige Gerätecode) und `result: paired` zurück, das Gerät wird in die Geräteliste übernommen und die Integration neu geladen. Die Aktion meldet einen Fehler, wenn der Code nicht aus 6 oder 10 Hex-Ziffern besteht, wenn die Integration nicht geladen ist, wenn das Gerät die Anmeldeanfrage nicht bestätigt, sie ablehnt oder innerhalb von 10 Sekunden keine Antwort kommt.

### Anmelden per Set-Taste

1. Die **Set-Taste** am Motor drücken
2. Die Taste **"Kopplung starten"** auf der **Gerätekarte des DuoFern-Sticks** drücken
3. Der Motor fährt kurz auf und ab und bestätigt damit die Verbindung

### Timer-Flag für Fahrbefehle

Jeder Rollladen hat einen Konfigurationsschalter **Timer-Flag für Fahrbefehle** (englisch: *Timer flag for move commands*), standardmäßig aus. Ist er an, werden Öffnen, Schließen und Position setzen mit dem Timer-Flag gesendet, wie `set <device> up timer` oder `set <device> position 50 timer` in FHEM. Laut einem Bericht im FHEM-Forum fährt das Gerät dann mit seiner lokal eingestellten Geschwindigkeit, wie bei Abend- und Morgendämmerung, die dieses Flag immer tragen. Das kann von Gerätetyp und Firmware abhängen.

- Ein Befehl mit Timer-Flag wird nur ausgeführt, solange die **Zeitautomatik** des Geräts an ist (FHEM-Commandref). Bei eingeschalteter Option wird das Flag immer gesendet: bei ausgeschalteter Zeitautomatik fährt der Rollladen nicht. Der manuelle Modus schaltet die Zeitautomatik aus, deshalb ignoriert ein Rollladen im manuellen Modus bei eingeschalteter Option Öffnen, Schließen und Position setzen aus Home Assistant. In diesem Fall zeigt Home Assistant nach Öffnen oder Schließen nicht "Wird geöffnet"/"Wird geschlossen" an (wie in FHEM).
- Die Einstellung wird nur in Home Assistant gespeichert. Beim Umschalten wird nichts an das Gerät gesendet.
- Stopp, Umschalten, Abend- und Morgendämmerung sind nicht betroffen.

### Allgemein

- **Push-basiert, kein Polling** - die Geräte senden Statusänderungen selbst; HA zeigt Änderungen sofort an
- **Statusabfrage beim Start** - beim Laden der Integration sorgt eine Statusabfrage an alle Geräte für aktuelle Zustände. Aktoren, die nicht antworten, werden einzeln nochmals gefragt, eines pro Sekunde: eine erste Runde nach 30 s, eine zweite Runde 30 s später. Geräte, die dann immer noch nicht antworten, werden 30 s nach der zweiten Runde als **nicht verfügbar** angezeigt und starten nach dem nächsten Neustart als nicht verfügbar, bis sie antworten. Geräte, die geantwortet haben, starten weiterhin als verfügbar. Der nächste Statusframe eines Geräts macht es wieder verfügbar
- **Verfügbarkeit des Heizkörperantriebs** - der Heizkörperantrieb antwortet nicht auf Statusabfragen. Er wird als **nicht verfügbar** angezeigt, wenn 3 Sendeintervalle lang kein Statusframe kam (nach einem Neustart gilt das wiederhergestellte Sendeintervall, 60 min, wenn keins bekannt ist), und startet nach dem nächsten Neustart als nicht verfügbar, bis er sich wieder meldet
- **Ausfälle im Log** - jedes Gerät, das nicht verfügbar wird, wird einmal auf Info-Ebene geloggt, und einmal, wenn es wieder verfügbar ist
- **USB-Erkennung** - der Stick wird beim Einstecken automatisch über USB-VID/PID erkannt
- **Serielle Verbindung über Netzwerk** - Verbindung über `ser2net` mit URLs der Form `socket://host:port` (empfohlen) oder `rfc2217://host:port`; nützlich für virtualisierte HA-Umgebungen, bei denen der USB-Stick an einem anderen Rechner hängt
- **Batterie-Sensor** - Rauchmelder, Fenster-Tür-Kontakt und Heizkörperantrieb bekommen auf der Gerätekarte einen eigenen Diagnose-Sensor **Batterie**. Der letzte bekannte Wert bleibt über HA-Neustarts erhalten
- **Firmware-Version** - wird in den Geräteinformationen angezeigt und über Neustarts behalten
- **Sensor "Zuletzt gesehen"** - jedes Gerät bekommt einen Zeitstempel-Sensor `Zuletzt gesehen`, der bei jedem empfangenen Frame aktualisiert wird und per `RestoreEntity` erhalten bleibt. Er bleibt verfügbar, während das Gerät nicht verfügbar ist, und zeigt, wann das Gerät zuletzt gehört wurde
- **Automatische Geräteerkennung** *(optional)* - unbekannte Geräte, die Frames senden, aber noch nicht in der Liste der gekoppelten Geräte stehen, erscheinen automatisch unter "Entdeckt" in HA. Einschalten unter **Einstellungen → Geräte & Dienste → DuoFern → Konfigurieren**. Siehe [Automatische Geräteerkennung](#automatische-geräteerkennung) oben
- **Automatisch hinzufügen beim Anmelden** - wird ein neues Gerät über die Anmeldetaste des Sticks angelernt, wird sein Hex-Code automatisch in die Konfiguration geschrieben und die Integration neu geladen. Kein Suchen in Logs mehr
- **Automatisch entfernen beim Abmelden** - wird ein Gerät während eines offenen Abmeldefensters abgemeldet, wird es automatisch aus der Konfiguration entfernt und die Integration neu geladen
- **Gerät per Code anmelden** - Geräte durch direkte Eingabe ihres 6- oder 10-stelligen Codes in der Oberfläche anmelden, ohne Tastendruck am Gerät. Entspricht der Homepilot-Funktion "Code anmelden"
- **Mehrkanal-Geräte** - Geräte mit mehreren Kanälen (Universalaktor, Umweltsensor, Bewegungsmelder, Wandtaster 6fach 230V) erscheinen als ein HA-Gerät je Kanal, benannt z. B. `DuoFern Universalaktor (43AB12) Channel 01`

Die vollständige Liste der Tasten und Ereignis-Entitäten je Gerät steht in der Geräte-Referenz unter [Tasten je Gerät](docs/devices.de.md#tasten-je-gerät) und [Ereignis-Entitäten der Fernbedienungen](docs/devices.de.md#ereignis-entitäten-der-fernbedienungen).


---

## Automationen

### Hinderniserkennung (jeder Rollladen mit Hinderniserkennung)

```yaml
triggers:
  - trigger: state
    entity_id: binary_sensor.duofern_rohrmotor_xxxxxx_obstacle
    to: "on"
actions:
  - action: cover.open_cover
    target:
      entity_id: cover.duofern_rohrmotor_xxxxxx
  - action: notify.notify
    data:
      message: "Hindernis erkannt - Rollladen wieder geöffnet."
```

### Auf Tastendrücke von Fernbedienungen reagieren (Ereignis-Auslöser)

```yaml
triggers:
  - trigger: event
    event_type: duofern_event
    event_data:
      device_code: "A0XXXX"
      event: "up"
      channel: "01"
```

Oder im Automationseditor den Auslöser **Gerät** verwenden - ganz ohne YAML.

### Prüfen, ob ein Automatik-Flag aktiv ist

```yaml
condition:
  - condition: template
    value_template: >
      {{ state_attr('cover.rollotron_living_room', 'sunAutomatic') == 'on' }}
```

---

## Integration entfernen

1. **Einstellungen → Geräte & Dienste → DuoFern** öffnen.
2. Das Drei-Punkte-Menü des Eintrags öffnen und **Löschen** wählen. Alle DuoFern-Geräte und -Entitäten werden aus Home Assistant entfernt.
3. Wurde die Integration über den Marketplace installiert: **Einstellungen → Marketplace** öffnen, **Rademacher DuoFern** öffnen, das Drei-Punkte-Menü öffnen und **Deinstallieren** wählen. (Ist die Integration noch eingerichtet, bietet der Marketplace an, sie beim Deinstallieren gleich mit zu löschen; das erledigt auch Schritt 2.) Bei einer manuellen Installation den Ordner `custom_components/duofern` löschen.
4. Home Assistant neu starten.

Das Entfernen der Integration meldet nichts ab: die Geräte bleiben mit dem Systemcode des Sticks gekoppelt. Um eine Kopplung zu beenden, das Gerät zuerst abmelden (siehe [Tasten des Sticks](#tasten-des-sticks)) und danach die Integration entfernen.

## KI-Hinweis
Ja, dieses Projekt nutzt LLMs und Coding-Agenten, und das wird voraussichtlich auch so bleiben. KI wird bewusst und mit Sorgfalt eingesetzt.

Wer KI-Werkzeuge nutzt, sollte das verantwortungsvoll und transparent tun.

Persönlich: dass KI-Werkzeuge eingesetzt werden, heißt nicht, dass dieses Projekt schnell oder mühelos entstanden ist. Es steckt viel Zeit und Hingabe darin.

---

## Lizenz

MIT-Lizenz - Details in [LICENSE](LICENSE).
