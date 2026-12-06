#!/bin/bash
# Photobox installation on Raspberry Pi OS 13 (trixie, 64-bit, desktop), user "pi".
# Run from a checkout of the repository; can be run again at any time (updates):
#
#   sudo system/install.sh                    # complete installation, read-only root at the end
#   sudo system/install.sh --ohne-schreibschutz   # e.g. while developing
#   sudo system/install.sh --handbuecher DIR      # user guides in DIR instead of on the stick
#
# The guide illustrations are made from the Canon user guides if they lie on the USB stick
# (SELPHY_CP1300_Printer_User_Guide_DE.pdf, CUG_EOS1000D_DE_Flat.pdf); otherwise the guides
# show placeholders. Messages are German: they are read by the operator.
set -euo pipefail

REPO="$(cd "$(dirname "$0")/.." && pwd)"
USER_NAME=pi
USER_HOME=/home/$USER_NAME
BOOT=/boot/firmware
READONLY=1
GUIDE_DIR=""  # where the user guides lie, besides the USB stick (/media)
while [ $# -gt 0 ]; do
    case $1 in
        --ohne-schreibschutz) READONLY=0 ;;
        --handbuecher) GUIDE_DIR=${2:-}; shift ;;
        *) echo "Unbekannte Option: $1" >&2; exit 2 ;;
    esac
    shift
done

step() { echo; echo "==> $*"; }
fail() { echo "FEHLER: $*" >&2; exit 1; }

[ "$(id -u)" -eq 0 ] || fail "bitte mit sudo starten"
id "$USER_NAME" >/dev/null 2>&1 || fail "Benutzer $USER_NAME fehlt"
grep -q 'VERSION_CODENAME=trixie' /etc/os-release || fail "erwartet Raspberry Pi OS 13 (trixie)"
if grep -q ' / overlay' /proc/mounts || grep -q 'overlayroot' /proc/mounts; then
    fail "Schreibschutz ist aktiv. Erst ausschalten: sudo raspi-config nonint do_overlayfs 1, neu starten, dann install.sh erneut starten"
fi

# /boot/firmware may be mounted read-only (raspi-config does that with the overlay)
boot_rw() { mount -o remount,rw "$BOOT"; }

ensure_line() {  # ensure_line <file> <line>: append the line if it is missing
    grep -qxF "$2" "$1" || echo "$2" >> "$1"
}

step "Pakete installieren"
apt-get update
apt-get install -y --no-install-recommends \
    python3-pyqt5 python3-pyqt5.qtquick qml-module-qtquick2 qml-module-qtquick-window2 \
    python3-gphoto2 python3-cups python3-gpiozero python3-lgpio python3-pil python3-fitz \
    python3-gi python3-gi-cairo python3-cairo gir1.2-rsvg-2.0 \
    cups printer-driver-gutenprint ipp-usb udisks2 plymouth plymouth-themes kanshi git

step "Programm einrichten ($REPO)"
install -m 0755 "$REPO/system/kiosk/photobox-session" /usr/local/bin/photobox-session
sed -i "s|^REPO=.*|REPO=$REPO  # set by install.sh|" /usr/local/bin/photobox-session
cat > /usr/local/bin/photobox <<EOF
#!/bin/sh
# Photobox (installed by system/install.sh from $REPO)
PYTHONPATH="$REPO/src" exec python3 -m photobox "\$@"
EOF
chmod 0755 /usr/local/bin/photobox

