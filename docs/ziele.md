# Photobox – Ziele und Wünsche

Nov 28, 2026 · @Ferdinand

## Ausgangslage

Die Photobox läuft auf dem Software-Stand von 2018/2019 und einem System, das seit 2020 nicht mehr aktualisiert wurde. Grundlage ist die Bestandsaufnahme vom 28.11.2026.

| Bereich | Ist-Zustand |
| --- | --- |
| Gerät | Raspberry Pi 3 Model B, 1 GB RAM |
| System | Raspbian 9 stretch, Python 3.5, Root schreibgeschützt mit RAM-Overlay |
| Software | Fork von reuterbal/photobooth, Branch development + lokale Änderungen (gesichert als Branch `pi-stand-2020` im Fork ferdinandkeil/photobooth) |
| Kamera | Canon EOS 1000D über gphoto2, Weißabgleich fest auf Tungsten |
| Drucker | Canon SELPHY CP1300 über CUPS, Format 148 × 100 mm |
| Bedienung | GPIO-Taster: Auslöser, Neustart, Drucken, Beenden; LED-Blitz und Lampe |
| Ablage | USB-Stick, Collage 2 × 2 |

Upstream liegt 104 Commits vor deinem Fork und ist seit 2022 inaktiv.

## Leitlinien

Diese Grundsätze haben sich in vielen Jahren Einsatz bewährt oder ergeben sich aus ihm.

