# Protokoll

[English](protocol.md) | **Deutsch**

Technische Referenz des seriellen DuoFern-Protokolls, so wie diese Integration es umsetzt. Installation und Konfiguration stehen in der [Haupt-README](../README.de.md), die Referenz der Entitäten und Geräte unter [Unterstützte Geräte & Funktionen](devices.de.md).

---

- **Frame-Format**: feste Frames mit 22 Bytes (44 Hex-Zeichen) über UART mit 115200 Baud
- **Init-Sequenz**: Handshake in 7 Schritten (Init1 → Init2 → SetDongle → Init3 → SetPairs → InitEnd → StatusBroadcast)
- **Sendewarteschlange mit ACK-Steuerung**: immer nur ein Befehl gleichzeitig unterwegs, 5 Sekunden Timeout. Der Stick bestätigt jeden Befehl mit `81 00 ...`; das bedeutet nur, dass der Stick ihn angenommen hat. Für eine unbeantwortete Statusabfrage meldet der Stick nichts weiter (kein `810108AA`), ein stummes Gerät ist also nur am fehlenden Statusframe zu erkennen
- **Status-Poll beim Start**: nach der Statusabfrage an alle werden die Geräte der FHEM-Poll-Liste, die keinen Statusframe gesendet haben, einzeln gefragt, eines pro Sekunde (die Geräte antworten 0,2-0,3 s nach dem ACK des Sticks; bei direkt aufeinanderfolgenden Abfragen gingen Antworten verloren): eine erste Runde 30 s nach dem Start, eine zweite Runde 30 s später. Geräte, die dann immer noch nicht antworten, werden nicht verfügbar; die Liste wird gespeichert (`.storage/duofern.<entry_id>.missing_status`), sodass nach dem nächsten Neustart nur diese Geräte als nicht verfügbar starten. FHEM sendet diese Abfragen ohne Pause
- **Exklusiver serieller Anschluss** (Home Assistant 2026.11+): Home Assistant öffnet serielle Anschlüsse exklusiv. `disconnect()` wartet deshalb, bis der Anschluss wirklich freigegeben ist, bevor ein Reload ihn wieder öffnet, und "Neu konfigurieren" öffnet nicht den Anschluss, den die laufende Integration verwendet
- **Push-basierte Aktualisierung**: die Geräte senden Statusframes von sich aus; der Coordinator ruft bei jedem empfangenen Frame `async_set_updated_data()` auf
- **Positionskonvention**: DuoFern 0 = offen / 100 = geschlossen; HA 0 = geschlossen / 100 = offen (wird transparent invertiert)
- **HSA-Verfügbarkeit**: der Heizkörperantrieb antwortet nicht auf Statusabfragen und ist nicht Teil des Start-Polls. Jeder Statusframe startet einen Timer von 3 x `sendingInterval` neu (der größere Wert aus gemeldetem Wert und anstehender Änderung; nach einem Neustart der wiederhergestellte Wert der Entität Sendeintervall, 60 min, wenn keiner bekannt ist). Läuft er ab, wird das Gerät nicht verfügbar und in die gespeicherte Liste stummer Geräte aufgenommen, sodass es nach einem Neustart bis zu seinem nächsten Statusframe als nicht verfügbar startet
- **HSA (Heizkörperantrieb)**: vom Gerät ausgelöstes bidirektionales Protokoll - Änderungen werden in eine Warteschlange gestellt und erst gesendet, wenn sich das Gerät mit einem Statusframe meldet, entsprechend der FHEM-Umsetzung `%commandsHSA` / `HSAold`
- **HSA-Statusframe** (Format `29`): Byte 4 Bits 0-5 = desired-temp (Rohwert `(r+8)/2` °C; während eines Boosts meldet das Gerät 28,0 °C, Byte 4 = `0xF0`, genau wie bei einem normalen Sollwert von 28,0 °C); Byte 12: Bit 7 = `forceResponse`, Bit 6 = Boost aktiv, Bits 0-5 = Boost-Dauer in Minuten. Ein Boost wird nur an Byte 12 Bit 6 erkannt
- **duoSetHSA**: `0D 01 1D 80 nn nn nn 00..00 [Gerätecode] 00`, `nnnnnn` = 24-Bit-`setValue`, Big-Endian (desired-temp Rohwert `(t-4)/0.5` in Bits 17-22, Änderungs-Flag Bit 23). Eine Änderung wird nur dann mit Änderungs-Flag 1 gesendet, wenn das Gerät noch den Wert meldet, den es beim Einreihen der Änderung hatte
- **Aufbau des Boost-Frames** (per rtl_433 über Funk bestätigt):
  - EIN: `f[8] = 0x40 | duration_min` (nur wenn sich die Dauer geändert hat, sonst `0x00`), `f[11] = 0x03`; `sv` enthält desired-temp nur, wenn sie geändert wurde, sonst `0x000000`
  - AUS: `f[8] = 0x00`, `f[11] = 0x02` (entscheidend - `0x00` wird vom Gerät stillschweigend ignoriert)
