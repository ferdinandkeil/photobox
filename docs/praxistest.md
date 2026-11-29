# Praxistest: aktuelles Raspberry Pi OS auf der Photobox

Ziel: Prüfen, ob Kamera (Canon EOS 1000D) und Drucker (Canon SELPHY CP1300) mit
aktueller Software zuverlässig laufen, bevor wir über die Portierung entscheiden.
Die heutige SD-Karte wird dabei **nicht verändert**.

## Was du brauchst

- Eine zweite microSD-Karte, mindestens 16 GB.
- Den Raspberry Pi Imager auf deinem PC: `sudo apt install rpi-imager`
  (oder `sudo snap install rpi-imager`).
- Ein Klebeetikett, um die alte Karte zu beschriften („Photobox ALT – nicht überschreiben“).

## 1. Karte flashen (am PC)

1. Raspberry Pi Imager starten.
2. **Gerät:** Raspberry Pi 3
3. **Betriebssystem:** Raspberry Pi OS (64-bit), die Variante *mit* Desktop.
   Die Oberfläche brauchen wir später für die PyQt5-GUI.
4. **Speicher:** die neue SD-Karte. Vorher genau prüfen, dass es nicht die alte ist!
5. Bei „Einstellungen anpassen“ Folgendes eintragen:

   | Einstellung | Wert |
   | --- | --- |
   | Hostname | `photobox-test` |
   | Benutzername | `pi` |
   | Passwort | frei wählbar, nur für den Notfall an der Konsole |
   | WLAN | nicht nötig, der Pi hängt am Netzwerkkabel |
   | Zeitzone / Tastatur | Europe/Berlin / de |
   | SSH | aktivieren, **nur Public-Key-Anmeldung** |
   | Public Key | Inhalt von `~/.ssh/id_rsa.pub` (derselbe Schlüssel wie auf der alten Karte) |

   Der andere Hostname ist wichtig: Der neue Pi bekommt einen neuen SSH-Host-Key.
   Unter `photobox-test.local` gibt es keinen Konflikt mit dem gespeicherten Key der alten Karte.

## 2. Karte tauschen (an der Photobox)

1. Photobox sauber herunterfahren. Das kann ich per SSH machen, oder du beendest
   Photobooth über den Beenden-Taster und fährst den Pi über das Desktop-Menü herunter.
2. Alte Karte entnehmen und **beschriften**.
3. Neue Karte einsetzen. Kamera, Drucker und Netzwerkkabel bleiben angeschlossen.
   Kamera einschalten, Drucker einschalten, Papier und Farbkassette einlegen.
4. Pi einschalten. Der erste Start dauert einige Minuten, weil das System die Karte einrichtet.
5. Mir Bescheid geben. Ich verbinde mich dann mit `ssh pi@photobox-test.local`.

## 3. Was ich per SSH teste

Auf dem System richte ich ausschließlich Pakete aus den offiziellen Paketquellen ein,
noch keine Photobooth-Software.

**Kamera**
- [ ] Wird die Kamera erkannt? Welche Version von libgphoto2 läuft?
- [ ] Sind die Einstellungen da, die Photobooth nutzt (Bildformat, Weißabgleich, Fokusmodus)?
- [ ] Autofokus per `autofocusdrive` auslösen, danach ein Foto machen und herunterladen.
- [ ] Live-View-Vorschau: Bildrate und Stabilität über einige Minuten.
- [ ] Wiederholte Aufnahmen in Serie (etwa 20), um Hänger zu finden.

**Drucker**
- [ ] Gutenprint-Version und Treiber speziell für den CP1300 (nicht mehr die CP900-Ersatzlösung).
- [ ] Testdruck 148 × 100 mm, randlos. Druckbild mit einem Ausdruck von der alten Karte vergleichen.
- [ ] Fehlerfälle. **Dafür brauche ich dich vor Ort**, ich lese parallel mit, was CUPS meldet:
  - [ ] Papierkassette leer
  - [ ] Papierkassette nicht eingesetzt
  - [ ] Farbkassette nicht eingesetzt
  - [ ] Farbkassette leer (falls eine verbrauchte vorhanden ist)
  - [ ] Papier und Farbe in unterschiedlicher Größe (falls vorhanden)
  - [ ] Drucker während des Drucks ausgeschaltet

**System**
- [ ] PyQt5 aus den Paketquellen, ein Fenster im Vollbild auf dem 1280×1024-Monitor.
- [ ] Taster und LEDs über GPIO: Die Eingänge lese ich mit, während du die Taster drückst.
  Damit klären wir auch, welche Pinbelegung stimmt.
- [ ] Schreibschutz für das Root-Dateisystem mit den Bordmitteln (`raspi-config`, Overlay).

## 4. Zurück zur alten Karte

Nach dem Test fahre ich den Pi herunter. Du setzt die alte Karte wieder ein, und die
Photobox läuft wie vorher. Die Testkarte heben wir für die Portierung auf.

Die Ergebnisse halte ich in dieser Datei fest.

## Ergebnisse (28.11.2026)

### System