- **Schreibgeschütztes Root-Dateisystem ist gesetzt.** Es hat nie Probleme gemacht und macht die Box narrensicher: Ausschalten zu jedem Zeitpunkt ist unkritisch.
- **Kein Einstellungsmenü in der Oberfläche.** Das Bedienkonzept mit Einstellungsmenü hat sich nicht bewährt. Gäste und Ausleiher sehen nur den Fotoablauf.
- **Konfiguration für Fortgeschrittene über den USB-Stick**, etwa eine Konfigurationsdatei und Hintergrundmotive auf dem Stick.
- **Entscheidung (28.11.2026): Die Box arbeitet ohne Inhalte auf dem Stick.** Wird der USB-Stick komplett formatiert, muss die Box mit Standardeinstellungen normal arbeiten. Auf dem Stick liegen nur optionale Anpassungen und die Fotos.
- **Entscheidung (28.11.2026): Die Anleitungen gehören zur Software** und liegen *nicht* auf dem USB-Stick.
- **Entscheidung (28.11.2026): Die Software läuft auch auf dem PC.** Kamera, Drucker und GPIO werden dort simuliert (Mocks), damit Ablauf, Oberfläche und Fehlerfälle ohne Box entwickelt und getestet werden können. Lokale Tests laufen in einer eigenen Conda-Umgebung `photobox`.
- **Entscheidung (28.11.2026): Die Software steuert die Druckerfehler.** Am Drucker werden keine Tasten gedrückt. Die Tintenkassette wird bei eingeschaltetem Drucker gewechselt (laut Handbuch zulässig, am Gerät bestätigt am 28.11.2026); der Drucker muss dafür nicht ausgeschaltet werden. Der Nutzer wird am Bildschirm durch die Behebung geführt, die Software entscheidet danach, wie es weitergeht (neu drucken oder verwerfen).
- **Entscheidung (28.11.2026): Druckweg Gutenprint über CUPS** (Treiber für den CP1300, Backend `canonselphyneo`), nicht IPP über USB. Gründe: genaue Fehlercodes, Reset der Drucker-Firmware per Software (`-R`), klarer Zustand nach einem Fehler. `ipp-usb` wird für den Drucker gesperrt. Status (`-s`) und Reset (`-R`) brauchen Root-Rechte: Sie werden in einem eigenen Skript gekapselt, das die Box-Software über eine eng gefasste sudoers-Regel aufruft. Der Drucker liegt hinter einer abgegrenzten Schnittstelle, damit ein späterer Wechsel möglich bleibt.
- **Entscheidung (28.11.2026): Drucken blockiert die Box nur kurz.** Druck starten, warten, bis er erfolgreich läuft (Fehler treten zu Beginn auf, ca. 20 s), dann die nächste Aufnahme erlauben. Der Drucker druckt im Hintergrund fertig.
- **Entscheidung (28.11.2026): Scharfstellen vor jedem Foto.** Gelöst: Vor jedem Foto wird die Live-Vorschau ausgeschaltet (`viewfinder=0`), beim Auslösen stellt die Kamera dann selbst scharf (siehe `praxistest.md`).
- **Entscheidung (28.11.2026): Anleitungen aus QML-Bausteinen**, jede Anleitung als kurze QML-Datei mit Abbildungen aus dem Handbuch, dazu ein Vorschau-Programm für den PC.
- **Entscheidung (28.11.2026): Stile.** Sechs Stile: Standard (hell), Disco (70er, Diskokugel, Tanzfläche), Hochzeit, Geburtstag, Rock’n’Roll, Weihnachten. Optional dunkler Startbildschirm (`[ui] dark_ready = true`), z. B. für Abendveranstaltungen; alle übrigen Bildschirme bleiben hell. Alle mit hellem Hintergrund wegen der hellen Blitzbeleuchtung um den Bildschirm. Dekorationen nur auf dem Startbildschirm. Die **Fehlerseite ist in jedem Stil gleich** (neutral, hebt sich ab), ihr Titel in der Schrift der Anleitungen; die Knopfleiste bleibt im Stil. Beschriftungen stehen mit einem Zeiger genau über den Knöpfen (gemessen: 11 %, 24 %, 77 %, 90 % der Bildschirmbreite).
- **Entscheidung (29.11.2026): Installation und System.** Die Standardregel `010_pi-nopasswd` wird entfernt: Die Photobox darf nur das Drucker-Hilfsskript ohne Passwort aufrufen, Wartung mit sudo braucht das Passwort von `pi`. Installation per `git clone` des öffentlichen Repos und `sudo system/install.sh` (wiederholbar). Die Handbuch-Abbildungen erzeugt `install.sh` aus den beiden PDFs auf dem USB-Stick, wenn sie dort liegen; sonst zeigen die Anleitungen Platzhalter. Startbild beim Booten: heller Grund, Schriftzug „Photobox“ und ein Kamera-Symbol im Stil der Oberfläche. Neustart nach einem Absturz übernimmt das Kiosk-Sitzungsskript, das labwc anstelle des Desktops startet (statt eines systemd-User-Dienstes); es startet bei Esc auch den Desktop.
- **Entscheidung (25.12.2026): Konfigurator als Webseite.** `photobox.toml` lässt sich in einer Webseite auf GitHub Pages erstellen und bearbeiten (Phase 9). Die Seite liest die Regeln aus einem Schema, das beim Bauen aus `config.py` erzeugt wird; nichts davon steht doppelt im Repo. Schriften kommen aus dem Repo statt von Google Fonts (gleiche Schrift wie auf der Box, keine Anfrage an Google). Der Startbildschirm wird als Aufnahme der echten Oberfläche gezeigt (je Stil hell und dunkel, erzeugt in der GitHub-Action), nicht im Browser nachgebaut; die Chips zeigen dort die Standardwerte. TOML-Leser: smol-toml (BSD-3-Clause), im Repo abgelegt.
- **Entscheidung (25.12.2026): Stil Babyparty.** Siebter Stil `babyparty` für Baby-Showers: neutrale Pastellfarben (Creme, Salbei, Mint, Sand, zartes Gelb), damit er auch passt, wenn das Geschlecht nicht verraten wird. Deko: Wäscheleine mit Strampler, Söckchen, Schnuller, Fläschchen und Rassel, dazu Fußabdrücke; keine Ballons, zur Abgrenzung vom Stil Geburtstag. Überschriften in Rubik Doodle Shadow (SIL OFL, aus dem Google-Fonts-Repository), übrige Texte in Nunito.
- **Entscheidung (06.12.2026): Hintergrund und Motiv der Collage.** Beide werden in `photobox.toml` (`[collage]`) mit ihrem Dateinamen auf dem Stick eingetragen (leer = aus), nicht über feste Dateinamen. Das Motiv wird ganz gezeigt (nie beschnitten) und ersetzt eine Kachel; sein Platz ist einstellbar (`motif_position`, Standard oben links). Mit Motiv werden höchstens 3 Fotos gemacht.
- **Entscheidung (06.12.2026): Themenbilder als SVG.** Jeder Stil bringt einen zarten Hintergrund (Farbe und feines Muster) und ein Motiv mit, beide als eigene SVG-Zeichnungen im Repo; gewählt mit dem Sonderwert `"stil"`. Das Motiv hat ein Textfeld für `motif_text` (eigener Text, sonst der Text des Stils). Gerendert wird mit einer vollständigen SVG-Implementierung (librsvg), nicht mit Qt (nur SVG Tiny; unsichtbares Rendern von QML hat sich als unzuverlässig erwiesen). SVG-Dateien vom Stick werden ebenso unterstützt. Dazu ein Vorschauwerkzeug `photobox-collage-preview` für den PC.
- **Entscheidung (28.11.2026): „Abbrechen“ muss 2 s gehalten werden.** Die Pille füllt sich dabei, der Countdown pausiert; ein kurzer Druck zeigt „Zum Abbrechen gedrückt halten“. Auf dem Ergebnis zeigt die „Fertig“-Pille die Zeit bis zur automatischen Rückkehr.
- **Entscheidung (28.11.2026): Stilwahl über `photobox.toml`** (`[ui] style = "disco"`). Die Datei muss auf jedem Rechner und Betriebssystem mit einem einfachen Texteditor bearbeitbar sein. Liegt keine auf dem Stick, schreibt die Box eine kommentierte Vorlage. Eine fehlerhafte Datei schreibt die Box sauber neu: gültige Werte bleiben, der Rest wird Standard, oben steht, was korrigiert wurde; das Original bleibt als `photobox.toml.fehlerhaft`. UTF-8 mit und ohne BOM sowie ANSI werden gelesen.
- **Entscheidung (28.11.2026): Startzustand mit Einschalt-Checkliste.** Nach dem Einschalten zeigt die Box die Checkliste (Drucker einschalten, Papierkassette einsetzen, Objektivdeckel abnehmen); erst Knopf 4 „Los“ startet die Geräteprüfung.
- **Entscheidung (28.11.2026): Anleitungen laufen an der Box automatisch in Schleife.** Die Schritte wechseln von selbst und beginnen am Ende von vorn; kein zusätzlicher Knopf.
- **Entscheidung (28.11.2026): Kamera- und Stick-Anleitungen mit eigenen QML-Zeichnungen** (Kamera mit Deckel, Ein/Aus, USB-Stick). Sie liegen im Repo; nur die Drucker-Abbildungen stammen aus dem Handbuch. Die Abbildungen werden mit PyMuPDF aus den Vektorpfaden des Handbuchs erzeugt, damit bewegte Teile (Klappe, Kassette, Pfeile) als eigene Ebenen animiert werden können wie im ursprünglichen HTML-Artefakt (Entscheidung geändert am 28.11.2026; zuerst war `pdftocairo` gewählt).
- **Entscheidung (28.11.2026): Handbuch-Abbildungen kommen nicht ins Repo.** Ein Skript im Repo extrahiert und bearbeitet die benötigten Abbildungen reproduzierbar aus einer lokalen Kopie des Canon-Handbuchs (PDF). Weder das Handbuch noch die extrahierten Bilder werden committet. Für die Inbetriebnahme reicht eine lokale Kopie des Handbuchs.
- **Entscheidung (28.11.2026): Knopfbelegung.** Der rote Knopf ist nur der Auslöser. Knopf 2 = Drucken, Knopf 3 = Abbrechen, Knopf 4 = Weiter („Fertig“, „Erledigt“). Die Knöpfe sitzen unter dem Monitor, ihre Beschriftung steht am unteren Bildschirmrand direkt darüber. Nach einem behobenen Fehler wird erst geprüft, dann dort weitergemacht, wo der Fehler auftrat; bereits gemachte Fotos eines Durchgangs bleiben erhalten.
- **Entscheidung (28.11.2026): Die Box arbeitet ohne Uhrzeit und Datum.** Sie braucht keinen Zeitgeber, weder Echtzeituhr noch Netzwerkzeit. Keine Funktion darf von der Systemzeit abhängen. Logs nutzen eine Startnummer und die Zeit seit dem Start.
- **Entscheidung (28.11.2026): Fotoablage wie bei einer Digitalkamera** im Ordner `DCIM` auf dem Stick. Alle Bilder liegen fortlaufend nummeriert in *einem* Ordner, ohne neue Ordner pro Einsatz oder Einschalten. Die nächste Nummer ergibt sich aus dem vorhandenen Inhalt des Sticks. Die Ablage hält sich **streng an den Kamera-Standard DCF** (Ordner `DCIM/100xxxxx`, Dateinamen mit 8 Zeichen, Nummern 0001–9999). Ist Nummer 9999 vergeben, legt die Box keinen Folgeordner an, sondern meldet einen Fehler („Stick voll, bitte leeren“). Gespeichert werden **die Collage und die 4 Einzelbilder**, also 5 Dateien pro Durchgang. Das reicht für 1999 Durchgänge, bei etwa 2 Minuten pro Durchgang rund 67 Stunden Dauerbetrieb.
- **Fehler führen den Nutzer zur Lösung.** Kamera- und Druckerfehler werden verständlich angezeigt, mit Anleitung zur Behebung und der Möglichkeit, es danach erneut zu versuchen. Die Anleitung kann ein kurzes Video sein, erstellt aus dem Handbuch (Beispiel: `tintenkassette_einsetzen.mp4`, H.264, 1280 × 962, 18 s).
- **Schlank statt Featurefülle.** Funktionen, die am Einsatzort nicht nutzbar sind (kein Internet), oder die Bedienung verkomplizieren, gehören nicht hinein.

