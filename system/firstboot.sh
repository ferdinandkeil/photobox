#!/bin/bash
# Photobox installation at the first start of a card prepared on a PC (tools/prepare_card.py).
# Started once by cloud-init (runcmd in /boot/firmware/user-data) as root. Copies the software
# from the boot partition to /home/pi/photobox, waits for the network, runs install.sh with
# the user guides from the card and restarts. The log lies on the boot partition, so it can be
# read on the PC: photobox-installation.log. Messages are German: read by the operator.
set -uo pipefail

BOOT=/boot/firmware
SRC=$BOOT/photobox
DEST=/home/pi/photobox
LOG=$BOOT/photobox-installation.log

exec > >(tee -a "$LOG") 2>&1
echo "=== Photobox-Installation beim ersten Start ($(date))"

# the network is needed for the packages (cable or WLAN set in Raspberry Pi Imager)
for i in $(seq 1 60); do
    if getent hosts archive.raspberrypi.com >/dev/null && getent hosts deb.debian.org >/dev/null; then
        break
    fi
    [ "$i" -eq 60 ] && { echo "FEHLER: kein Netz nach 5 Minuten, Installation abgebrochen"; exit 1; }
    sleep 5
done
echo "Netz ok"

rm -rf "$DEST"
cp -r "$SRC" "$DEST"
chown -R pi:pi "$DEST"
chmod +x "$DEST"/system/*.sh "$DEST"/system/kiosk/* "$DEST"/system/photobox-printer-helper "$DEST"/tools/*.py

if "$DEST/system/install.sh" --handbuecher "$DEST/handbuecher"; then
    echo "=== Installation fertig, Neustart"
    rm -rf "$SRC"  # the copy on the boot partition is no longer needed
    sync
    reboot
else
    echo "FEHLER: install.sh ist fehlgeschlagen (siehe oben). Die Karte bleibt ohne Photobox-Kiosk."
    exit 1
fi
