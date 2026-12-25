# Implementierungsplan – Photobox

Stand: Entwurf vom 28.11.2026. Grundlage: [`ARCHITECTURE.md`](ARCHITECTURE.md),
[`docs/ziele.md`](docs/ziele.md).

## Arbeitsweise

- Strikt phasenweise. Nach jeder Phase Abnahme durch den Nutzer, erst dann Merge nach `main`
  und Beginn der nächsten Phase.
- Pro Phase ein Branch `phase-<n>-<kurzname>`.
- Jede Phase endet mit: automatischen Tests (pytest, Conda-Umgebung `photobox`), Lauf in der
  Simulation auf dem PC und, wo Hardware betroffen ist, einem Test am Gerät (Testkarte).
- Offene Punkte aus `ARCHITECTURE.md` Abschnitt 13 werden in der genannten Phase **zuerst** geklärt.

## Übersicht

| Phase | Branch | Ergebnis |
| --- | --- | --- |
| 0 | `phase-0-bestandsaufnahme` | Ziele, Praxistest, Architektur, Plan |
| 1 | `phase-1-fundament` | lauffähiges Grundgerüst in der Simulation |
| 2 | `phase-2-kamera` | echte Kamera mit Live-Bild, Fokus, Aufnahme, Bildprüfung |
| 3 | `phase-3-fotoablauf` | vollständiger Fotoablauf mit Tastern und Ablage auf dem Stick, **erste Box ohne Druck** |
| 4 | `phase-4-drucker` | Druck mit Fehlererkennung und Druckertausch, **Funktionsumfang der alten Box erreicht** |
| 5 | `phase-5-anleitungen` | Anleitungs-Bausteine, Vorschau-Programm, alle Anleitungen |
| 6 | `phase-6-oberflaeche` | endgültige Bedienung: Startseite mit einem Knopf, Gestaltung |
| 7 | `phase-7-system` | Installationsskript, Schreibschutz, Autostart, Dauertest, **Freigabe für den Einsatz** |
| 8 | `phase-8-erweiterungen` | Kann-Wünsche: Hintergrund und Motiv in der Collage |
| 9 | `phase-9-konfigurator` | Konfigurator für `photobox.toml` als Webseite auf GitHub Pages |

## Phase 1 – Fundament

**Ziel:** Ein Grundgerüst, das auf dem PC in der Simulation startet und den Ablauf mit
Platzhalter-Ansichten durchläuft.

- Projektstruktur nach `ARCHITECTURE.md` Abschnitt 12, `pyproject.toml`, `environment.yml` für die
  Conda-Umgebung `photobox` (Versionen wie auf dem Pi)
- Geräte-Schnittstellen (Camera, Printer, Panel, Storage) und einfache Simulationen
- Zustandsautomat mit allen Zuständen aus Abschnitt 4, Fehler als Zustände
- Fehlerkatalog als Datenstruktur (erste Einträge)
- Konfiguration: Standardwerte, optionales `photobox.toml`, Validierung mit Rückfall auf Standardwerte
- Protokolle mit Startnummer und monotoner Zeit
- QML-Fenster mit Platzhalter-Ansichten je Zustand, Simulation über Tastatur (Tasten 1 bis 4)
- Steuerfenster der Simulation zum Auslösen von Fehlern
- pytest-Grundgerüst, Tests für Zustandsautomat und Konfiguration

**Abnahme:** `photobox --sim` startet auf dem PC, ein Durchgang lässt sich mit Platzhalterbildern
durchspielen, Fehler lassen sich einspielen und wieder beheben, Tests laufen grün.

## Phase 2 – Kamera

**Ziel:** Die echte Kamera ist angebunden und robust.

- **Zuerst:** Testablauf zum Fokussieren der 1000D am Gerät, mit Live-Bild auf dem Monitor und
  Messpunkt-Markierung. Entscheidung über die Fokus-Strategie oder die Rückfallebene „fester Fokus“
- Kamera-Thread mit Befehlswarteschlange, Live-Vorschau über `QQuickImageProvider`, gespiegelt
- Aufnahme und Download, Kamera-Einstellungen aus der Konfiguration
- Sauberes Beenden in jedem Fall, Erkennen einer hängenden Kamera (`camera.hung`), Neuverbinden
- Bildprüfung vor der Aufnahme (Helligkeit, Kontrast, Schärfemaß) → `camera.lens_cap`, `camera.blurry`
- Simulation: Testbilder für Live-Bild und Aufnahme, einspielbare Kamerafehler

**Abnahme am Gerät:** Live-Bild flüssig, 50 Aufnahmen hintereinander ohne Fehler, Objektivdeckel
wird erkannt, eine abgezogene und wieder angesteckte Kamera wird wieder gefunden.

## Phase 3 – Fotoablauf