| Punkt | Ergebnis |
| --- | --- |
| OS | Raspberry Pi OS auf Debian 13 *trixie*, 64-bit, Kernel 6.18 |
| Python | 3.13.5 |
| Desktop | labwc (Wayland) über lightdm |
| Speicher | 905 MiB RAM, davon ca. 600 MiB frei nach dem Start |
| Pakete aus den Paketquellen | python3-pyqt5 5.15.11, python3-gphoto2 2.5.1, python3-cups 2.0.4, python3-gpiozero 2.0.1, gphoto2 2.5.28, libgphoto2 2.5.31, Gutenprint 5.3.4, CUPS 2.4.10 |

Alle benötigten Bibliotheken kommen als Systempakete. Eine eigene virtuelle
Python-Umgebung mit pip ist nicht nötig.

### Kamera (EOS 1000D, libgphoto2 2.5.31)

| Test | Ergebnis |
| --- | --- |
| Erkennung | ok |
| Einstellungen `imageformat`, `imageformatsd`, `whitebalance`, `focusmode`, `autofocusdrive`, `capturetarget`, `autopoweroff` | alle vorhanden. `cancelautofocus` und `eosviewfinder` bietet die 1000D nicht an |
| Weißabgleich | Auswahl: Auto, Daylight, Shadow, Cloudy, Tungsten, Fluorescent, Flash, Manual |
| Autofokus per `autofocusdrive` | ok, ca. 1,1 s |
| Einzelaufnahme + Download | ok, ca. 2,1 s (Kommandozeile), JPEG 3,5 MB |
| Live-View (python3-gphoto2) | 16 fps bei 768 × 512 |
| Serie: 20 × Live-View, Autofokus, Aufnahme, Download | 20/20 ok, je 1,2–1,6 s |
| Objektivdeckel aufgesetzt | `autofocusdrive` meldet **keinen Fehler** (0,3 s). Das Auslösen scheitert nach 2,3 s mit `[-1] Unspecified error`. Live-View läuft danach weiter, die Kamera hängt sich nicht auf |
| Blatt Papier dicht vor dem Objektiv | `autofocusdrive` meldet „OK“ (0,1 s), die Kamera **löst trotzdem aus**, das Bild ist völlig unscharf. **Nicht belastbar:** Vor dem Autofokus lief die Live-Vorschau, der Autofokus wurde dadurch vermutlich ignoriert (siehe unten). Neu testen |
| Normales Motiv danach | ok, ohne Neustart der Kamera |
| Live-View-Bilder | alle lesbar. Ein früherer Befund „erste Bilder unlesbar“ war ein Fehler im Testcode: Das `CameraFile`-Objekt muss gehalten werden, solange die Daten gelesen werden |
| Autofokus **während** der Live-Vorschau | wirkungslos: `autofocusdrive` kehrt sofort zurück (0,0 s), die Schärfe ändert sich nicht |
| Autofokus **ohne** Live-Vorschau | stellt wirklich scharf (0,8–1,1 s), danach ist auch das Live-Bild scharf |
| Prozess stürzt mitten in der Live-Vorschau ab | Kamera hängt: `PTP Timeout` bei jedem Befehl, keine Live-Bilder. Ein USB-Reset (`usbreset`) hilft **nicht**, erst Aus- und Einschalten der Kamera |

Die befürchteten Probleme mit neueren libgphoto2-Versionen treten bei den genutzten
Einstellungen nicht auf.

**Nachtest Autofokus (Motiv erst in 2,5 m, dann ca. 70 cm, Bildmitte abgedeckt):**

| Situation | Autofokus wirkt? |
| --- | --- |
| Frischer Kamera-Start bzw. neuer Prozess ohne vorherige Vorschau | ja (0,8–1,1 s, Foto scharf) |
| `autofocusdrive` während laufender Vorschau | nein (0,0 s) |
| Auslösen aus laufender Vorschau ohne eigenen Fokusbefehl | **nein**: nahes Motiv unscharf, Fokus blieb auf der Ferne. Die alte Software hat also nicht vor jedem Bild scharfgestellt |
| `output=Off` (Vorschau aus, Auswahl: TFT, PC, Off), danach `autofocusdrive` | vermutlich nein (0,02 s), Motiv stand dabei nicht mehr vor der Kamera |

**Gelöst zu Beginn von Phase 2 (28.11.2026):** Fokus mit `manualfocusdrive` gezielt verstellt
(Schärfe im Live-Bild sank auf 46 %), dann Varianten gemessen:

| Variante | Ergebnis |
| --- | --- |
| `autofocusdrive` während Live-View, nach `viewfinder=0`, nach Neuverbindung | **wirkungslos** (kehrt nach 0,02 s zurück) |
| `manualfocusdrive` (Near/Far 1–3) während Live-View | wirkt, Fokusmotor verstellbar |
| **`viewfinder=0`, dann `capture`** | **Kamera stellt beim Auslösen selbst scharf** (Spiegel-Autofokus wie beim Durchdrücken). 5 von 5 Durchgängen aus verstelltem Fokus wieder scharf (Schärfe 9 → 19,5–19,8) |

