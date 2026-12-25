# Architektur – Photobox

Stand: Entwurf vom 28.11.2026. Grundlagen: [`docs/ziele.md`](docs/ziele.md) (Ziele, Leitlinien,
Entscheidungen), [`docs/praxistest.md`](docs/praxistest.md) (Messungen am Gerät),
[`docs/selphy-fehler.md`](docs/selphy-fehler.md) (Druckerfehler).

Die Photobox ist eine Python-Anwendung mit QML-Oberfläche (Qt 5). Sie steuert Kamera, Drucker
und Taster über austauschbare Geräte-Schnittstellen. Auf dem Raspberry Pi laufen echte Treiber,
auf dem PC simulierte. Fehler sind normale Zustände des Ablaufs, jeder mit Anleitung am Bildschirm.

## 1. Systemüberblick

```
┌──────────────────────── Raspberry Pi 3 · Raspberry Pi OS 13 (64-bit) · Root schreibgeschützt ─┐
│                                                                                              │
│  labwc (Wayland, Autologin)                                                                  │
│   └─ photobox  (Python 3.13, PyQt5 5.15, Benutzer pi, Kiosk-Sitzung mit Neustart)            │
│        ├─ Oberfläche (QML)                                                                   │
│        ├─ Ablaufsteuerung (Zustandsautomat)                                                  │
│        └─ Geräte: Kamera ── libgphoto2 ──────────────── USB ── Canon EOS 1000D               │
│                   Drucker ── CUPS + Gutenprint ──────── USB ── Canon SELPHY CP1300           │
│                     └─ sudo photobox-printer-helper (Status, Reset, Warteschlange)           │
│                   Taster/Licht/Blitz ── gpiozero/lgpio ─ GPIO ─ Platine                      │
│                   Ablage ── Dateisystem ─────────────── USB ── Stick (DCIM, Konfiguration)   │
└──────────────────────────────────────────────────────────────────────────────────────────────┘
```

| Bestandteil | Festlegung | Begründung |
| --- | --- | --- |
| Betriebssystem | Raspberry Pi OS 13 *trixie*, 64-bit, mit Desktop (labwc) | getestet, alle Pakete aus den offiziellen Quellen |
| Schreibschutz | `overlayroot` über `raspi-config` | Bordmittel, getestet |
| Sprache | Python 3.13 (Systempaket) | auf Pi und PC identisch (Conda-Umgebung `photobox`) |
| Oberfläche | QML mit **Qt 5.15** über PyQt5 | Qt 6 zeigt auf dem Pi 3 kein Video (OpenGL ES 2.0) |
| Kamera | python3-gphoto2 | getestet |
| Drucker | CUPS mit Gutenprint-Treiber für den CP1300 | genaue Fehlercodes, Reset per Software |
| GPIO | gpiozero mit lgpio | getestet, flackerfreies PWM für den Blitz |
| Bildverarbeitung | Pillow | Collage, Bildprüfung |
| SVG (Hintergrund und Motiv) | librsvg über PyGObject und cairo (`gir1.2-rsvg-2.0`) | vollständiges SVG (Muster, Filter, Masken, CSS); Qt kann nur SVG Tiny |
| Konfiguration | TOML (`tomllib` aus der Standardbibliothek) | nur lesen, keine Zusatzpakete |
| Anleitungs-Abbildungen | PyMuPDF (python3-fitz) | Vektorpfade des Handbuchs gezielt auswählen: Klappe, Kassette und Pfeile als eigene Ebenen |

## 2. Schichten

```
┌────────────────────────────────────────────────────────────┐
│ ui/        QML-Ansichten, Anleitungs-Bausteine, Bridge      │  kennt nur den Zustand
├────────────────────────────────────────────────────────────┤
│ core/      Zustandsautomat, Ablauf, Fehlerkatalog,          │  reines Python, ohne Qt
│            Collage, Ablage (DCF), Konfiguration,            │  und ohne Hardware
│            Schnittstellen (ports): Camera, Printer, …       │
├────────────────────────────────────────────────────────────┤
│ devices/   real/  (gphoto2, CUPS, gpiozero, Dateisystem)    │  setzen die ports um,
│            sim/   (Simulation für PC und Tests)             │
└────────────────────────────────────────────────────────────┘
```

