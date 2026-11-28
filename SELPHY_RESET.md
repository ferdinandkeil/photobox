# SELPHY CP1300: Fehler-Reset über Gutenprint

Ergebnis eines Tests am 27.11.2026 an einem Ubuntu-24.04-PC mit Gutenprint 5.3.4.
Auf der Photobox (Raspbian 9, Raspberry Pi 3) ist das noch nicht geprüft.

## Kurzfassung

- Das Gutenprint-Backend kann einen Papierfehler in der Firmware des Druckers zurücksetzen (`-R`).
- Es tut das **nicht automatisch**, auch der Quellcode sendet den Reset nur auf `-R` hin. Bei einem Druckerfehler bricht es den Auftrag ab
  und CUPS hält die Warteschlange an (Ausnahme: Fehler `0x0A` bricht nur den Auftrag ab).
- `-R` meldet keinen Erfolg. Ob der Drucker wieder bereit ist, zeigt erst `-s`.
- Nach einem Reset muss die CUPS-Warteschlange zusätzlich mit `cupsenable` wieder freigegeben werden.
- Der Reset ersetzt kein fehlendes Papier: Ohne Papier läuft der nächste Auftrag sofort wieder in denselben Fehler.

## Voraussetzungen

- Paket `printer-driver-gutenprint` mit USB-Backend `/usr/lib/cups/backend/gutenprint53+usb`
  (Teilbackend `canonselphyneo`, der CP1300 `04a9:32db` ist in 5.3.4 und 5.3.5 enthalten, der CP1500 `04a9:3302` erst in 5.3.5; ältere Versionen nicht geprüft).
- `ipp-usb` darf den Drucker nicht belegen, sonst kommt Gutenprint nicht an das USB-Gerät.
  Sperre per Quirk-Datei `/etc/ipp-usb/quirks/*.conf`:
  ```ini
  [Canon SELPHY CP1300*]
    blacklist = true
  ```
- CUPS-Warteschlange mit Gutenprint-Treiber, URI-Schema `gutenprint53+usb://canon-cp1300/<Seriennummer>`.
- Status und Reset brauchen **Root-Rechte**. Als normaler Benutzer schlägt das Öffnen des USB-Geräts fehl:
  `ERROR: Could not open device 04a9:32db - -3 (need to be root?)`

## Befehle

```bash
# Status auslesen (nur lesend)
sudo BACKEND=canonselphyneo /usr/lib/cups/backend/gutenprint53+usb -s

# Fehler in der Drucker-Firmware zurücksetzen
sudo BACKEND=canonselphyneo /usr/lib/cups/backend/gutenprint53+usb -R

# Angehaltene CUPS-Warteschlange wieder freigeben (kein sudo nötig, Gruppe lpadmin reicht)
cupsenable <Warteschlange>

# Wartenden Auftrag verwerfen
cancel <Auftrags-ID>
```

## Testablauf und Beobachtungen

Papier entfernt, dann einen Auftrag an die Gutenprint-Warteschlange geschickt.

1. **CUPS** meldet nach ca. 15 s `Printer error: Paper Feed (02)`. Das Backend endet mit Status 4
   (`CUPS_BACKEND_STOP`), CUPS deaktiviert die Warteschlange. Der Auftrag bleibt wartend in der Warteschlange.
2. **Status vor dem Reset** (`-s`):
   ```
   INFO: Printer state: Feeding Paper
   INFO: Media type: P
   INFO: Printer error: Paper Feed
   ```
3. **Reset** (`-R`) gesendet.
4. **Status nach dem Reset** (`-s`):
   ```
   INFO: Printer state: Idle
   INFO: Media type: P
   ```
   Der Fehler ist aus der Firmware gelöscht, obwohl weiterhin kein Papier eingelegt war.
5. **CUPS** zeigt danach weiterhin `deaktiviert – Printer error: Paper Feed (02)`.
   Erst `cupsenable` gibt die Warteschlange frei.
6. Wird freigegeben, solange noch ein Auftrag wartet und kein Papier drin ist, läuft dieser Auftrag sofort
   wieder in `Paper Feed (02)`, und die Warteschlange ist erneut angehalten.

## Folgerungen für die Fehlerbehandlung in der Photobox

Sinnvolle Reihenfolge nach einem Druckerfehler:

1. Fehlerart aus dem CUPS-Status (`printer-state-message`) oder per `-s` ermitteln
   und der passenden Anleitung in der Oberfläche zuordnen.
2. Bediener behebt die Ursache (Papier nachlegen, Kassette richtig einsetzen, Tintenkassette tauschen).
3. Reset senden (`-R`), anschließend per `-s` prüfen, dass der Drucker `Idle` **ohne** Fehlerzeile meldet.
   `-R` selbst meldet keinen Erfolg.