Zeiten je Foto: Vorschau aus 0,1 s, Auslösen mit Fokus 1,4–1,7 s, erstes neues Vorschaubild nach
1,3 s, Download 4 MB aus dem Kamera-RAM < 0,1 s. Die Live-Vorschau fehlt also ca. 3 s pro Foto.
Bestätigt mit Motiv in ca. 2,5 m und ca. 70 cm im Testprogramm mit Live-Bild und Messrahmen auf
dem Monitor: Ausschnitte der Bildmitte scharf.

**Folgerung:** Ablauf je Foto: `viewfinder=0` → `capture` → Download → `viewfinder=1`.
`autofocusdrive` wird nicht verwendet. Fokusmodus „One Shot“ oder „AI Focus“ mit Schärfepriorität:
Findet die Kamera keinen Fokus (z. B. Objektivdeckel), löst sie nicht aus (Fehler `-1`).

**Folgerung für das Design:**
- **Scharfstellen beim Auslösen mit ausgeschalteter Live-Vorschau** (`viewfinder=0`, siehe oben).
- Die Kamera meldet nicht zuverlässig, ob sie scharfstellen konnte. Mit Deckel löst sie nicht
  aus. Eine Prüfung des Live-View-Bilds vor der Aufnahme kann Deckel und Fehlfokus erkennen,
  zum Beispiel über Helligkeit, Kontrast und ein Schärfemaß (Laplace-Filter). Gemessen:
  Kontrast (Standardabweichung der Helligkeit) normal 56,7, Blatt 12,7.
- **Die Kameraverbindung muss auch bei Fehlern sauber beendet werden.** Hängt die Kamera trotzdem,
  zeigt die Box die Anleitung „Kamera aus- und wieder einschalten“.

### Drucker (SELPHY CP1300)

Der Drucker lässt sich auf zwei Wegen ansprechen. Die Wege schließen sich aus, weil
jeweils nur einer das USB-Gerät belegen kann.

| | IPP über USB (`ipp-usb`, ohne eigenen Treiber) | Gutenprint 5.3.4, Treiber für den CP1300 |
| --- | --- | --- |
| Erkennung | ok, „Canon SELPHY CP1300“, Firmware 2.0 | ok, eigener Treiber `canonselphyneo` (kein Ersatz über CP900 mehr) |
| Druckdaten | nimmt JPEG, PWG-Raster und URF direkt an | CUPS-Treiber (PPD), randlos einstellbar |
| CUPS-Warteschlange | **automatisch nicht einrichtbar**: Die vollständige Abfrage der Druckerattribute beantwortet der Drucker nicht, deshalb kann CUPS keine Warteschlange ohne Treiber anlegen. Gezielte Abfragen funktionieren | ok. CUPS warnt, dass PPD-Treiber in einer künftigen Version entfallen |
| Status ohne laufenden Druckauftrag | jederzeit abfragbar: `printer-state`, `printer-state-reasons`, `media-ready` (zeigt eingelegt `100x148mm`) | nur über einen Aufruf des Backends mit `-s` (als root): „Idle“, Medientyp „P“ |
| Testdruck | randlos, roter Rahmen (Bildrand) nicht sichtbar. Schwarzer Rahmen: links 2 mm über der Perforation, rechts direkt auf der Perforation, oben 2 mm und unten 1 mm Abstand zum Rand. Farben ok, alle 16 Graustufen unterscheidbar | JPEG direkt an den Drucker (ohne CUPS): roter Rahmen sichtbar, etwa 0,5 mm nach rechts versetzt, rechts leicht über der Perforation |

#### Schärfevergleich mit der Testseite

Testseite `selphy_cp1300_testseite_postkarte.png` (1248 × 1872 px, 300 dpi, mit Überdruck für
randlosen Druck), einmal über Gutenprint (`StpBorderless=True`, `ppi=300`, also ohne Skalierung
durch CUPS), einmal als JPEG direkt per IPP.

| Merkmal | Gutenprint | IPP direkt |
| --- | --- | --- |
| Gesamteindruck | **schärfer** | weicher |
| Linienraster 1 px horizontal | schwierig | schwierig |
| Linienraster 1 px vertikal | scharf | schlechter |
| Kleinste Schrift (3–4 pt) | lesbar | lesbar |
| Beschnitt hochkant (laut mm-Skala) | oben 3 mm, links 5,5 mm, unten 6 mm, rechts 3 mm | nicht erfasst |
| Text (unter 20-facher Vergrößerung) | Oberkante ausgeblichen, Unterkante satt schwarz | ebenso |

Der helle bzw. satte Rand an Text tritt auf beiden Wegen gleich auf. Er liegt also nicht am
Treiber, sondern vermutlich am Farbversatz zwischen den drei Farbdurchläufen des Druckers.
Die Software kann das nicht beeinflussen.

**Folgerung:** Gutenprint bestätigt. Das Collage-Layout braucht einen Sicherheitsrand von
mindestens 6 mm, der Beschnitt ist ungleichmäßig. Feinabstimmung in der Drucker-Phase.

