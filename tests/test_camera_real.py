"""GPhotoCamera against the fake gphoto2 module: sequences and all error paths."""

import time

import pytest

from photobox.core.config import CameraConfig
from photobox.core.events import CaptureDone, DeviceFailed, DeviceReady
from photobox.devices.real.camera import PREVIEW_ERROR_LIMIT, GPhotoCamera

from .fake_gphoto2 import FakeGPhoto2


class Harness:
    def __init__(self):
        self.gp = FakeGPhoto2()
        self.b = self.gp.behaviour
        self.events = []
        self.camera = GPhotoCamera(self.events.append, CameraConfig(), gp=self.gp)

    def wait_events(self, n, timeout=3.0):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            if len(self.events) >= n:
                return self.events
            time.sleep(0.005)
        raise AssertionError(f"expected {n} events, got {self.events}")

    def log_of(self, kind):
        with self.b.lock:
            return [e for e in self.b.log if e[0] == kind]


@pytest.fixture
def h():
    harness = Harness()
    yield harness
    harness.camera.close()


def test_check_connects_and_applies_settings(h):
    h.camera.check()
    assert h.wait_events(1) == [DeviceReady("camera")]
    assert h.b.settings["whitebalance"] == "Tungsten"
    assert h.b.settings["capturetarget"] == "Internal RAM"
    assert h.b.settings["viewfinder"] == 1
    end = time.monotonic() + 2
    while h.camera.latest_frame() is None and time.monotonic() < end:
        time.sleep(0.01)
    assert h.camera.latest_frame() is not None


def test_missing_setting_is_skipped(h):
    h.b.missing_settings.add("imageformatsd")
    h.camera.check()
    assert h.wait_events(1) == [DeviceReady("camera")]


def test_capture_switches_live_view_off_and_on(h):
    h.camera.check()
    h.wait_events(1)
    time.sleep(0.05)  # let a preview frame arrive
    h.camera.capture(0)
    events = h.wait_events(2)
    assert isinstance(events[1], CaptureDone) and events[1].index == 0
    assert h.log_of("capture") == [("capture", 0)]  # viewfinder was off during capture
    assert h.b.settings["viewfinder"] == 1  # and on again afterwards
    assert h.log_of("delete")


def test_camera_not_connected(h):
    h.b.detected = [("Mass Storage Camera", "disk:/media/pi/PHOTOBOX")]  # only the stick
    h.camera.check()
    assert h.wait_events(1) == [DeviceFailed("camera", "camera.not_found",
                                             "connect: [-105] fake error")]


def test_usb_camera_chosen_over_mass_storage(h):
    h.camera.check()
    h.wait_events(1)
    assert h.log_of("init") == [("init", "usb:001,008")]


def test_timeout_on_connect_means_hung(h):
    h.b.init_error = -10
    h.camera.check()
    assert h.wait_events(1)[0].error_id == "camera.hung"


def test_refused_release_keeps_connection(h):
    h.camera.check()
    h.wait_events(1)
    h.b.capture_error = -1
    h.camera.capture(0)
    assert h.wait_events(2)[1].error_id == "camera.capture_failed"
    assert h.b.settings["viewfinder"] == 1
    assert not h.log_of("exit")


def test_timeout_during_capture_disconnects(h):
    h.camera.check()
    h.wait_events(1)
    h.b.capture_error = -10
    h.camera.capture(0)
    assert h.wait_events(2)[1].error_id == "camera.hung"
    assert h.log_of("exit")
    # reconnect after the fix
    h.b.capture_error = None
    h.camera.check()
    assert h.wait_events(3)[2] == DeviceReady("camera")


def test_lens_cap_detected_on_check(h, monkeypatch):
    monkeypatch.setattr("photobox.devices.real.camera.VIEW_CHECK_SECONDS", 0.1)
    h.b.preview_bright = False
    h.camera.check()
    assert h.wait_events(1)[0].error_id == "camera.lens_cap"
    h.b.preview_bright = True  # cap removed: the re-check passes
    h.camera.check()
    assert h.wait_events(2)[1] == DeviceReady("camera")


def test_lens_cap_detected_before_capture(h):
    h.camera.check()
    h.wait_events(1)
    h.b.preview_bright = False
    time.sleep(0.05)
    h.camera.capture(0)
    assert h.wait_events(2)[1].error_id == "camera.lens_cap"
    assert not h.log_of("capture")


def test_repeated_preview_errors_mean_hung(h):
    h.camera.check()
    h.wait_events(1)
    h.b.preview_error = -10
    event = h.wait_events(2)[1]
    assert event.error_id == "camera.hung"
    assert len(h.log_of("exit")) == 1
    assert PREVIEW_ERROR_LIMIT > 1


def test_close_exits_camera(h):
    h.camera.check()
    h.wait_events(1)
    h.camera.close()
    assert h.log_of("exit")
    assert ("set", "viewfinder", 0) in h.b.log