- **core** kennt keine Bibliothek für Hardware oder Oberfläche. Es ist vollständig mit pytest testbar.
- **core/ports.py** definiert pro Gerät eine schmale Schnittstelle (abstrakte Klasse). So hängt
  der Kern von keinem Gerätepaket ab, sondern die Geräte vom Kern.
- **devices** setzt diese Schnittstellen um. Welche Umsetzung geladen wird, entscheidet der
  Start (`photobox --sim` auf dem PC).
- **ui** zeigt den Zustand an und meldet Eingaben. Es entscheidet nichts selbst.

## 3. Nebenläufigkeit

Jedes Gerät hat **genau einen Besitzer-Thread**. Kein anderer Teil spricht es direkt an.

| Thread | Aufgabe |
| --- | --- |
| Haupt-Thread (Qt) | Oberfläche, Zustandsautomat, Zeitgeber (Countdown) |
| Kamera-Thread | Live-Vorschau-Schleife, führt Befehle aus einer Warteschlange aus (fokussieren, auslösen, beenden) |
| Drucker-Thread | sendet Aufträge, beobachtet CUPS-Status, ruft das Hilfsskript auf |
| GPIO | Rückrufe von gpiozero, werden als Ereignisse in den Haupt-Thread gereicht |

Geräte melden sich ausschließlich über **Ereignisse** an den Zustandsautomaten (Qt-Signale mit
Queued Connection). Das Live-Bild gelangt über einen `QQuickImageProvider` in die Oberfläche
(gemessen: volle Kamera-Bildrate ca. 17 Bilder/s, Oberfläche 75 fps).

## 4. Ablauf und Zustände

Der Zustandsautomat ist das Herz der Software. **Fehler sind reguläre Zustände** mit eigener
Anzeige, eigener Anleitung und definierten Ausgängen. Unbekannte Ereignisse werden protokolliert,
aber nie stillschweigend verschluckt.

```
             ┌────────────┐  alles bereit   ┌────────┐ Auslöser ┌───────────┐
  Start ───▶ │ Prüfen     │ ───────────────▶│ Bereit │ ───────▶ │ Countdown │──┐
             │ (Checkliste)│◀── behoben ──┐ └────────┘          └───────────┘  │
             └────────────┘              │      ▲                      ▲        ▼
                   │ Mangel              │      │                      │   ┌──────────┐
                   ▼                     │      │ fertig / Abbruch     └───│ Aufnahme │ ×4
             ┌────────────┐              │      │                          └──────────┘
             │ Fehler mit │──────────────┘ ┌──────────┐  Drucken ┌────────┐     │
             │ Anleitung  │◀────────────── │ Ergebnis │ ───────▶ │ Drucken│◀────┘ Collage
             └────────────┘   Fehler       └──────────┘          └────────┘
                   ▲  (aus jedem Zustand)                            │
                   └─────────────────────────────────────────────────┘
```

| Zustand | Inhalt |
| --- | --- |
| Prüfen | Einschalt-Checkliste: Kamera erkannt und bereit, Drucker erkannt (Warteschlange auf dessen Adresse gesetzt), Stick vorhanden und beschreibbar, Objektiv frei (Live-Bild hell und kontrastreich). Jeder Mangel führt in den passenden Fehlerzustand |
| Start | nach dem Einschalten: Einschalt-Checkliste (Drucker einschalten, Papierkassette einsetzen, Objektivdeckel abnehmen) in Schleife; Knopf 4 „Los“ startet die Geräteprüfung |
| Bereit | kurze Anleitung, ein Knopf zum Starten |
| Countdown | Live-Bild gespiegelt, Countdown, Beleuchtung des Auslösers |
| Aufnahme | Live-Bild prüfen, scharfstellen, auslösen, Bild speichern (4-mal) |
| Ergebnis | Collage anzeigen, Auswahl: drucken oder neu |
| Drucken | Auftrag senden, Status beobachten, Fortschritt anzeigen |
| Fehler | Anleitung aus dem Fehlerkatalog, Knöpfe „Erledigt“ und ggf. „Abbrechen“. „Abbrechen“ verwirft den Durchgang. War dieselbe Behebung schon einmal erfolglos, steht oben „Noch nicht behoben“ |
| Behebung prüfen | nach „Erledigt“: fehlerbezogener Prüftext aus dem Katalog (z. B. „USB-Stick wird geprüft …“), die Geräte werden geprüft. Fehler, die sich nur durch Wiederholen prüfen lassen (Papier, Kassetten: der SELPHY meldet sie nur während eines Druckauftrags), werden durch den erneuten Druck geprüft |
| Behoben | kurze Bestätigung (2 s), dann geht es **dort weiter, wo der Fehler auftrat** (nächstes Foto, Collage, Ergebnis oder Druck); bereits gemachte Fotos bleiben erhalten |