Fotodruck (gemeinfreies NASA-Porträt, Gutenprint randlos, 300 dpi): scharf, Namensschild lesbar,
Farben gut.

#### Druckertausch

Der Drucker wurde gegen ein baugleiches Gerät getauscht. Die CUPS-Adresse enthält die
Seriennummer (`gutenprint53+usb://canon-cp1300/<Seriennummer>`) und zeigte damit ins Leere.
Eine Adresse ohne Seriennummer lehnt Gutenprint ab (`Invalid URI`). Mit der über `lpinfo -v`
ermittelten neuen Adresse druckte das Ersatzgerät sofort.

**Folgerung:** Die Box muss beim Start (und wenn ein Drucker neu angeschlossen wird) den
angeschlossenen CP1300 erkennen und die Warteschlange auf dessen Adresse setzen. Ein Drucker
muss sich auch im Einsatz tauschen lassen.

Bei einem der Ausdrucke fehlte Cyan („Blau“). Welcher es war, ist nicht mehr
feststellbar. Ein Kandidat ist eine fast leere Farbfolie. Beobachten, ob das wieder auftritt.

#### Fehlerfälle

Ohne laufenden Druckauftrag meldet der Drucker auf **beiden** Wegen keinen Fehler
(getestet mit fehlender Papierkassette). Fehler zeigen sich erst, wenn gedruckt werden soll.

| Fehler | Gutenprint (Code im Status-Text von CUPS) | IPP über USB |
| --- | --- | --- |
| Papierkassette fehlt | `No Paper (03)`, CUPS: `media-empty` | `input-tray-missing` |
| Farbkassette fehlt | `No Ink (07)`, CUPS: `media-empty` | `marker-supply-empty-error` |
| Papierkassette leer | `Paper Feed (02)`, CUPS: `media-empty` | `media-empty-error`, `media-needed` |
| Drucker während des Drucks ausgeschaltet | nicht getestet | Gerät verschwindet sofort von USB, `ipp-usb` nicht erreichbar. Nach dem Einschalten wieder „idle“, **Auftrag verloren**, angefangenes Blatt wird ausgeworfen |

**Beobachtung beim Schärfevergleich (Gutenprint, Code 03):** Papierkassette nicht richtig
eingesetzt → `No Paper (03)`, Warteschlange angehalten, Auftrag wartet in CUPS. Sobald die
Kassette richtig saß, hat der Drucker **den Auftrag von selbst gedruckt**, ohne Reset und ohne
Freigabe. Die Firmware hatte die Daten also behalten. Nach Reset (`-R`) und `cupsenable` lief der
wartende CUPS-Auftrag ein **zweites Mal** (Doppeldruck). Bei Code 02 (kein Papier) wurde laut
`selphy-fehler.md` dagegen nicht selbst weitergedruckt. Das Verhalten hängt also von der
Fehlerart (oder dem Zeitpunkt) ab.

**Folgerung:** Nach einem Fehler darf die Software den wartenden Auftrag nicht blind
fortsetzen. Möglicher Ablauf: Auftrag in CUPS verwerfen, Nutzer zur Behebung führen, danach
den Druckerstatus beobachten. Druckt der Drucker selbst weiter, ist nichts zu tun. Bleibt er
„Idle“, wird neu gesendet. Für jede Fehlerart in der Drucker-Phase prüfen.

Verhalten nach dem Fehler:

- **Gutenprint:** Auftrag bricht ab, CUPS hält die Warteschlange an. Weiter nur mit
  Reset (`-R`, root), `cupsenable` und neuem Auftrag (siehe `selphy-fehler.md`).
  Die genaue Fehlerart steht nur im Code im Text, die Standardfelder sagen immer `media-empty`.
- **IPP:** Der Auftrag wartet im Drucker. Nach dem Beheben (getestet: Papierkassette
  wieder eingesetzt) **druckt er von selbst weiter**. Abbrechen per IPP `Cancel-Job` funktioniert.
  Den Status kann jeder Benutzer jederzeit abfragen.
- `ipp-usb` braucht nach dem Start einige Sekunden, bis es Aufträge annimmt.
  Die Software muss darauf warten.

### Taster und Beleuchtung

Vier Buttons auf der Front, gezählt von rechts nach links. Die Taster schalten gegen Masse
(Pull-up, beim Drücken „low“).

| Button | Taster (GPIO) | Beleuchtung (GPIO) | Funktion laut `photobooth.cfg` |
| --- | --- | --- | --- |
| 1 (rot, ganz rechts) | 26 | 19 | Auslöser / Lampe |
| 2 | 5 | 11 | Neustart (startover) |
| 3 | 10 | keine gefunden | nicht belegt |
| 4 (ganz links) | 17 | 4 | Drucken |
| LED-Blitz | – | 18 | Blitz |

- **`photobooth.cfg` stimmt mit der Verkabelung überein.** `photobooth.cfg.working` ist veraltet.
- Button 3 (GPIO 10) ist verdrahtet, wird von der alten Software aber nicht genutzt und hat
  keine Beleuchtung auf einem der geprüften Pins 2, 3, 4, 9, 11, 18 und 19.
