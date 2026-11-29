#!/usr/bin/env python3
"""Prepare a freshly written Raspberry Pi OS card on a PC for the photobox installation.

The card must have been written with Raspberry Pi Imager (Raspberry Pi OS 13 with desktop,
64-bit; user pi with a password; network: cable or WLAN). Insert it again and pass the boot
partition ("bootfs") as it appears on the PC (Windows: e.g. E:\\, macOS: /Volumes/bootfs,
Linux: e.g. /media/$USER/bootfs):

    python3 tools/prepare_card.py /media/$USER/bootfs \\
        --printer-pdf SELPHY_CP1300_Printer_User_Guide_DE.pdf --camera-pdf CUG_EOS1000D_DE_Flat.pdf

The software (and the user guides, if given) is copied to the boot partition, and cloud-init
is told to run system/firstboot.sh once at the first start: the Pi installs itself (it needs
the network for the packages) and restarts as a photobox. Only Python 3 is needed on the PC.
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PARTS = ["src", "system", "tools", "docs", "pyproject.toml", "README.md", "LICENSE",
         "ARCHITECTURE.md", "IMPLEMENTATION_PLAN.md"]
IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc", "*.egg-info")
RUNCMD = "  - [bash, /boot/firmware/photobox/system/firstboot.sh]"
MARK = "# photobox: installation at the first start (tools/prepare_card.py)"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("bootfs", type=Path, help="boot partition of the card")
    parser.add_argument("--printer-pdf", type=Path, help="SELPHY CP1300 user guide (German)")
    parser.add_argument("--camera-pdf", type=Path, help="EOS 1000D user guide (German)")
    args = parser.parse_args(argv)

    boot = args.bootfs
    user_data = boot / "user-data"
    if not (boot / "config.txt").is_file() or not user_data.is_file():
        print(f"{boot} ist keine Boot-Partition einer mit dem Imager geschriebenen Karte "
              "(config.txt oder user-data fehlt).", file=sys.stderr)
        return 1
    text = user_data.read_text(encoding="utf-8")
    if "lock_passwd: false" not in text:
        print("Achtung: Für pi scheint im Imager kein Passwort gesetzt. Die Installation braucht "
              "eines (sudo verlangt danach das Passwort).", file=sys.stderr)
        return 1

    target = boot / "photobox"
    if target.exists():
        shutil.rmtree(target)
    target.mkdir()
    for part in PARTS:
        src = REPO / part
        if src.is_dir():
            shutil.copytree(src, target / part, ignore=IGNORE)
        elif src.is_file():
            shutil.copy2(src, target / part)
    guides = target / "handbuecher"
    guides.mkdir()
    # under the names install.sh looks for
    for pdf, name in ((args.printer_pdf, "SELPHY_CP1300_Printer_User_Guide_DE.pdf"),
                      (args.camera_pdf, "CUG_EOS1000D_DE_Flat.pdf")):
        if pdf:
            shutil.copy2(pdf, guides / name)
    print(f"Software kopiert nach {target}")

    if MARK not in text:
        if "\nruncmd:" in "\n" + text:
            # append our command to the existing list
            lines = text.splitlines()
            i = next(n for n, line in enumerate(lines) if line.startswith("runcmd:"))
            lines[i + 1:i + 1] = [MARK, RUNCMD]
            text = "\n".join(lines) + "\n"
        else:
            text = text.rstrip("\n") + f"\n{MARK}\nruncmd:\n{RUNCMD}\n"
        user_data.write_text(text, encoding="utf-8")
        print("Installation beim ersten Start eingetragen (user-data)")
    print("Fertig. Karte auswerfen, in den Pi stecken und starten. Der Pi braucht beim ersten "
          "Start Netz; die Installation dauert etwa 15–20 Minuten, danach startet er neu. "
          "Protokoll: photobox-installation.log auf der Boot-Partition.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