Die Zeiten (Countdown, Anzeigedauer, Rückkehr nach Untätigkeit) stammen aus der Konfiguration
und laufen über monotone Zeitgeber, nie über die Uhrzeit.

## 5. Fehlerkatalog und Anleitungen

Ein zentraler **Fehlerkatalog** (core) ordnet jeder Fehlerursache zu:

- Kennung (z. B. `printer.no_tray`, `camera.lens_cap`, `storage.full`)
- Text für den Bildschirm und Prüftext für „Behebung prüfen“
- ob sich die Behebung nur durch Wiederholen des Vorgangs prüfen lässt
- Anleitung (Name einer QML-Anleitung)
- erlaubte Aktionen (erneut versuchen, abbrechen) und was danach geschieht

Geräte melden Rohbefunde (z. B. Gutenprint-Code `03`, `PTP Timeout`). Ein Übersetzer im jeweiligen
Gerät bildet sie auf Katalog-Kennungen ab. **Unbekannte Codes** führen auf eine allgemeine
Anleitung mit dem Rohcode für die Fehlersuche.

**Anleitungen** liegen im Repo unter `ui/guides/` (QML). Ihre Abbildungen stammen aus dem
Canon-Handbuch und kommen **nicht ins Repo**: Das Skript `tools/extract_guide_images.py`
erzeugt sie reproduzierbar aus einer lokalen Kopie des Handbuch-PDFs (Seite, Ausschnitt,
Freistellung je Abbildung sind im Skript festgelegt) nach `assets/guides/`, das in `.gitignore`
steht. Das Installationsskript ruft die Extraktion auf, wenn das Handbuch angegeben wird.
Fehlt eine Abbildung, zeigt die Anleitung einen Platzhalter mit Text, die Box bleibt bedienbar.
Sie bestehen aus einer kleinen Bausteinbibliothek: Schritt, Bild, Klappe (Drehung um ein
Scharnier), Einschieben, Pfeil, Bildunterschrift, Ablauf. Ein **Vorschau-Programm**
(`photobox-guide-preview <name>`) zeigt eine Anleitung auf dem PC im Fenster mit Schritt-Steuerung,
damit Anleitungen gemeinsam optimiert werden können. Vorgesehene Anleitungen: Tintenkassette
einsetzen (inkl. Verriegelung entfernen), Papierkassette befüllen und einsetzen,
Einschalt-Checkliste, Objektivdeckel, Kamera aus- und einschalten, Stick einstecken bzw. leeren.

## 6. Kamera

- Besitzer ist der Kamera-Thread. Die Verbindung wird **in jedem Fall sauber beendet** (auch bei
  Ausnahmen, Signalen und regulärem Beenden). Hintergrund: Ein Absturz mitten in der Live-Vorschau
  hat die Kamera bis zum Aus- und Einschalten blockiert.
- **Hängt die Kamera** (wiederholte Zeitüberschreitung), meldet das Gerät `camera.hung`. Die Anleitung
  lautet „Kamera aus- und wieder einschalten“. Danach verbindet sich der Thread neu.
- **Bildprüfung vor der Aufnahme** anhand des Live-Bilds: Helligkeit, Kontrast, Schärfemaß.
  Erkennt Objektivdeckel und grobe Fehlfokussierung, weil die Kamera beides nicht zuverlässig meldet.