- Der Beenden-Pin 24 ist keiner der vier Buttons. GPIO 2 (vom alten Startskript als Ausgang
  gesetzt) und GPIO 9 lösen nichts Sichtbares aus.
- Die Buttons prellen. Ein Druck kann zwei Flanken innerhalb einer Sekunde erzeugen, die
  Software muss das entprellen.
- **Abgleich mit dem Schaltplan** `Fotobox_Platine_v11.sch` (lokal in `unterlagen/`, nicht im Repo; Eagle, „Modifikationen nur im Schaltplan!
  Auf Platine händisch korrigiert!“): Buttons, Beleuchtung 1/2/4 und Blitz stimmen mit dem Test überein.
  Zusätzlich laut Schaltplan, am Gerät noch nicht geprüft:
  - **GPIO 22:** Beleuchtung von Button 3 (Transistor Q3)
  - **GPIO 9:** Relais K2 (G6H2), schaltet zwischen Hohlbuchse J6 und Klemme X3. War zum Schalten
    des Druckers gedacht, **wird nicht genutzt**
  - **GPIO 6:** schaltbarer 5-V-Ausgang an Klemme X4 (Transistor Q6, Vorwiderstand R12). Zweck offen
  - **GPIO 2/3 (I²C):** Echtzeituhr DS1307. **Wird vom Nutzer entfernt** (Entscheidung „ohne Zeitgeber“)
  - Der Blitz (12 V an X2) hängt über den Optokoppler-Treiber TLP250 an einem Leistungs-MOSFET
  - Alle Taster haben 10 kΩ Pull-up auf 3,3 V und einen Kondensator zur Entprellung
- **Blitz:** volle Helligkeit und gedimmt (20 %, Software-PWM 1 kHz über gpiozero/lgpio)
  funktionieren flackerfrei. Als schwebender Eingang ist der Blitz einmal von selbst angegangen:
  Die Software muss GPIO 18 vom Start an fest auf „low“ legen.

### Oberfläche und Anleitungsvideo

Testvideo `tintenkassette_einsetzen.mp4` (H.264, 1280 × 962, 30 fps), Vollbild auf dem
1280×1024-Monitor, Wayland (labwc). Der Hardware-Decoder (`v4l2h264dec`, `/dev/video10`)
wird in allen Fällen genutzt.

| Variante | CPU (ein Kern = 100 %) | Eindruck |
| --- | --- | --- |
| PyQt5-Widget (`QVideoWidget`), Original | 80–130 % | ruckelt |
| PyQt5-Widget, verkleinert auf 640 × 482, 25 fps | ca. 140 % | Vollbild, Text scharf. Bremse ist das Skalieren und Zeichnen per CPU, nicht die Videogröße |
| **Qt 5: QML (`Video`, OpenGL), Original** | 70–80 % | **flüssig** |
| Qt 6.8 (PyQt6 6.9): QML, FFmpeg-Unterbau, Hardware-Decoder `h264_v4l2m2m` | 0–20 % | **grüne Fläche statt Video**, Titel und Hinweis korrekt |
| Qt 6.8: QML, FFmpeg-Unterbau, Software-Dekodierung | ca. 90 % | **grüne Fläche statt Video** |

**Ursache bei Qt 6:** Der Grafikchip des Pi 3 (VC4 V3D 2.1) kann nur OpenGL ES 2.0, ohne
`GL_EXT_texture_rg`. Die Videoausgabe von Qt 6 braucht für die YUV-Umrechnung ein- und
zweikanalige Texturen, die es hier nicht gibt, unabhängig vom Decoder. In Debian 13 gibt es für
Qt 6 Multimedia nur den FFmpeg-Unterbau, keinen GStreamer-Unterbau.

**Folgerung:**
- Die Oberfläche sollte in QML gebaut werden, nicht mit klassischen Widgets.
  QML zeichnet über den Grafikchip und kann Animationen, Bildfolgen und Video.
- Auf dem Pi 3 muss es **Qt 5** sein, wenn Video gebraucht wird. Ein Pi 4 oder 5
  (OpenGL ES 3.1) würde Qt 6 vermutlich ermöglichen, das ist nicht getestet.
- Der Mauszeiger ist auf dem Bildschirm sichtbar. Er muss in der Box ausgeblendet werden.

### Abnahme Phase 2: Kamera-Modul (28.11.2026)

Echtes Kamera-Modul (`devices/real/camera.py`) in der Photobox, übrige Geräte simuliert
(`photobox --sim --real camera`), Bedienung über die Tastatur an der Box.