step "Drucker: Hilfsskript, sudo-Regel, ipp-usb-Sperre"
install -m 0755 "$REPO/system/photobox-printer-helper" /usr/local/sbin/photobox-printer-helper
install -m 0440 "$REPO/system/sudoers/photobox" /etc/sudoers.d/photobox
visudo -cf /etc/sudoers.d/photobox >/dev/null || fail "sudo-Regel fehlerhaft"
# Raspberry Pi OS grants pi unrestricted sudo without password (010_pi-nopasswd, or on trixie
# 90-cloud-init-users written by the Imager); that would make the narrow rule above
# pointless. Maintenance with sudo needs the password of pi from then on, so pi must have one.
for f in /etc/sudoers.d/*; do
    [ "$f" = /etc/sudoers.d/photobox ] && continue
    grep -qE "^[[:space:]]*${USER_NAME}[[:space:]].*NOPASSWD:[[:space:]]*ALL" "$f" 2>/dev/null || continue
    passwd -S "$USER_NAME" | awk '{exit $2 == "P" ? 0 : 1}' \
        || fail "$USER_NAME hat kein Passwort: erst mit 'sudo passwd $USER_NAME' eines setzen"
    sed -i "/^[[:space:]]*${USER_NAME}[[:space:]].*NOPASSWD:[[:space:]]*ALL/d" "$f"
    visudo -cf "$f" >/dev/null || fail "$f nach dem Ändern fehlerhaft"
    echo "Hinweis: sudo verlangt für $USER_NAME ab jetzt das Passwort (Regel aus $f entfernt)."
done
install -d /etc/ipp-usb/quirks
install -m 0644 "$REPO/system/ipp-usb/photobox.conf" /etc/ipp-usb/quirks/photobox.conf
systemctl restart ipp-usb 2>/dev/null || true
systemctl enable --now cups

step "USB-Stick: Polkit-Regel zum Einhängen ohne Desktop"
install -m 0644 "$REPO/system/polkit/50-photobox-udisks.rules" /etc/polkit-1/rules.d/50-photobox-udisks.rules

step "Blitz: Hardware-PWM (config.txt)"
boot_rw
ensure_line "$BOOT/config.txt" "dtoverlay=pwm,pin=18,func=2"
ensure_line "$BOOT/config.txt" "disable_splash=1"

step "Kiosk: eigene Sitzung, labwc startet nur die Photobox"
raspi-config nonint do_boot_behaviour B4  # automatic login of pi into a graphical session
raspi-config nonint do_blanking 1  # no screen blanking
# configuration of the kiosk session: the desktop's labwc settings (keyboard layout, ...)
# with the photobox as the only autostart
install -d /etc/photobox/labwc
for f in rc.xml environment menu.xml; do
    [ -f "/etc/xdg/labwc/$f" ] && install -m 0644 "/etc/xdg/labwc/$f" /etc/photobox/labwc/
done
install -m 0644 "$REPO/system/kiosk/labwc-autostart" /etc/photobox/labwc/autostart
install -m 0755 "$REPO/system/kiosk/photobox-kiosk" /usr/local/bin/photobox-kiosk
install -m 0644 "$REPO/system/kiosk/photobox-session.desktop" /usr/share/wayland-sessions/photobox.desktop
sed -i 's/^autologin-session=.*/autologin-session=photobox/' /etc/lightdm/lightdm.conf
grep -q '^autologin-session=photobox' /etc/lightdm/lightdm.conf || fail "Anmeldung (lightdm.conf) nicht umgestellt"
# earlier versions used the user's labwc autostart
rm -f "$USER_HOME/.config/labwc/autostart"
install -d -o "$USER_NAME" -g "$USER_NAME" "$USER_HOME/Desktop"
install -m 0644 -o "$USER_NAME" -g "$USER_NAME" "$REPO/system/kiosk/photobox.desktop" \
    "$USER_HOME/Desktop/photobox.desktop"
# open the desktop symbol without the question "seems to be an executable ..."
LIBFM="$USER_HOME/.config/libfm/libfm.conf"
install -d -o "$USER_NAME" -g "$USER_NAME" "$(dirname "$LIBFM")"
[ -f "$LIBFM" ] || printf '[config]\n' > "$LIBFM"
grep -q '^\[config\]' "$LIBFM" || printf '[config]\n' >> "$LIBFM"
if grep -q '^quick_exec=' "$LIBFM"; then
    sed -i 's/^quick_exec=.*/quick_exec=1/' "$LIBFM"
else
    sed -i '/^\[config\]/a quick_exec=1' "$LIBFM"
fi
chown "$USER_NAME:$USER_NAME" "$LIBFM"

step "Startbild (Plymouth)"
THEME=/usr/share/plymouth/themes/photobox
install -d "$THEME"
install -m 0644 "$REPO/system/plymouth/photobox.plymouth" "$REPO/system/plymouth/photobox.script" "$THEME/"
python3 "$REPO/tools/make_splash.py" "$THEME"
CMDLINE="$BOOT/cmdline.txt"
for opt in quiet splash plymouth.ignore-serial-consoles logo.nologo vt.global_cursor_default=0; do
    grep -qw -- "$opt" "$CMDLINE" || sed -i "1 s|\$| $opt|" "$CMDLINE"
done
plymouth-set-default-theme photobox
update-initramfs -u

step "Anleitungen: Abbildungen aus den Canon-Handbüchern"
# shellcheck disable=SC2086  # GUIDE_DIR may be empty
PRINTER_PDF=$(find $GUIDE_DIR /media -maxdepth 3 -name 'SELPHY_CP1300_Printer_User_Guide_DE.pdf' 2>/dev/null | head -n 1 || true)
# shellcheck disable=SC2086
CAMERA_PDF=$(find $GUIDE_DIR /media -maxdepth 3 -name 'CUG_EOS1000D_DE_Flat.pdf' 2>/dev/null | head -n 1 || true)
if [ -n "$PRINTER_PDF" ]; then
    args=("$PRINTER_PDF")
    [ -n "$CAMERA_PDF" ] && args+=(--camera "$CAMERA_PDF")
    sudo -u "$USER_NAME" python3 "$REPO/tools/extract_guide_images.py" "${args[@]}"
    [ -n "$CAMERA_PDF" ] || echo "Hinweis: Kamera-Handbuch nicht gefunden, Kamera-Anleitungen mit Platzhaltern."
else
    echo "Hinweis: Handbücher nicht auf dem Stick gefunden, Anleitungen zeigen Platzhalter."
    echo "         Später nachholen: PDFs auf den Stick legen und install.sh erneut starten."
fi
chown -R "$USER_NAME:$USER_NAME" "$REPO/assets" 2>/dev/null || true

if [ "$READONLY" -eq 1 ]; then
    step "Schreibschutz einschalten (dauert einige Minuten)"
    raspi-config nonint do_overlayfs 0
    echo "Fertig. Nach dem Neustart läuft die Photobox mit schreibgeschütztem System."
else
    echo
    echo "Fertig (ohne Schreibschutz)."
fi
echo "Jetzt neu starten: sudo reboot"