- **Scharfstellen vor jedem Foto:** Live-Vorschau aus (`viewfinder=0`), auslösen (die Kamera
  stellt dabei selbst scharf), herunterladen, Live-Vorschau wieder an. Etwa 3 s ohne Vorschau je Foto.
  `autofocusdrive` wirkt bei der 1000D nicht und wird nicht verwendet.
- Die Kamera-Einstellungen (Bildformat, Weißabgleich, Fokusmodus) werden beim Verbinden gesetzt
  und kommen aus der Konfiguration.

## 7. Drucker

**Weg:** CUPS-Warteschlange `photobox` mit Gutenprint-Treiber für den CP1300. `ipp-usb` ist für den
Drucker per Quirk-Datei gesperrt.

**Hilfsskript** `photobox-printer-helper` (Bash, im Repo unter `system/`, installiert nach
`/usr/local/sbin/`). Die Box-Software ruft es über eine sudoers-Regel auf, die **nur** dieses
Skript erlaubt. Es nimmt ausschließlich feste Befehle an und gibt maschinenlesbar aus:

| Befehl | Wirkung |
| --- | --- |
| `status` | Gutenprint-Backend `-s`: Zustand, Fehlercode, Medium |
| `reset` | Gutenprint-Backend `-R` (Fehler in der Drucker-Firmware löschen) |
| `detect` | angeschlossenen CP1300 suchen (`lpinfo -v`), Adresse mit Seriennummer ausgeben |
| `attach <adresse>` | Warteschlange auf diese Adresse setzen und freigeben |
| `enable` | angehaltene Warteschlange freigeben |

Die Software selbst nutzt für Aufträge und Statusabfragen pycups ohne Root. Das Drucker-Modul
(`devices/real/printer.py`) läuft in einem eigenen Thread. Die Collage (quer) wird für die
hochformatige Postkarte um 90° gedreht, Pixel 1:1.

**Freigabe während des Drucks (Entscheidung):** Fehler zeigen sich zu Beginn des Drucks (Papiereinzug,
ca. 13 s). Sobald CUPS den Auftrag vollständig an den Drucker übergeben hat (ca. 20 s), meldet das
Modul „gedruckt“, und die Box ist für den nächsten Gast bereit. Der Drucker druckt im Hintergrund
fertig (ca. 1 min); ein weiterer Druck wartet darauf. Ein Fehler in dieser Hintergrundphase
unterbricht keinen Durchgang, sondern wird beim nächsten Druck oder bei der nächsten Prüfung gemeldet.

**Druckertausch:** Die CUPS-Adresse enthält die Seriennummer. Beim Prüfen und wenn ein Drucker
neu angeschlossen wird, ruft die Software `detect` und bei Bedarf `attach` auf. So lässt sich der
Drucker auch im Einsatz tauschen.

**Ablauf bei einem Druckfehler** (abgeleitet aus dem Doppeldruck im Praxistest):

1. Fehler erkennen: Code aus dem CUPS-Statustext (`… (03)`), Warteschlange ist angehalten.
2. Wartenden CUPS-Auftrag **verwerfen**, damit keine automatische Wiederholung entsteht.
3. Fehlerzustand mit passender Anleitung. Der Nutzer behebt die Ursache und bestätigt am Knopf.
4. `status` prüfen. Ist der Fehler noch da: zurück zu 3.
5. Vor dem erneuten Druck den Druckerstatus abfragen: Ist der Drucker **nicht „Idle“**, druckt
   er gerade die von der Firmware behaltenen Daten selbst. Dann abwarten und fertig, **kein neuer
   Auftrag**. Meldet er noch einen Fehler: `reset`, erneut prüfen. Sonst Warteschlange freigeben
   und Auftrag neu senden.

Schritt 5 muss in der Drucker-Phase für jede Fehlerart am Gerät bestätigt werden.

**Layout:** Gedruckt wird randlos mit 300 dpi ohne Skalierung durch CUPS (`ppi=300`). Die Collage
wird in der nativen Größe mit Überdruck erzeugt (1872 × 1248 px quer) und hält einen
Rand von 7 mm rundum ein. Gemessener Beschnitt an der Perforation des CP1300: links 6 mm,
rechts 4 mm, oben 4 mm, unten 3 mm, mit etwa 1 mm Streuung. Mit 7 mm bleibt jedes Foto innerhalb
der Perforation, unabhängig vom Einzug; dafür ist der weiße Rand ungleich. (Ein Rand von 2 mm,
bei dem die Fotos über den Papierrand liefen, schnitt bis zu 3 mm Bild ab; geändert 29.11.2026.)