| Test | Ergebnis |
| --- | --- |
| Dauertest 50 Aufnahmen hintereinander | 50/50 ohne Fehler, je 1,6–2,0 s |
| Live-Vorschau im Modul | ca. 22 Bilder/s, nach Einschalten der Vorschau ca. 1,3 s Anlaufzeit |
| Durchgang mit 4 Fotos über die Oberfläche | flüssig, scharf; Collage-Zusammensetzen auf dem Pi **5 s** (in Phase 3 beschleunigen) |
| Objektivdeckel | erkannt vor der Aufnahme und bei „Behebung prüfen“ (Helligkeit 1,3 / Kontrast 1,1 gegen ca. 70 / 55 ohne Deckel). Mit Deckel: „Noch nicht behoben“, ohne: „Behoben“, Durchgang läuft weiter |
| Kamera im Zustand „Bereit“ ausgeschaltet | sofort erkannt (Live-Vorschau bricht ab, Code -52), „Kamera nicht gefunden“; nach Einschalten und „Erledigt“ neu verbunden |
| Software hart beendet (`kill -9`) während der Live-Vorschau | Kamera hängt (Zeitüberschreitung -10 beim Verbinden), Anzeige „Kamera reagiert nicht“. Nach Aus-/Einschalten der Kamera und „Erledigt“ wieder verbunden |
| Software regulär beendet und neu gestartet | Kamera sofort wieder verbunden (sauberes Beenden wirkt) |

### Abnahme Phase 3: Fotoablauf (28.11.2026)

Echte Kamera, Taster/Beleuchtung/Blitz und USB-Stick, nur der Drucker simuliert
(`photobox --sim --real camera --real panel --real storage`).

| Test | Ergebnis |
| --- | --- |
| Durchgänge mit den echten Knöpfen | 7 Durchgänge, Knöpfe und Beleuchtung je Zustand korrekt |
| Dauertest, Knöpfe per Software | **20/20 ohne Fehler**, je 29–31 s; 100 Dateien lückenlos `PBOX0036`–`PBOX0135` |
| Collage auf dem Pi | 1,4 s (vorher 5 s, JPEG verkleinert dekodieren) |
| Speichern von 5 Dateien (ca. 20 MB) | ca. 5 s auf dem vorhandenen USB-2.0-Stick |
| Stick voll (Testdatei `PBOX9999.JPG`) | „USB-Stick voll“ beim Speichern; nach Löschen und „Erledigt“ gespeichert, nichts verloren |
| Stick abgezogen | „USB-Stick fehlt“ beim Speichern; nach Einstecken und „Erledigt“ gespeichert |
| Box startet ohne `photobox.toml` und ohne `DCIM` auf dem Stick | normal, `DCIM/100PHOTO` wird angelegt |
| Blitz | Hardware-PWM flackerfrei; am Gerät gewählt: Bereitschaft 2 %, Live-Vorschau 20 %, Aufnahme 100 % |

Befunde und Korrekturen während der Phase:

- **Stick einhängen ohne Desktop:** polkit verweigert `udisksctl mount` außerhalb einer aktiven
  Desktop-Sitzung. Lösung (entschieden): Polkit-Regel `system/polkit/50-photobox-udisks.rules`.
- **Software-PWM flackerte** unter Last. Lösung: Hardware-PWM (`dtoverlay=pwm,pin=18,func=2`).
- **Kamera-Auswahl:** Sobald der Stick einen Ordner `DCIM` hat, meldet libgphoto2 ihn als
  „Mass Storage Camera“ an erster Stelle; das Kamera-Modul verband sich mit dem Stick (`-6`).
  Lösung: Kamera ausdrücklich am `usb:`-Port wählen.
- `raspi-config` hatte `/boot/firmware` in der `fstab` schreibgeschützt eingetragen
  (Überbleibsel des Schreibschutz-Tests).

### Abnahme Phase 4: Drucker (28.11.2026)

Alle Geräte echt (`photobox --sim --real camera --real panel --real storage --real printer`).
Einzelergebnisse in `docs/testplan-drucker.md`.

| Test | Ergebnis |
| --- | --- |
| Druck mit Übergabe | Box nach ca. 12 s wieder bereit, Drucker druckt im Hintergrund fertig; ein folgender Druck wartet und geht nicht verloren |
| Papier leer (02), Kassette fehlt bzw. nicht ganz eingeschoben (03), Tinte leer (06), Tinte fehlt (07) | Fehler 6–15,5 s nach dem Absenden, also vor der Freigabe. Der Drucker hält den Auftrag und **druckt nach der Behebung selbst**; die Box erkennt das und meldet ohne Knopfdruck „Behoben“, kein Doppeldruck |
| Drucker vor bzw. während des Drucks ausgeschaltet | „Drucker nicht gefunden“, kein Hänger, nach „Erledigt“ genau ein Druck |
| Druckertausch | Warteschlange folgt der neuen Seriennummer, Druck auf dem zweiten Gerät ok |
| Beschnitt | links 6 mm, rechts 4 mm, oben 4 mm, unten 3 mm; Collage-Rand 2 mm, Fotos laufen über den Papierrand |

Befunde und Korrekturen während der Phase:

- Der Drucker antwortet während des Drucks gelegentlich nicht auf die Statusabfrage: als
  „beschäftigt“ gewertet, nicht als „Drucker weg“.
