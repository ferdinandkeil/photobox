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

## Bedienung für Betreuer

- **Zum Desktop:** Tastatur anstecken, **Esc 3 Sekunden halten** (ein Balken läuft ab). Die
  Photobox beendet sich sauber und der Desktop startet. Zurück: Neustart oder Symbol
  „Photobox starten“ auf dem Desktop
- **Einstellungen:** `photobox.toml` auf dem Stick (die Box legt beim ersten Start eine
  kommentierte Vorlage an), z. B. Stil und Countdown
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