**Hintergrund und Motiv (Phase 8):** In `[collage]` der `photobox.toml` lassen sich zwei Dateien
vom Stick nennen (JPG, PNG oder SVG) oder mit dem Wert `"stil"` die Bilder des gewählten Stils
(`src/photobox/themes/<stil>/background.svg` und `motif.svg`, eigene Zeichnungen). Der **Hintergrund** füllt das ganze Blatt hinter den Fotos
(zugeschnitten auf das Seitenverhältnis, also bis an den Papierrand) und ist im Rand und in den
Zwischenräumen sichtbar. Das **Motiv** (z. B. Namen und Datum) ersetzt eine Kachel
(`motif_position` 1–4 in Lesereihenfolge, Standard 1 = oben links). Es wird ganz gezeigt, nie
beschnitten, und in der Kachel zentriert; drumherum und durch transparente Stellen eines PNG ist
der Hintergrund zu sehen. Mit Motiv macht die Box ein Foto weniger (höchstens 3). Beide Bilder
werden beim Start einmal geladen (`load_design`); fehlt eine Datei oder ist sie unlesbar, steht
das im Protokoll und die Collage entsteht ohne sie. Pfade außerhalb des Sticks werden abgelehnt.

SVG-Dateien rendert librsvg beim Start in Druckgröße (`core/artwork.py`). Ein Motiv kann ein
**Textfeld** enthalten: ein unsichtbares Element mit `id="text"`, z. B.
`<rect id="text" x=".." y=".." width=".." height=".." fill="none"/>`. Dort setzt die Box den
Text aus `motif_text` ein („|“ = neue Zeile), sonst den Standardtext des Felds, zentriert und so
groß, wie er hineinpasst. Attribute am Feld: `data-font` (eine Schriftdatei aus
`src/photobox/ui/fonts`), `data-color`, `data-text` (Standardtext). Gezeichnet wird der Text mit
Pillow; librsvg liefert die Lage des Felds (in Einheiten der natürlichen Größe, deshalb rechnet
die Box sie selbst auf die Ausgabegröße um). Die Motive der Stile haben das Format einer Kachel
(841 × 529) und füllen sie ganz aus.

**Vorschau:** `photobox-collage-preview` zeigt die Collage mit Beispielfotos am PC, mit den
Einstellungen aus einem Stick-Ordner (`--stick`) und Optionen zum Überschreiben (`--style`,
`--background`, `--motif`, `--text`, `--position`). In der Seitenleiste des Fensters lassen sich
Stil, Hintergrund und Motiv (aus, Stil oder eine Bilddatei des Stick-Ordners) umschalten und der
Motivtext eingeben; die Collage entsteht dabei in einem eigenen Thread, damit das Tippen flüssig
bleibt. Das Fenster aktualisiert sich auch, sobald eine Datei geändert wird; `--out` speichert
die Collage nur als Datei, `--screenshot` das Fenster.

## 8. Taster, Beleuchtung, Blitz

| Element | GPIO | Rolle im neuen Ablauf |
| --- | --- | --- |
| Button 1 (rot, ganz rechts) | 26, Licht 19 | **nur Auslöser** (Durchgang starten) |
| Button 2 | 5, Licht 11 | Drucken |
| Button 3 | 10, Licht 22 | Abbrechen |
| Button 4 (ganz links) | 17, Licht 4 | Weiter: „Fertig“ (Ergebnis), „Erledigt“ (Fehler behoben) |
| LED-Blitz | 18 (PWM) | Blitz bzw. gedimmtes Licht |

- Der Ablauf legt je Zustand fest, welche Knöpfe eine Funktion haben und wie sie beschriftet sind.
  Die Beschriftungen erscheinen in einer Leiste am unteren Bildschirmrand direkt über den Knöpfen
  (die Knöpfe sitzen unter dem Monitor). **Genau die beschrifteten Knöpfe leuchten**, Licht und
  Beschriftung können also nicht auseinanderlaufen.
