# Installation

Eine Photobox auf einer frischen SD-Karte einrichten.

## Voraussetzungen

- Raspberry Pi 3 (oder neuer), SD-Karte ab 16 GB
- **Raspberry Pi OS 13 (trixie) mit Desktop, 64-bit**, mit dem Raspberry Pi Imager geschrieben.
  Im Imager: Benutzer `pi` mit Passwort, SSH einschalten, WLAN oder Netzwerkkabel für die
  Installation
- USB-Stick (FAT32 oder exFAT). Für die Anleitungen mit Abbildungen die beiden Canon-Handbücher
  auf den Stick legen (sie kommen aus urheberrechtlichen Gründen nicht ins Repo):
  - `SELPHY_CP1300_Printer_User_Guide_DE.pdf`
  - `CUG_EOS1000D_DE_Flat.pdf`

## Installieren

Am Pi (per SSH oder Tastatur), Stick eingesteckt:

```sh
git clone https://github.com/ferdinandkeil/photobox.git
cd photobox
sudo system/install.sh
sudo reboot
```

`install.sh` richtet ein: Pakete, Drucker-Hilfsskript mit sudo-Regel, `ipp-usb`-Sperre, CUPS,
Polkit-Regel für den Stick, Hardware-PWM für den Blitz, die Kiosk-Sitzung, das Startbild, die
Abbildungen der Anleitungen und als letzten Schritt den Schreibschutz. Das Skript lässt sich
jederzeit erneut starten.

**Achtung:** `install.sh` entfernt die Standardregel, mit der `pi` ohne Passwort alles per
sudo darf (auf trixie in `/etc/sudoers.d/90-cloud-init-users`). Wartung mit sudo braucht danach
das Passwort von `pi`, das im Imager gesetzt wurde.

Nach dem Neustart zeigt die Box das Startbild und dann die Einschalt-Checkliste.

## Alternativ: Karte am PC vorbereiten (ohne SSH)

Die Karte wird am PC fertig vorbereitet; der Pi installiert sich beim ersten Start selbst.
Er braucht dabei Netz (Kabel oder das im Imager eingetragene WLAN), aber keine Tastatur und
kein SSH. Am PC wird nur Python 3 und eine Kopie dieses Repos gebraucht.

1. Karte mit dem Raspberry Pi Imager schreiben (wie oben: Benutzer `pi` **mit Passwort**,
   Netzwerk einstellen)
2. Karte wieder einstecken; die Boot-Partition `bootfs` erscheint als Laufwerk
3. Im Repo:

   ```sh
   python3 tools/prepare_card.py <bootfs> \
       --printer-pdf SELPHY_CP1300_Printer_User_Guide_DE.pdf \
       --camera-pdf CUG_EOS1000D_DE_Flat.pdf
   ```

   `<bootfs>` ist z. B. `E:\` (Windows), `/Volumes/bootfs` (macOS) oder
   `/media/<benutzer>/bootfs` (Linux). Die Handbücher sind optional.
4. Karte auswerfen, in den Pi stecken, Strom an. Die Installation dauert etwa 15–20 Minuten,
   danach startet der Pi neu und zeigt die Photobox.

Das Protokoll der Installation steht in `photobox-installation.log` auf der Boot-Partition und
lässt sich am PC lesen.

## Bedienung für Betreuer

- **Zum Desktop:** Tastatur anstecken, **Esc 3 Sekunden halten** (ein Balken läuft ab). Die
  Photobox beendet sich sauber und der Desktop startet. Zurück: Neustart oder Symbol
  „Photobox starten“ auf dem Desktop
- **Einstellungen:** `photobox.toml` auf dem Stick (die Box legt beim ersten Start eine
  kommentierte Vorlage an), z. B. Stil und Countdown. Am einfachsten im
  [Konfigurator](https://ferdinandkeil.github.io/photobox/) erstellen oder eine vorhandene Datei dort laden
  und ändern: er zeigt alle Einstellungen mit ihren erlaubten Werten, eine Vorschau von Collage
  und Startbildschirm und lädt die fertige Datei herunter
- **Hintergrund und Motiv für die Collage:** Jeder Stil bringt einen passenden Hintergrund und
  ein Motiv mit (Wert `"stil"`); das Motiv trägt einen Text, z. B. Namen und Datum. Eigene
  Bilder (JPG, PNG oder SVG) auf den Stick kopieren und mit dem Dateinamen eintragen:

  ```toml
  [collage]
  background = "stil"              # Hintergrund des Stils, oder z. B. "hintergrund.jpg"
  motif = "stil"                   # Motiv des Stils, oder z. B. "motiv.png"
  motif_position = 1               # 1 oben links, 2 oben rechts, 3 unten links, 4 unten rechts
  motif_text = "Anna & Ben|12.06.2027"   # | beginnt eine neue Zeile; leer: Text des Stils
  ```

  Ausprobieren am PC: `photobox-collage-preview --stick <Ordner mit photobox.toml>` zeigt die
  Collage mit Beispielfotos. In der Seitenleiste lassen sich Stil, Hintergrund und Motiv
  umschalten und der Motivtext eingeben; Änderungen an den Dateien erscheinen sofort.

  Mit Motiv macht die Box 3 Fotos statt 4. Das Motiv wird nie beschnitten; ein Seitenverhältnis
  von etwa 8 : 5 (z. B. 840 × 530 Pixel oder größer) füllt seine Kachel ganz. Der Hintergrund
  wird auf das Blatt (3 : 2, 1872 × 1248 Pixel) zugeschnitten; am Papierrand fallen einige
  Millimeter weg. Ein PNG oder SVG mit transparenten Stellen lässt den Hintergrund durchscheinen. Den Text aus
  `motif_text` zeigen nur SVG-Motive mit Textfeld (siehe `ARCHITECTURE.md`), z. B. die der Stile. Die
  Box liest beide Bilder beim Start; nach einer Änderung also neu starten.
- **Protokolle:** Ordner `photobox-log` auf dem Stick

## Aktualisieren

Der Schreibschutz muss dafür aus sein:

```sh
sudo raspi-config nonint do_overlayfs 1
sudo reboot
cd photobox
git pull
sudo system/install.sh
sudo reboot
```

Für Entwicklung und Tests ohne Schreibschutz: `sudo system/install.sh --ohne-schreibschutz`.