## Was stört

Trage hier Probleme aus dem Betrieb ein, je Zeile eins. Wichtigkeit: hoch, mittel oder niedrig.

| Problem | Wann tritt es auf? | Wichtigkeit |
| --- | --- | --- |
| Druckerfehler werden nicht in der UI behandelt -> Am besten mit visuellen Guides zur Fehlerbehebung (Infos zu der Lösung stelle ich dir) | Papier fehlt, Papierkassette nicht richtig eingesetzt, Tintenkassette leer, usw. | Sehr hoch |
| Scheitert der einmalige Autofokus beim Scharfschalten, bricht die Box mit einem Fehler ab, ohne Hinweis auf die Ursache | Beim Start über den Button auf der ersten Ansicht, z. B. wenn der Objektivdeckel noch aufgesetzt ist | Hoch |

## Wünsche

Trage hier neue Funktionen oder Änderungen ein, die du dir wünschst. Muss: ohne das lohnt sich der Umbau nicht. Kann: schön, aber verzichtbar.

| Wunsch | Warum? | Muss / Kann |
| --- | --- | --- |
| Nach dem Start eine kurze Anleitung anzeigen und nur einen Button um die Box scharf zu schalten | Aktuell gibt es zu viele Optionen, und man muss wissen dass dabei der Autofokus ausgelöst wird (sonst Fehler) | Muss |
| Alle Einstellungen werden nur über den USB Stick abgewickelt | SD-Karte ist Read-Only (das hat sich bewährt), aber es sollen ggf. Änderungen möglich sein | Kann |
| Hinzufügen eines Hintergrunds für die Fotos, bzw. Ersetzen eines der vier Fotos mit einem vorgegebenen Motiv | Personalisierung für Veranstaltungen | Kann |
| Animierte Anleitungen nach dem Handbuch: Tintenkassette einsetzen (inkl. Verriegelung entfernen), Papierkassette befüllen und einsetzen, Einschalt-Checkliste (Papierkassette eingesetzt, Drucker eingeschaltet) | Bediener sollen Fehler selbst beheben und die Box selbst vorbereiten können | offen |
| Anleitungen modular aufbauen und auf dem PC als Vorschau ansehen | Anleitungen gemeinsam optimieren, ohne jedes Mal an die Box zu müssen | offen |

