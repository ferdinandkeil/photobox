"""USB stick as photo storage.

The stick is found via `lsblk` (a partition, or a whole disk, on a USB disk with a FAT/exFAT
file system). If it is not mounted (e.g. in the kiosk session without a desktop that would
automount it), it is mounted with `udisksctl`. Work runs on one worker thread so that slow
USB operations never block the user interface.
"""

from __future__ import annotations

import json
import logging
import os
import queue
import subprocess
import threading
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from photobox.core import dcf
from photobox.core.events import DeviceFailed, DeviceReady, Progress, SaveDone
from photobox.core.ports import EventSink, Storage

log = logging.getLogger(__name__)

FILESYSTEMS = {"vfat", "exfat"}
COMMAND_TIMEOUT = 20  # seconds

Runner = Callable[[list[str]], str]  # runs a command, returns stdout, raises on failure


def run_command(args: list[str]) -> str:
    result = subprocess.run(args, capture_output=True, text=True, timeout=COMMAND_TIMEOUT,
                            check=True)
    return result.stdout


@dataclass(frozen=True)
class Volume:
    device: str
    label: str
    mountpoint: str | None


def find_volume(lsblk_json: str) -> Volume | None:
    """First FAT/exFAT volume on a USB disk; partitions take precedence over whole disks."""
    devices = json.loads(lsblk_json).get("blockdevices", [])
    usb_disks = {d["path"] for d in devices if d.get("type") == "disk" and d.get("tran") == "usb"}
    candidates = [d for d in devices if d.get("fstype") in FILESYSTEMS and (
        (d.get("type") == "part" and d.get("pkname") and f"/dev/{d['pkname']}" in usb_disks)
        or (d.get("type") == "disk" and d["path"] in usb_disks))]
    candidates.sort(key=lambda d: d.get("type") != "part")
    if not candidates:
        return None
    d = candidates[0]
    return Volume(d["path"], d.get("label") or "", d.get("mountpoint"))


class StickStorage(Storage):
    LSBLK = ["lsblk", "-J", "-o", "PATH,PKNAME,TRAN,TYPE,FSTYPE,LABEL,MOUNTPOINT"]

    def __init__(self, sink: EventSink, runner: Runner = run_command):
        self._sink = sink
        self._run = runner
        self._jobs: queue.Queue = queue.Queue()
        self._thread = threading.Thread(target=self._work, name="storage", daemon=True)
        self._thread.start()

    # ---- Storage port ---------------------------------------------------------------------

    def check(self) -> None:
        self._jobs.put(self._do_check)

    def save(self, photos: list[bytes], collage: bytes) -> None:
        self._jobs.put(lambda: self._do_save(photos, collage))

    def config_dir(self) -> Path | None:
        """Mount point of the stick (mounting it if needed), or None. Synchronous."""
        try:
            return self._mount_point()
        except Exception as exc:
            log.warning("stick not available at start: %s", exc)
            return None

    def close(self) -> None:
        self._jobs.put(None)
        self._thread.join(timeout=COMMAND_TIMEOUT + 5)

    # ---- worker ---------------------------------------------------------------------------

    def _work(self) -> None:
        while (job := self._jobs.get()) is not None:
            try:
                job()
            except Exception as exc:  # report every failure as an event
                log.exception("storage job failed")
                self._sink(DeviceFailed("storage", "storage.missing", f"unexpected: {exc}"))

    def _do_check(self) -> None:
        root = self._root_or_fail()
        if root is None:
            return
        if not self._writable(root):
            self._sink(DeviceFailed("storage", "storage.readonly", f"{root} not writable"))
            return
        try:
            dcf.check_room(root)
        except dcf.StorageFull as exc:
            self._sink(DeviceFailed("storage", "storage.full", str(exc)))
            return
        self._sink(DeviceReady("storage"))

    def _do_save(self, photos: list[bytes], collage: bytes) -> None:
        root = self._root_or_fail()
        if root is None:
            return
        try:
            paths = dcf.save_session(root, photos, collage,
                                      progress=lambda done, total: self._sink(Progress(done, total)))
        except dcf.StorageFull as exc:
            self._sink(DeviceFailed("storage", "storage.full", str(exc)))
            return
        except OSError as exc:
            self._sink(DeviceFailed("storage", "storage.readonly", f"write failed: {exc}"))
            return
        log.info("session saved on stick: %s … %s", paths[0].name, paths[-1].name)
        self._sink(SaveDone(int(paths[0].stem[-4:])))

    # ---- helpers --------------------------------------------------------------------------

    def _root_or_fail(self) -> Path | None:
        try:
            root = self._mount_point()
        except (subprocess.SubprocessError, OSError, ValueError) as exc:
            self._sink(DeviceFailed("storage", "storage.missing", f"mount failed: {exc}"))
            return None
        if root is None:
            self._sink(DeviceFailed("storage", "storage.missing", "no USB stick found"))
        return root

    def _mount_point(self) -> Path | None:
        volume = find_volume(self._run(self.LSBLK))
        if volume is None:
            return None
        if volume.mountpoint:
            return Path(volume.mountpoint)
        log.info("mounting %s (%s)", volume.device, volume.label)
        out = self._run(["udisksctl", "mount", "--no-user-interaction", "-b", volume.device])
        # "Mounted /dev/sda1 at /media/pi/PHOTOBOX"
        if " at " not in out:
            raise ValueError(f"unexpected udisksctl output: {out.strip()}")
        return Path(out.strip().rsplit(" at ", 1)[1].rstrip("."))

    @staticmethod
    def _writable(root: Path) -> bool:
        probe = root / ".photobox-write-test"
        try:
            probe.write_bytes(b"ok")
            probe.unlink()
            return True
        except OSError:
            return False
