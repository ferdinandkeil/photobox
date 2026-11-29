#!/usr/bin/env python3
"""Endurance test on the box: complete sessions with all real devices, buttons pressed by
software, fullscreen. Afterwards every new file on the stick is checked (consecutive numbers,
readable JPEG). The photobox itself must not run (GPIO in use).

    PYTHONPATH=src python3 tools/endurance.py --sessions 20 --prints 3
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from PyQt5.QtCore import QCoreApplication
from PyQt5.QtGui import QGuiApplication

from photobox.app import REAL_DEVICES, SimApp
from photobox.core import dcf


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--sessions", type=int, default=20)
    parser.add_argument("--prints", type=int, default=3, help="sessions with a print, spread evenly")
    args = parser.parse_args()
    print_at = {round(i * args.sessions / args.prints) for i in range(args.prints)} if args.prints else set()

    app = QGuiApplication(sys.argv[:1])
    box = SimApp(Path("/tmp/photobox-endurance"), parent=app, real=frozenset(REAL_DEVICES))
    box.window.setProperty("simulation", False)
    box.window.showFullScreen()
    bridge, errors, durations = box.bridge, [], []

    def pump(seconds: float) -> None:
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            QCoreApplication.processEvents()
            time.sleep(0.01)

    def wait(states: set[str], timeout: float) -> str:
        end = time.monotonic() + timeout
        while bridge.state not in states and time.monotonic() < end:
            if bridge.state == "error" and "error" not in states:
                return "error"
            pump(0.05)
        return bridge.state

    box.start()
    pump(1)
    bridge.pressButton(4)  # "Los" after the checklist
    bridge.releaseButton(4)
    if wait({"ready"}, 60) != "ready":
        print(f"not ready: {bridge.state} {bridge.errorTitle}")
        return 1
    root = box.storage.config_dir()
    folder = dcf.folder(root)
    first_number = dcf.highest_number(folder) + 1 if folder.is_dir() else 1

    for n in range(args.sessions):
        started = time.monotonic()
        bridge.pressButton(1)
        bridge.releaseButton(1)
        state = wait({"result"}, 120)
        if state != "result":
            errors.append(f"session {n + 1}: {state} {bridge.errorTitle}")
            print(errors[-1], flush=True)
            break
        printing = n in print_at
        bridge.pressButton(2 if printing else 4)
        bridge.releaseButton(2 if printing else 4)
        state = wait({"ready"}, 180)
        if state != "ready":
            errors.append(f"session {n + 1}: {state} {bridge.errorTitle}")
            print(errors[-1], flush=True)
            break
        durations.append(time.monotonic() - started)
        print(f"session {n + 1}/{args.sessions}{' with print' if printing else ''}: "
              f"{durations[-1]:.1f} s", flush=True)
        pump(1)

    pump(2)
    box.close()

    # every file of the test on the stick: consecutive, complete JPEGs
    from PIL import Image
    expected = [folder / dcf.file_name(first_number + i) for i in range(len(durations) * dcf.FILES_PER_SESSION)]
    broken = []
    for path in expected:
        try:
            with Image.open(path) as img:
                img.verify()
        except Exception as exc:  # missing or damaged
            broken.append(f"{path.name}: {exc}")
    print(f"\n{len(durations)} sessions, {len(expected)} files, broken/missing: {len(broken)}")
    for line in broken[:10]:
        print("  " + line)
    if durations:
        print(f"duration per session: {min(durations):.1f} – {max(durations):.1f} s")
    for e in errors:
        print("ERROR " + e)
    return 0 if not errors and not broken else 1


if __name__ == "__main__":
    sys.exit(main())
