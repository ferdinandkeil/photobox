import json
import time

import pytest

from photobox.core.events import DeviceFailed, DeviceReady, SaveDone
from photobox.devices.real.storage import StickStorage, find_volume


def lsblk(mountpoint, fstype="vfat", with_stick=True):
    devices = [
        {"path": "/dev/mmcblk0", "pkname": None, "tran": "mmc", "type": "disk", "fstype": None,
         "label": None, "mountpoint": None},
        {"path": "/dev/mmcblk0p1", "pkname": "mmcblk0", "tran": None, "type": "part",
         "fstype": "vfat", "label": "bootfs", "mountpoint": "/boot/firmware"},
    ]
    if with_stick:
        devices += [
            {"path": "/dev/sda", "pkname": None, "tran": "usb", "type": "disk",
             "fstype": "iso9660", "label": "OLD", "mountpoint": None},
            {"path": "/dev/sda1", "pkname": "sda", "tran": None, "type": "part",
             "fstype": fstype, "label": "PHOTOBOX", "mountpoint": mountpoint},
        ]
    return json.dumps({"blockdevices": devices})


def test_find_volume_ignores_sd_card_and_picks_partition():
    volume = find_volume(lsblk("/media/pi/PHOTOBOX"))
    assert volume.device == "/dev/sda1" and volume.mountpoint == "/media/pi/PHOTOBOX"


def test_find_volume_none_without_stick():
    assert find_volume(lsblk(None, with_stick=False)) is None


def test_find_volume_ignores_unsupported_filesystem():
    assert find_volume(lsblk(None, fstype="ext4")) is None


class FakeSystem:
    def __init__(self, mountpoint):
        self.mountpoint = mountpoint
        self.mounted_at = mountpoint
        self.with_stick = True
        self.commands = []

    def __call__(self, args):
        self.commands.append(args[0])
        if args[0] == "lsblk":
            return lsblk(self.mounted_at, with_stick=self.with_stick)
        if args[0] == "udisksctl":
            self.mounted_at = self.mountpoint
            return f"Mounted /dev/sda1 at {self.mountpoint}\n"
        raise AssertionError(args)


@pytest.fixture
def system(tmp_path):
    return FakeSystem(str(tmp_path))


def run(storage_cmd, events, n=1, timeout=3):
    storage_cmd()
    end = time.monotonic() + timeout
    while len(events) < n and time.monotonic() < end:
        time.sleep(0.005)
    return events


def test_check_ready_on_mounted_stick(system):
    events = []
    storage = StickStorage(events.append, system)
    assert run(storage.check, events) == [DeviceReady("storage")]
    assert "udisksctl" not in system.commands
    storage.close()


def test_unmounted_stick_is_mounted(system, tmp_path):
    system.mounted_at = None
    events = []
    storage = StickStorage(events.append, system)
    assert storage.config_dir() == tmp_path
    assert "udisksctl" in system.commands
    storage.close()


def test_missing_stick(system):
    system.with_stick = False
    events = []
    storage = StickStorage(events.append, system)
    assert run(storage.check, events)[0].error_id == "storage.missing"
    assert storage.config_dir() is None
    storage.close()


def test_save_writes_dcf(system, tmp_path):
    events = []
    storage = StickStorage(events.append, system)
    run(lambda: storage.save([b"1", b"2", b"3", b"4"], b"c"), events, n=6)
    assert events[-1] == SaveDone(1) and len(events) == 6  # 5 × Progress, then SaveDone
    assert (tmp_path / "DCIM" / "100PHOTO" / "PBOX0005.JPG").read_bytes() == b"c"
    storage.close()


def test_stick_removed_before_save(system):
    events = []
    storage = StickStorage(events.append, system)
    system.with_stick = False
    run(lambda: storage.save([b"1"], b"c"), events)
    assert isinstance(events[0], DeviceFailed) and events[0].error_id == "storage.missing"
    storage.close()


def test_full_stick(system, tmp_path):
    directory = tmp_path / "DCIM" / "100PHOTO"
    directory.mkdir(parents=True)
    (directory / "PBOX9999.JPG").write_bytes(b"x")
    events = []
    storage = StickStorage(events.append, system)
    assert run(storage.check, events)[0].error_id == "storage.full"
    storage.close()