## Rahmenbedingungen

Diese Angaben bestimmen, wie groß der Umbau ausfallen darf.

- Wie oft und wofür ist die Photobox im Einsatz?\
Mehrmals im Jahr, bei Hochzeiten und Feiern, vor allem ausgeliehen
- Wann ist der nächste Einsatz, bis zu dem sie sicher laufen muss?\
Unbekannt
- Darf Hardware ersetzt oder ergänzt werden, etwa ein neuer Pi, eine zweite SD-Karte, eine Echtzeituhr oder eine andere Kamera?\
Vielleicht RTC
- Gibt es am Einsatzort WLAN oder Internet?\
Nein
- Wer bedient die Box außer dir, etwa Gäste allein oder Gäste mit Betreuung?\
Ausleiher, Gäste, etc.

## Bereits bekannte Schwächen

Diese Punkte sind bei der Bestandsaufnahme aufgefallen. Hake ab, was du ebenfalls angehen willst.

- [ ] Falsches Datum nach jedem Neustart: Ohne Hardware-Uhr und wegen des Overlays startet der Pi am 01.08.2020, die Bilder landen im Ordner 2020-08-01.
- [ ] Logs gehen beim Neustart verloren, weil sie im RAM-Overlay liegen. Fehler lassen sich im Nachhinein nicht untersuchen.
- [ ] Unbekannte Ereignisse werden in StateMachine.py stillschweigend ignoriert. Das verdeckt eine frühere Absturzursache.
- [ ] Unklar, welche Pinbelegung gilt: photobooth.cfg oder photobooth.cfg.working. Muss am Gerät geprüft werden.
- [ ] Weißabgleich ist im Code fest auf Tungsten eingestellt statt über die Konfiguration.
- [ ] Veraltetes System, Python 3.5 und PyQt5 ohne Updates. Neue Bibliotheken lassen sich kaum noch installieren.
- [ ] Altlasten auf der SD-Karte: gPhotoBooth, chdkptp, ENV2, das alte Verzeichnis \~/photobooth mit kaputten Rechten und ungesicherte Fotos von 2018/2019.