- Der Blitz wird über die **Hardware-PWM** des Pi gedimmt (`dtoverlay=pwm,pin=18,func=2` in
  `config.txt`, Ansteuerung über `/sys/class/pwm`). Software-PWM flackerte unter Last sichtbar.
  Mit dem Overlay liegt GPIO 18 schon beim Booten als PWM-Ausgang auf „low“ (ein schwebender
  Pin hatte den Blitz im Test eingeschaltet).
- Helligkeit je Zustand (konfigurierbar unter `[flash]`): Bereitschaft 2 %, Live-Vorschau
  (Countdown) 20 %, Aufnahme 100 %.
- Entprellung in der Software (die Platine hat zusätzlich RC-Glieder).
- Relais (GPIO 9), 5-V-Ausgang (GPIO 6) und die Echtzeituhr werden nicht genutzt.

## 9. Ablage, Konfiguration, Protokolle

**Stick:** wird von der Desktop-Sitzung automatisch eingebunden (wie bisher unter `/media/pi/…`).
Die Software sucht den ersten beschreibbaren Wechseldatenträger. Ohne Stick arbeitet die Box
nicht mit Fotos, sondern zeigt die Anleitung „Stick einstecken“.

**Fotoablage nach DCF:**

```
DCIM/100PHOTO/PBOX0001.JPG   Einzelbild 1
             /PBOX0002.JPG   Einzelbild 2
             /PBOX0003.JPG   Einzelbild 3
             /PBOX0004.JPG   Einzelbild 4
             /PBOX0005.JPG   Collage
```

- Die nächste Nummer ergibt sich aus der höchsten vorhandenen Nummer im Ordner.
- Ein Durchgang belegt 5 aufeinanderfolgende Nummern und wird erst gespeichert, wenn noch
  alle 5 frei sind. Sonst führt er auf `storage.full` („Stick voll, bitte leeren“). Es gibt keinen Folgeordner.
- Dateien werden zuerst unter einem temporären Namen geschrieben und dann umbenannt, damit bei
  Stromausfall keine halben Bilder entstehen.

**Konfiguration:** Alle Werte haben eingebaute Standardwerte. Optional liegt auf dem Stick
`photobox.toml`, das einzelne Werte überschreibt (Zeiten, Kamera-Einstellungen, Hintergrund
und Motiv der Collage). Ungültige Werte werden protokolliert und durch den Standardwert ersetzt. Die
Box startet immer. Hintergrund und Motiv liegen als Bilddateien ebenfalls auf dem Stick.

**Konfigurator:** Webseite auf GitHub Pages (`web/configurator/`), die `photobox.toml` erstellt,
lädt und prüft, ganz im Browser. Sie enthält keine eigenen Regeln: `config.schema()` beschreibt
jeden Wert (Typ, Standard, Bereich, Auswahl, Beschreibung), `tools/build_configurator.py` schreibt
das als `schema.json` neben die Seite, zusammen mit der Collage-Geometrie, den SVG-Bildern der
Stile, den Schriften und Aufnahmen des echten Startbildschirms je Stil (hell und dunkel,
`photobox-style-preview --screenshots`, in der Action unter Xvfb). Die Seite schreibt die Datei
wie `render_config` und prüft geladene Dateien wie `load_config`; ein Test vergleicht beides mit
Node. Die Collage-Vorschau bildet `compose()` und `draw_text()` nach (gleiche Schriftdateien;
Abweichungen nur durch die Schriftvermessung des Browsers). TOML-Leser: smol-toml (BSD-3-Clause,
in `web/configurator/vendor/`).

**Protokolle:** Jede Zeile trägt eine Startnummer und die Zeit seit dem Start (monoton), keine Uhrzeit.
Sie gehen an journald (im Arbeitsspeicher, weil das System schreibgeschützt ist) und, wenn ein
Stick steckt, zusätzlich in `photobox-log/start-<nummer>.log` auf dem Stick. Die Startnummer
ergibt sich aus den vorhandenen Protokolldateien.

## 10. Simulation und Tests

Die Software läuft auf dem PC mit `photobox --sim` in einem Fenster (1280 × 1024).