**Ziel:** Die Box macht vollständige Durchgänge mit echter Kamera, Tastern und Stick, noch ohne Druck.

- Ablauf Bereit → Countdown → 4 Aufnahmen → Collage → Ergebnis, mit Zeiten aus der Konfiguration
- Collage im Druckformat mit Sicherheitsrand (vorläufiger Wert 6 mm)
- Ablage nach DCF (`DCIM/100PHOTO/PBOX0001.JPG` …), 5 Nummern pro Durchgang, sicheres Schreiben,
  `storage.full`, `storage.missing`, `storage.readonly`
- Stick-Erkennung, Protokolle zusätzlich auf dem Stick
- Taster mit Entprellung, Beleuchtung je nach Zustand, Blitz (voll bei Aufnahme, gedimmt sonst)
- Knopfbelegung wie in Phase 1 festgelegt (rot = Auslöser, 2 = Drucken, 3 = Abbrechen, 4 = Weiter)

**Abnahme am Gerät:** 20 Durchgänge mit Tastern, alle Bilder korrekt nummeriert auf dem Stick,
Stick voll und Stick fehlt werden angezeigt, die Box startet ohne Inhalt auf dem Stick normal.

## Phase 4 – Drucker

**Ziel:** Drucken mit vollständiger, von der Software gesteuerter Fehlerbehandlung.

- **Zuerst:** Am Gerät jede Fehlerart durchspielen (Papier leer, Kassette fehlt, Farbkassette
  fehlt/leer, Stromtrennung beim Kassettenwechsel, ggf. Papierstau): Code, Verhalten nach der
  Behebung (druckt er selbst weiter?), Wirkung von Reset. Gleichzeitiger Zugriff `status` während
  eines Drucks
- Hilfsskript `photobox-printer-helper` (`status`, `reset`, `detect`, `attach`) und sudoers-Regel
- CUPS-Warteschlange, Druck randlos mit `ppi=300`, Collage im nativen Format
- Druckertausch: Erkennen und Umstellen der Warteschlange beim Prüfen und beim Anstecken
- Fehlerablauf nach `ARCHITECTURE.md` Abschnitt 7, Zuordnung der Codes im Fehlerkatalog,
  allgemeiner Fall für unbekannte Codes, Sonderfall Code `0A`
- Sicherheitsrand und Layout anhand von Testdrucken festlegen
- Simulation: Druck in einen Ordner, einspielbare Druckerfehler

Stand 28.11.2026: Code, Hilfsskript, sudoers-Regel und `ipp-usb`-Sperre fertig und mit
Attrappen getestet, auf der Testkarte installiert. Die Tests am Gerät folgen nach
[`docs/testplan-drucker.md`](docs/testplan-drucker.md).

**Abnahme am Gerät:** Jede getestete Fehlerart führt in den passenden Fehlerzustand und lässt sich
ohne Taste am Drucker beheben, kein Doppeldruck, kein verlorener Druck, Druckertausch funktioniert.
Die Box kann jetzt alles, was die alte konnte.

## Phase 5 – Anleitungen

**Ziel:** Jeder Fehlerzustand zeigt eine verständliche, animierte Anleitung.

- Bausteinbibliothek in QML: Schritt, Bild, Klappe, Einschieben, Pfeil, Bildunterschrift, Ablauf
- Vorschau-Programm `photobox-guide-preview` für den PC mit Schritt-Steuerung
- Erste Anleitung „Tintenkassette einsetzen“ nach dem Vorbild der HTML-Animation, gemeinsam optimieren
- Weitere Anleitungen: Verriegelung der Tintenkassette entfernen, Papierkassette befüllen und
  einsetzen, Einschalt-Checkliste (Papierkassette eingesetzt, Drucker eingeschaltet),
  Objektivdeckel, Kamera aus- und einschalten, Stick einstecken bzw. leeren, allgemeiner Fehler
- Skript `tools/extract_guide_images.py`: extrahiert und bearbeitet die Abbildungen reproduzierbar
  aus einer lokalen Kopie des Handbuch-PDFs nach `assets/guides/` (nicht im Repo). Platzhalter,
  falls eine Abbildung fehlt

**Abnahme:** Alle Anleitungen in der Vorschau und auf dem Gerät flüssig, vom Nutzer freigegeben.

## Phase 6 – Oberfläche

**Ziel:** Die endgültige, narrensichere Bedienung.

- **Zuerst:** Stilrichtung festlegen. Zwei bis drei Entwürfe derselben Ansichten (Bereit,
  Countdown, Fehler, Ergebnis) zum Vergleich, danach alle Farben, Schriften und Formen zentral
  in einer Stil-Datei (`Theme.qml`). Der Platzhalter-Stil aus Phase 1 gefällt noch nicht