- **Code-Pairing-Protokoll** (per rtl_433 über Funk bestätigt):
  - USB-Frame Byte 21 (Flags) steuert `pay[0]` im Funkframe: `0x00` = normaler Befehl, `0x01` = Anmeldemodus
  - Ablauf: SetPairs (0x03) → StartPair (0x04) → CodePair ×2 (`0D FF 06 01 ...`, flags=0x01) → auf die Antwort `0602` (oder das Geräte-ACK `CC`) warten → StopPair (0x05) → 6-stelligen Code speichern, die Aktualisierung des Konfigurationseintrags lädt die Integration neu
  - Der Stick muss im Anmeldemodus sein (StartPair), bevor der Anmeldeframe gesendet wird
  - `f[1]=0xFF` ist nötig, damit die Funk-Nutzdaten richtig abgebildet werden (`pay[7]=FF`)
  - 10-stellige Codes (Geräte seit etwa 2020): die letzten 4 Stellen sind ein 2-Byte-Anmeldepasswort, das im Klartext in den USB-Bytes 4-5 gesendet wird (`0D FF 06 01 pw pw ...`; über Funk: die zwei Bytes nach `0601`, `0000` bei einem 6-stelligen Code). Nonce, Wiederholungszähler und die abschließende 8-Byte-Prüfsumme des Funkframes erzeugt der Stick. Beispiel: Code `431234ABCD` = Gerät `431234`, Passwort `ABCD`. Das Gerät behält seine 6-stellige Identität
- **RolloTron-Hinderniserkennung** (Statusformat `"21"`) - kommt in FHEMs `30_DUOFERN.pm` überhaupt nicht vor; FHEMs `%statusGroups{"21"}` hat kein Feld für obstacle/block, und die Wortposition, die Rohrmotor/SX5 dafür nutzen (Wortposition 2), ist hier schon mit `ventilatingPosition`/`ventilatingMode` belegt. Abgeleitet aus echten Geräteframes: Wortposition 4, High-Byte, Bit 7 (Bit 15 des 16-Bit-Worts) wechselt von 0 auf 1, wenn das Gerät ein Hindernis meldet. Bestätigt anhand eines einzigen Frame-Paars vorher/nachher von einem RolloTron Comfort Master (`0x61`); für die Blockiererkennung gibt es noch kein bestätigtes Bit.

## DuoFern-Funkframes mitschneiden (rtl_433)

Um rohe Funkframes mit einem RTL-SDR-Stick mitzuschneiden (vielen Dank an gluap von pyduofern-hacs, der seinen Befehl aufgeschrieben und mich darauf hingewiesen hat):

```bash
rtl_433 -s 2.0M -f 434.5M -g 30 \
  -X "n=duofern,m=FSK_MC_ZEROBIT,s=10,r=100,preamble={10}fd4,invert" \
  -S known
```

Umsetzung auf Basis von `10_DUOFERNSTICK.pm` und `30_DUOFERN.pm` aus dem FHEM-Projekt.

---

## KI-Hinweis
Ja, dieses Projekt nutzt LLMs und Coding-Agenten, und das wird voraussichtlich auch so bleiben. KI wird bewusst und mit Sorgfalt eingesetzt.

Wer KI-Werkzeuge nutzt, sollte das verantwortungsvoll und transparent tun.

Persönlich: dass KI-Werkzeuge eingesetzt werden, heißt nicht, dass dieses Projekt schnell oder mühelos entstanden ist. Es steckt viel Zeit und Hingabe darin.