4. Warteschlange mit `cupsenable` freigeben. Wartenden Auftrag weiterlaufen lassen oder mit `cancel` verwerfen.
   Erst freigeben, wenn die Ursache behoben ist: Das Backend prüft vor dem Senden nur auf `Idle`, nicht auf einen anstehenden Fehler.

Für die Zuordnung zur passenden Anleitung den **Fehlercode** auswerten, nicht den Text: Der Text unterscheidet sich zwischen Gutenprint-Versionen
(5.3.4 meldet `Paper Feed`, 5.3.5 `Paper Feed (No Paper?)`). Im CUPS-Status steht der Code in Klammern, z. B. `Printer error: Paper Feed (02)`.

## Was der Quellcode zeigt

Quelle: `src/cups/backend_canonselphyneo.c` aus Gutenprint 5.3.5 (Backend-Version 0.24), verglichen mit Gutenprint 5.3.4 (Backend-Version 0.21).

Getestet wurde mit dem Ubuntu-Paket `5.3.4.20220624`. Das ist ein Entwicklungsstand zwischen den beiden Releases, sein Backend meldet Version 0.22.
Sein Verhalten passt zu 5.3.4: Text `Paper Feed`, keine Zeile zur Stromversorgung in `-s`.

**Unterschiede 5.3.4 → 5.3.5** (laut `diff` der Quelldatei):

- **Gleich geblieben** sind das Reset-Kommando, die Statusabfrage, die Fehlerbehandlung beim Druck (`0x0A` → Abbruch des Auftrags, alle anderen → Warteschlange anhalten)
  und die Prüfung nur auf `Idle` vor dem Senden. Alles in den folgenden Abschnitten gilt also für beide Versionen.
- **Meldungstexte:** 5.3.4 hat eigene Texte nur für `00`, `02`, `03`, `05`, `06`, `07`, `09`, `0A`, `0B`. Alle anderen Codes erscheinen dort als `Unknown Error`,
  halten die Warteschlange aber genauso an. Geänderte Texte: `02` „Paper Feed“ → „Paper Feed (No Paper?)“, `03` „No Paper“ → „No Paper Tray“,
  `0A` „Incorrect media for job“ → „Incorrect paper tray and ink for job“. Der Code in Klammern ist in beiden Versionen gleich.
- **Neu in 5.3.5:** Anzeige der Stromversorgung bei `-s` und Unterstützung des CP1500 (`04a9:3302`). Der CP1300 wird von beiden Versionen unterstützt.

### Fehlercodes

Der Drucker liefert bei jeder Statusabfrage 12 Bytes. Byte 0 ist der Zustand, Byte 2 der Fehlercode.
Bei jedem Fehler ungleich `0x00` bricht das Backend den Auftrag ab:

- **`0x0A`** → `CUPS_BACKEND_CANCEL`: Nur dieser Auftrag wird abgebrochen, die Warteschlange läuft weiter.
- **alle anderen** → `CUPS_BACKEND_STOP`: Die ganze Warteschlange wird angehalten (`cupsenable` nötig).

| Code | Meldung im Backend | Bedeutung | In den Protokollnotizen des Autors beobachtet | Hier getestet |
| --- | --- | --- | --- | --- |
| `0x00` | None | kein Fehler | ja | – |
| `0x01` | Low battery | Akku schwach | nein | nein |
| `0x02` | Paper Feed (No Paper?) | Papiereinzug, meist kein Papier | ja („No Paper (?)“) | **ja**, Papier entfernt |
| `0x03` | No Paper Tray | keine Papierkassette | ja („No Paper“) | nein |
| `0x04` | Incorrect Paper Tray | falsche Papierkassette | nein | nein |
| `0x05` | Incorrect Paper loaded | falsches Papier | ja („Wrong Paper“) | nein |
| `0x06` | Ink Cassette Empty | Tintenkassette leer | nein | nein |
| `0x07` | No Ink | keine Tintenkassette | ja | nein |
| `0x08` | Incorrect Ink loaded | falsche Tintenkassette | nein | nein |
| `0x09` | No Paper and Ink | weder Papier noch Tinte | ja | nein |
| `0x0A` | Incorrect paper tray and ink for job | Kassetten passen nicht zum Auftrag | ja („Media/Job mismatch“) | nein |
| `0x0B` | Paper jam | Papierstau | ja | nein |
| `0x0C` | Ink jam | Farbfolie verklemmt | nein | nein |
| `0x0D` | Ink illegal | unzulässige Tintenkassette | nein | nein |
| `0x0E` | Unknown Ink | unbekannte Tintenkassette | nein | nein |
| `0x0F` | Unknown Paper | unbekanntes Papier | nein | nein |
| `0x10` | Unknown Command | unbekannter Befehl | nein | nein |