- Startseite mit kurzer Anleitung und einem Knopf, Countdown, Ergebnis- und Druckansicht
- Einheitliche Gestaltung, große Schrift, Hinweise, welche Knöpfe gerade leuchten und was sie tun
- Rückkehr in den Bereitschaftszustand nach Untätigkeit
- Mauszeiger ausblenden, unabhängig von der Bildschirmauflösung
- Prüfen: Collage schon während des Speicherns anzeigen (Speichern dauert auf dem
  vorhandenen Stick ca. 5 s)

**Abnahme:** Ein Durchgang ist für Gäste ohne Erklärung bedienbar (Test mit einer unbeteiligten Person).

## Phase 7 – System und Freigabe

**Ziel:** Eine reproduzierbar installierte, schreibgeschützte Box, freigegeben für den Einsatz.

- `system/install.sh`: Pakete, Rechte, Hilfsskript und sudoers, `ipp-usb`-Sperre, CUPS,
  Polkit-Regel für den USB-Stick (`system/polkit/`), `config.txt` mit
  `dtoverlay=pwm,pin=18,func=2` (Hardware-PWM für den Blitz, Pin nach dem Booten „low“),
  Kiosk-Sitzungsskript mit Neustart nach Absturz (statt systemd-User-Dienst, Entscheidung 29.11.2026), Schreibschutz als letzter Schritt. Wiederholbar ausführbar.
  Entscheiden: Raspberry Pi OS gibt `pi` uneingeschränktes sudo ohne Passwort
  (`/etc/sudoers.d/010_pi-nopasswd`), das hebelt die eng gefasste Regel für das Hilfsskript aus.
  Achtung: `raspi-config` setzt beim Schreibschutz auch `/boot/firmware` in der `fstab` auf `ro`;
  Änderungen an `config.txt` danach nur mit `mount -o remount,rw /boot/firmware`
- Installation auf einer frisch geflashten Karte nach Anleitung im Repo
- Dauertest am Gerät: 20 Durchgänge, davon 3 mit Druck (`tools/endurance.py`), Stromausfall-Test
  (Stecker ziehen im Bereit-Zustand), Neustart der Software nach erzwungenem Absturz
  (Umfang mit dem Nutzer am 29.11.2026 festgelegt)
- Kiosk-Sitzung ohne Desktop: labwc startet nur die Photobox auf schwarzem Hintergrund
- Eigener Startbildschirm beim Booten (Plymouth) für einen Übergang ohne Desktop
- Wechsel zum Desktop: **Esc an einer angeschlossenen Tastatur 3 Sekunden halten**, dabei läuft ein
  Balken auf dem Bildschirm ab. Loslassen bricht ab. Danach beendet sich die Photobox sauber
  (Kamera getrennt) und die Desktop-Oberfläche startet. Zurück per Neustart oder Desktop-Symbol.
  Im Betrieb steckt keine Tastatur. Kein Wartungsmodus über die Taster

**Abnahme:** Neu installierte Karte besteht den Dauertest. Freigabe der Version 1.0.

## Phase 8 – Erweiterungen

**Ziel:** Die Kann-Wünsche aus `docs/ziele.md`.

- Installation ohne SSH: Karte am PC vorbereiten (`tools/prepare_card.py`), der Pi installiert
  sich beim ersten Start selbst (cloud-init, braucht Netz) (gewünscht 29.11.2026)
- Hintergrundbild für die Collage und Ersetzen eines der vier Fotos durch ein Motiv (vom Stick)
- Weitere Wünsche, die bis dahin entstehen

**Abnahme:** nach Vereinbarung je Erweiterung.

## Phase 9 – Konfigurator

**Ziel:** Betreuer erstellen und bearbeiten `photobox.toml` in einer Webseite, ohne die
TOML-Schreibweise zu kennen (gewünscht 25.12.2026).

- Webseite auf GitHub Pages, läuft ganz im Browser (nichts wird hochgeladen):
  neue Datei erstellen, bestehende Datei laden und bearbeiten, `photobox.toml` herunterladen
- Regeln (Werte, Standards, Bereiche, Auswahllisten, Kommentare) werden aus `config.py`
  erzeugt, nicht in der Seite wiederholt; die heruntergeladene Datei gleicht der Vorlage der Box
- Vorschau der Collage mit den SVG-Bildern der Stile und dem Motivtext in derselben Schrift
  (Schriftdateien aus dem Repo, keine Anfrage an Google)
- Vorschau des Startbildschirms: Aufnahmen der echten Oberfläche je Stil, hell und dunkel,
  beim Bauen erzeugt (GitHub-Action mit Xvfb)
- Build-Skript `tools/build_configurator.py`, Veröffentlichung per GitHub-Action

**Abnahme:** Datei aus dem Konfigurator wird von der Box ohne Korrektur übernommen; geladene
Dateien werden wie von der Box geprüft; Vorschau stimmt mit `photobox-collage-preview` überein.