- „Behaltener Auftrag“ nur nach eigenem Abbruch annehmen; sonst ging ein Testdruck verloren.
- Selbst weitergedruckter Auftrag: Das Modul beobachtet den Drucker nach einem Druckfehler.
- Tintenwechsel geht bei eingeschaltetem Drucker (Handbuch, am Gerät bestätigt).
- Nicht am Gerät getestet: „Papier und Tinte passen nicht“ (kein anderes Format vorhanden).

### Abnahme Phase 5: Anleitungen (28.11.2026)

Alle Anleitungen auf dem PC mit `photobox-guide-preview` gemeinsam entwickelt und auf dem Pi im
Vollbild abgenommen (Monitor 1280 × 1024).

| Anleitung | Quelle | CPU Ø / max auf dem Pi 3 |
| --- | --- | --- |
| Photobox vorbereiten (Startzustand, Knopf „Los“) | SELPHY S. 16–20, EOS S. 33 | 10–36 % |
| Tintenkassette einsetzen (inkl. Verriegelung lösen) | SELPHY S. 16, 24 | 20 % / 145 % (Laden) |
| Kein Papier | SELPHY S. 17, 18, 24 | 17 % / 127 % (Laden) |
| Papierkassette fehlt | SELPHY S. 18 | 12 % / 36 % |
| Drucker nicht gefunden | SELPHY S. 20 | 5 % / 20 % |
| Papier und Tinte passen nicht | SELPHY S. 16–17 | 9 % / 27 % |
| Druckerfehler (allgemein) | SELPHY S. 16–20 | 13 % / 54 % |
| Kamera einschalten | EOS S. 27 | 13 % / 18 % |
| Kamera aus- und einschalten | EOS S. 27, 134 | 14 % / 27 % |
| Objektivdeckel abnehmen | EOS S. 33 | 7 % / 20 % |
| USB-Stick fehlt / voll | eigene Zeichnung nach Fotos der Box | 12–21 % / 36 % |

Ohne Anleitung (kein Bild im Handbuch): Papierstau, Foto fehlgeschlagen.

Befunde und Entscheidungen während der Phase:

- Reines Überblenden ganzer Handbuch-Bilder wirkte deutlich schlechter als das ursprüngliche
  HTML-Artefakt. Lösung: Die Abbildungen werden mit PyMuPDF aus den Vektorpfaden in Ebenen
  zerlegt (Klappe dreht um ihr Scharnier, Kassetten gleiten, Pfeile blenden ein und aus).
  Verdeckung ergibt sich aus der Malreihenfolge des Handbuchs; Beschneidungspfade (Lupe) werden
  beachtet.
- Bildunterschrift mit fester Höhe, sonst springt die Abbildung beim Schrittwechsel.
- Netzteil, Netzkabel und USB-Kabel sind in der Box fest verlegt: keine Schritte dafür, nur
  Adapterkabel am Drucker und Einschalten.
- Offscreen-Testbilder auf dem PC zeigen bei Canvas-Zeichnungen gelegentlich Bildmüll; auf
  echten Bildschirmen (PC und Pi) nicht.

### Abnahme Phase 6: Oberfläche (28.11.2026)

Alle Geräte echt, Vollbild auf dem Monitor der Box (1280 × 1024).

| Test | Ergebnis |
| --- | --- |
| Durchgang durch eine unbeteiligte Person ohne Erklärung | ok |
| Zeiger der Knopfbeschriftungen über den Knöpfen (gemessen 11 / 24 / 77 / 90 % der Breite) | sitzen genau |
| Stile auf der Box | Standard, Disco dunkel, Weihnachten angesehen; Stilwechsel über `photobox.toml` |
| `photobox.toml` | Vorlage beim ersten Start auf den Stick geschrieben, Änderungen übernommen |
| Abbrechen durch 2 s Halten | Box nach 1 s Countdown + 2 s Halten wieder bereit |
| Fortschritt | Geräteprüfung 2,2 s; Collage 1,4 s, Speichern 4,1 s mit Collage im Bild |
| Rückkehr vom Ergebnis | nach genau 30 s, „Fertig“-Pille füllt sich |

Entscheidungen während der Phase (siehe `docs/ziele.md`): sechs helle Stile mit Dekoration nur
auf dem Startbildschirm, optional dunkler Startbildschirm, neutrale Fehlerseite in jedem Stil,
Stilwahl und Selbstreparatur der `photobox.toml`, echter Fortschritt statt geschätzter Zeit,
Abbrechen durch Halten. Werkzeug `photobox-style-preview` zeigt die Oberfläche ohne Geräte.

### Phase 7: System (Testkarte, 29.11.2026)

Installation mit `system/install.sh` auf der bisherigen Testkarte (Raspberry Pi OS 13, per
Imager mit cloud-init eingerichtet).