Die Spalte „beobachtet“ bezieht sich auf die Liste am Ende der Quelldatei, in der der Autor die Codes notiert hat, die er an echten Geräten gesehen hat.
Die übrigen Codes stehen nur in der Textliste des Backends. Ob der CP1300 sie wirklich meldet, ist offen.

Zustände (Byte 0): `0x01` Idle, `0x02` Feeding Paper, `0x04`/`0x08`/`0x10` Druck Gelb/Magenta/Cyan, `0x20` Schutzschicht.
Byte 6 enthält das eingelegte Medium (`P` = Postkarte, `L`, `C`), Byte 7 die Stromversorgung (Netz, Akku OK, Akku schwach).

### Reset (`-R`)

- `-R` sendet genau ein 12-Byte-Kommando `40 10 00 00 00 00 00 00 00 00 00 00` an den Drucker und liest **keine Antwort**.
  Ob der Reset gewirkt hat, meldet `-R` also nicht. Auch ein Sendefehler wird nicht ausgegeben (der Rückgabewert wird verworfen).
  Deshalb immer mit `-s` nachprüfen.
- Der Reset wird **nur** über den Kommandozeilenschalter `-R` ausgelöst. Beim normalen Druck über CUPS sendet das Backend nie einen Reset,
  auch nicht nach einem Fehler. Laut einem TODO-Kommentar in `backend_common.c` gibt es für Reset oder Abbruch keine allgemeine Funktion.
- Was der Befehl in der Firmware genau zurücksetzt, ist im Code nicht dokumentiert. Belegt ist nur der Test oben: Danach meldet der Drucker `Idle` ohne Fehler.

### Statusabfrage (`-s`) und Fehlererkennung beim Druck

- `-s` liest den Status zweimal und wertet nur die zweite Antwort aus. Die erste Antwort kann ein veralteter Zustand sein.
- Beim Druck wartet das Backend, bis der Drucker `Idle` meldet, und prüft den Fehlercode **nur, solange der Drucker nicht `Idle` ist**.
  Nach einem Reset meldet der Drucker `Idle`, das Backend schickt die Druckdaten sofort. Fehlt die Ursache noch (z. B. kein Papier),
  meldet der Drucker den Fehler erst danach erneut. Das erklärt Beobachtung 6 oben.
- Bei einem Fehler setzt das Backend den CUPS-Füllstand des Mediums (`marker-levels`) auf 0. Ohne Fehler steht er auf „unbekannt, OK“.
  Das wäre ein zusätzliches Signal, das die Photobox über CUPS abfragen könnte, ohne selbst auf das USB-Gerät zuzugreifen. Nicht getestet.

## Offene Punkte

- **Gutenprint auf der Photobox:** Raspbian 9 bringt vermutlich eine Gutenprint-Version ohne CP1300-Unterstützung mit. Das muss am Gerät geprüft werden.
- **Root-Rechte:** `-s` und `-R` brauchen Zugriff auf das USB-Gerät. Für die Photobox ist eine saubere Lösung nötig,
  etwa eine udev-Regel für `04a9:32db` oder ein eng begrenzter sudo-Eintrag. Das ist noch nicht entschieden.
- **Weitere Fehlerarten** sind noch nicht getestet. Für die Fälle aus `ZIELE.md` am Gerät prüfen,
  welchen Code der CP1300 tatsächlich meldet und ob `-R` danach ebenfalls `Idle` ergibt:
  Papierkassette fehlt (`0x03`?), falsche Kassette (`0x04`/`0x05`?), keine oder leere Tintenkassette (`0x06`/`0x07`?), Papierstau (`0x0B`).
- **Fehler `0x0A`** hält die Warteschlange nicht an, sondern bricht nur den Auftrag ab. Die Photobox muss diesen Fall eigens erkennen.
- **Zugriffskonflikt:** Status und Reset öffnen dasselbe USB-Gerät wie ein laufender CUPS-Auftrag.
  Ob beides gleichzeitig geht, ist nicht geprüft. Bisher wurde `-s`/`-R` nur bei angehaltener Warteschlange ausgeführt.

## Nebenbefund: Druckschärfe

Der treiberlose Druck über IPP-over-USB skaliert das Bild um etwa 5–10 % hoch (Moiré, 7–10 mm Beschnitt),
auch mit `print-scaling=none`. Dadurch wirken die Drucke unscharf. Direktdruck vom USB-Stick ist 1:1 und scharf.
Auch das ist ein Grund, Gutenprint statt des treiberlosen Wegs zu verwenden. Ob der Druck über Gutenprint 1:1 ist,
wurde noch nicht an einer Testseite geprüft.