| Gerät | Simulation |
| --- | --- |
| Kamera | Live-Bild aus erzeugten Testbildern oder einem Bilderordner, Aufnahmen als Testbilder mit Nummer |
| Drucker | „druckt“ in einen Ordner (PNG), Druckdauer simuliert |
| Taster/Licht/Blitz | Tasten 1 bis 4 auf der Tastatur, Lichter als Anzeige im Fenster |
| Stick | Ordner auf dem PC |

**Fehler einspielen:** Ein Steuerfenster der Simulation löst jeden Eintrag des Fehlerkatalogs aus
(Papier leer, Kassette fehlt, Kamera hängt, Stick voll …). So lassen sich alle Anleitungen und
Abläufe ohne Box durchspielen.

**Automatische Tests** (pytest in der Conda-Umgebung `photobox`): Zustandsautomat mit simulierten
Geräten (auch alle Fehlerpfade), DCF-Nummerierung, Collage-Layout, Konfiguration, Zuordnung der
Druckercodes. Tests nutzen nur synthetische Daten.

**Tests am Gerät:** pro Phase gezielte Tests, vor der Freigabe ein Dauertest mit mehreren hundert
Durchgängen.

## 11. Installation und Betrieb

Ein Installationsskript im Repo (`system/install.sh`) richtet ein frisches Raspberry Pi OS ein:
Pakete, Hilfsskript und sudoers-Regel (die Standardregel `010_pi-nopasswd` wird entfernt),
`ipp-usb`-Sperre, CUPS, Polkit-Regel für den Stick, `config.txt` (Blitz-Pin), Kiosk-Sitzung
(`system/kiosk/photobox-session`, Neustart nach Absturz, Desktop per Esc), Startbild (Plymouth),
Bildschirmschoner aus, Abbildungen der Anleitungen vom Stick. Den Mauszeiger blendet die Software
im Vollbild selbst aus. Als **letzter Schritt** wird der Schreibschutz aktiviert. Anleitung:
`docs/installation.md`.

**Sitzung:** Kiosk ohne Desktop. labwc startet nur die Photobox auf schwarzem Hintergrund, davor
zeigt Plymouth einen eigenen Startbildschirm. Hält man an einer angeschlossenen Tastatur **Esc
3 Sekunden** (mit ablaufendem Balken), beendet sich die Photobox sauber und die Desktop-Oberfläche
startet zur Wartung. Im Betrieb steckt keine Tastatur.

Aktualisieren: Schreibschutz aus, neue Version einspielen, Installationsskript erneut ausführen
(es ist wiederholbar), Schreibschutz an.

## 12. Repo-Struktur

```
photobox/
├── src/photobox/
│   ├── core/          Zustandsautomat, Ablauf, Fehlerkatalog, Collage, Ablage, Konfiguration,
│   │                  Schnittstellen der Geräte (ports.py)
│   ├── devices/
│   │   ├── real/      gphoto2, CUPS, gpiozero, Dateisystem
│   │   └── sim/       Simulation
│   ├── ui/            Bridge (Python), QML-Ansichten
│   │   └── guides/    Anleitungs-Bausteine und Anleitungen
│   └── app.py         Start, Auswahl real/sim
├── assets/            Abbildungen für Anleitungen, Standard-Hintergründe
├── system/            install.sh, Hilfsskript, sudoers, Kiosk, Startbild, ipp-usb-Quirk
├── tools/             Hilfsprogramme (Karte vorbereiten, Konfigurator bauen, Dauertest, …)
├── web/configurator/  Konfigurator für photobox.toml (GitHub Pages)
├── .github/workflows/ Veröffentlichung des Konfigurators
├── tests/
└── docs/
```

## 13. Offene Punkte

| Punkt | Klärung in |
| --- | --- |
| Verhalten des Druckers bei jeder Fehlerart (druckt er nach der Behebung selbst weiter?), nicht getestete Codes | Drucker-Phase |
| Genauer Sicherheitsrand und Collage-Layout | Drucker-Phase |
| Gleichzeitiger Zugriff auf das USB-Gerät durch `status` und einen laufenden Druck | Drucker-Phase |
| Stick-Erkennung, falls die Desktop-Sitzung nicht einbindet | Ablage-Phase |