| Test | Ergebnis |
| --- | --- |
| `install.sh --ohne-schreibschutz`, zweimal hintereinander | ok, wiederholbar |
| sudo ohne Passwort | entfernt; auf trixie steht die Regel in `90-cloud-init-users` (nicht `010_pi-nopasswd`) |
| Startbild (Plymouth) | ok |
| Kiosk ohne Desktop | erst nicht: `labwc-pi` führt mit `-m` die Autostart-Dateien zusammen, der Desktop startete mit. Lösung: eigene Sitzung `photobox` mit eigenem labwc-Konfigurationsordner |
| Desktop per Esc 3 s | ok |
| Neustart nach Absturz (`kill -9`) | nach 2 s neu gestartet, im Systemprotokoll vermerkt |
| Dauertest 20 Durchgänge, 3 mit Druck | 20/20 ok, 25–27 s je Durchgang, 39 s mit Druck; 100 Dateien lückenlos und lesbar |
| Collage-Rand | 2 mm schnitt bis zu 3 mm innerhalb der Perforation ab → 7 mm rundum |
| Stromausfall im Bereit-Zustand | Neustart direkt in den Kiosk, Stick ohne halbe Dateien (nur Hinweis „nicht sauber ausgehängt“), keine alten Druckaufträge; der CP1300 schaltet sich nicht selbst ein → „Drucker nicht gefunden“ mit Anleitung |
| Schreibschutz | `overlayroot` aktiv, `/boot/firmware` schreibgeschützt; Fotos und Protokolle weiter auf dem Stick |

**Abnahme Phase 7 (29.11.2026):** auf der Testkarte abgenommen, Version 1.0.0. Offen: Installation
auf einer frischen Karte nach `docs/installation.md` per `git clone` (nachholen).

Befunde: PyMuPDF 1.25 (Raspberry Pi OS) rechnet die CMYK-Farben der Handbücher anders um als
2.x; das Extraktionsskript gleicht das aus. Das Desktop-Symbol fragte vor dem Start nach
(libfm `quick_exec`).

### Live-Bild in der Oberfläche

Kamera-Vorschau in einer QML-Oberfläche (Qt 5) im Vollbild, horizontal gespiegelt, darüber ein
animierter Countdown. Vorschaubilder holt ein eigener Python-Thread, dekodiert werden sie mit
`QImage.fromData` (C++).

| Variante | Ergebnis |
| --- | --- |
| **`QQuickImageProvider`**, QML-`Image` fordert jedes neue Bild an | **16–17,6 Bilder/s von der Kamera, alle angezeigt. Oberfläche konstant 72–75 fps** (volle Bildwiederholrate). CPU 45–64 % eines Kerns, System zu ca. 70 % frei. Subjektiv: flüssig, kein Ruckeln, wenig Verzögerung, bei korrektem Fokus scharf genug |
| Eigenes `QQuickItem` mit Textur (`QSGSimpleTextureNode`) | **Absturz** (Segmentation fault) in PyQt5. Nicht weiter verfolgt |

**Folgerung:** Das Live-Bild läuft über einen Image Provider. Die Kamera liefert höchstens
etwa 17 Bilder/s, mehr ist nicht nötig. Die Unschärfe im ersten Durchgang lag am Fokus,
nicht an der Anzeige (siehe Kamera).

### Schreibschutz (Bordmittel von Raspberry Pi OS)

| Test | Ergebnis |
| --- | --- |
| Aktivieren mit `raspi-config nonint do_overlayfs 0` | ok. Installiert das Paket `overlayroot` und erzeugt die initramfs für alle Kernel-Varianten neu. Das dauert auf dem Pi 3 **mehrere Minuten** |
| Nach dem Neustart | Root ist `overlayroot` (tmpfs, 453 MB Schreibbereich bei 905 MiB RAM) |
| Datei von vor der Aktivierung | bleibt erhalten |
| Datei im Overlay angelegt, danach Neustart | **verschwunden**, wie gewünscht |
| Kamera und Drucker im Overlay-Betrieb | werden erkannt, `ipp-usb` und die CUPS-Warteschlange laufen |
| Deaktivieren mit `raspi-config nonint do_overlayfs 1` | ok, wirksam nach dem nächsten Neustart |

Damit ersetzt der eingebaute Mechanismus das selbstgebaute `/sbin/overlayRoot.sh` der alten Karte.

## Gesamtergebnis

Die Portierung auf ein aktuelles Raspberry Pi OS ist **machbar**. Kamera, Drucker, Taster,
Blitz, Oberfläche mit Video und Schreibschutz funktionieren mit Paketen aus den
offiziellen Paketquellen. Für die Architektur zu entscheiden bzw. zu berücksichtigen:

- **Oberfläche:** QML mit **Qt 5**. Qt 6 kann auf dem Pi 3 kein Video darstellen.
- **Drucker:** Gutenprint (genaue Fehlercodes, aber Abbruch, angehaltene Warteschlange und
  Reset mit Root-Rechten) oder IPP über USB (Auftrag wartet und läuft nach dem Beheben weiter,
  Status ohne Root). Druckbild und Randlos-Verhalten beider Wege noch genauer vergleichen.
- **Kamera:** Erkennung von Deckel bzw. Fehlfokus über das Live-View-Bild, nicht über die
  Fehlermeldungen der Kamera.
- **GPIO:** Pinbelegung wie in `photobooth.cfg`. Blitz-Pin von Anfang an fest auf „low“,
  Taster entprellen. Button 3 ist frei.
