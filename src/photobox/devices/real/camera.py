"""Canon EOS camera via libgphoto2 (python3-gphoto2).

One worker thread owns the camera exclusively. Commands arrive through a queue; between
commands the thread fetches live view frames. Findings of the device test (docs/praxistest.md):

- The EOS 1000D focuses on release only when live view is switched off (`viewfinder=0`)
  before `capture`; `autofocusdrive` has no effect. Sequence per photo:
  viewfinder off → capture → download → viewfinder on.
- A process dying during live view can leave the camera hung until it is power-cycled,
  so the session is always closed, also on errors.
- The CameraFile object must be kept alive while its data is read.
- libgphoto2 also reports mounted volumes with a DCIM folder as "Mass Storage Camera"
  (port "disk:…") – including our own USB stick. The camera is therefore selected
  explicitly by its USB port instead of taking the first camera found.
"""

from __future__ import annotations

import logging
import queue
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass

from photobox.core.config import CameraConfig
from photobox.core.events import CaptureDone, DeviceFailed, DeviceReady
from photobox.core.imagecheck import analyse, looks_covered
from photobox.core.ports import Camera, EventSink, PreviewSource

log = logging.getLogger(__name__)

# libgphoto2 error codes (gphoto2/gphoto2-result.h, gphoto2-port-result.h)
GP_ERROR = -1  # generic; on capture: camera refused to release (e.g. no focus)
GP_ERROR_IO = -7
GP_ERROR_TIMEOUT = -10
GP_ERROR_IO_USB_FIND = -52
GP_ERROR_IO_USB_CLAIM = -53
GP_ERROR_MODEL_NOT_FOUND = -105

_NOT_FOUND = {GP_ERROR_IO_USB_FIND, GP_ERROR_MODEL_NOT_FOUND}
_HUNG = {GP_ERROR_TIMEOUT, GP_ERROR_IO, GP_ERROR_IO_USB_CLAIM}

PREVIEW_ERROR_LIMIT = 5  # consecutive failed preview frames before the camera counts as hung
# After live view is switched on, the 1000D needs ~1.3 s before usable frames arrive
VIEW_CHECK_SECONDS = 3.0


@dataclass(frozen=True)
class _Cmd:
    kind: str  # "check", "capture", "close"
    index: int = 0


class GPhotoCamera(Camera, PreviewSource):
    def __init__(self, sink: EventSink, config: CameraConfig, gp=None):
        if gp is None:
            import gphoto2 as gp  # system package on the Pi; injected in tests
        self._gp = gp
        self._sink = sink
        self._cfg = config
        self._commands: queue.Queue[_Cmd] = queue.Queue()
        self._lock = threading.Lock()
        self._frame: bytes | None = None
        self._listener: Callable[[], None] | None = None
        self._cam = None  # gphoto2 Camera, only touched by the worker thread
        self._preview_errors = 0
        self._thread = threading.Thread(target=self._run, name="camera", daemon=True)
        self._thread.start()

    # ---- Camera port (called from the main thread) ----------------------------------------

    def check(self) -> None:
        self._commands.put(_Cmd("check"))

    def capture(self, index: int) -> None:
        self._commands.put(_Cmd("capture", index))

    def close(self) -> None:
        self._commands.put(_Cmd("close"))
        self._thread.join(timeout=10)
        if self._thread.is_alive():
            log.error("camera thread did not stop")

    # ---- PreviewSource --------------------------------------------------------------------

    def latest_frame(self) -> bytes | None:
        with self._lock:
            return self._frame

    def set_frame_listener(self, listener: Callable[[], None] | None) -> None:
        self._listener = listener

    # ---- worker thread --------------------------------------------------------------------

    def _run(self) -> None:
        try:
            while True:
                try:
                    # Block while disconnected; poll between preview frames while connected
                    cmd = self._commands.get(timeout=None if self._cam is None else 0)
                except queue.Empty:
                    self._fetch_preview()
                    continue
                if cmd.kind == "close":
                    return
                if cmd.kind == "check":
                    self._do_check()
                elif cmd.kind == "capture":
                    self._do_capture(cmd.index)
        except Exception:
            log.exception("camera thread crashed")
            self._sink(DeviceFailed("camera", "camera.hung", "camera thread crashed"))
        finally:
            self._disconnect()

    def _do_check(self) -> None:
        if self._cam is None:
            try:
                self._connect()
            except self._gp.GPhoto2Error as exc:
                self._disconnect()
                self._fail(exc, "connect")
                return
        # The camera must respond and its view must not be covered (lens cap)
        try:
            stats = self._check_view()
        except self._gp.GPhoto2Error as exc:
            self._disconnect()
            self._fail(exc, "check")
            return
        if stats is not None and looks_covered(stats):
            self._sink(DeviceFailed("camera", "camera.lens_cap",
                                    f"check: mean {stats.mean:.1f}, contrast {stats.stddev:.1f}"))
            return
        self._sink(DeviceReady("camera"))

    def _check_view(self):
        """Read preview frames until one looks uncovered or the time is up; stats of the last."""
        deadline = time.monotonic() + VIEW_CHECK_SECONDS
        stats = None
        while True:
            self._read_preview()
            stats = analyse(self.latest_frame())
            if not looks_covered(stats) or time.monotonic() >= deadline:
                return stats

    def _connect(self) -> None:
        cam = self._gp.Camera()
        name, port = self._find_usb_camera()
        abilities = self._gp.CameraAbilitiesList()
        abilities.load()
        cam.set_abilities(abilities[abilities.lookup_model(name)])
        ports = self._gp.PortInfoList()
        ports.load()
        cam.set_port_info(ports[ports.lookup_path(port)])
        cam.init()
        log.info("camera %s on %s", name, port)
        self._cam = cam
        self._preview_errors = 0
        summary = self._settings({
            "capturetarget": "Internal RAM",
            "imageformat": self._cfg.imageformat,
            "imageformatsd": self._cfg.imageformat,
            "whitebalance": self._cfg.whitebalance,
            "focusmode": self._cfg.focusmode,
        })
        log.info("camera connected, settings: %s", summary)
        self._set("viewfinder", 1)

    def _find_usb_camera(self) -> tuple[str, str]:
        """First camera on a USB port; mass storage volumes ("disk:") are ignored."""
        for name, port in self._gp.Camera.autodetect():
            if port.startswith("usb:"):
                return name, port
        raise self._gp.GPhoto2Error(GP_ERROR_MODEL_NOT_FOUND)

    def _settings(self, values: dict[str, str]) -> str:
        """Apply settings that exist on this camera; unknown names are logged and skipped."""
        config = self._cam.get_config()
        applied = []
        for name, value in values.items():
            try:
                config.get_child_by_name(name).set_value(value)
                applied.append(f"{name}={value}")
            except self._gp.GPhoto2Error as exc:
                log.warning("camera setting %s=%s not applied: %s", name, value, exc)
        self._cam.set_config(config)
        return ", ".join(applied)

    def _set(self, name: str, value) -> None:
        config = self._cam.get_config()
        config.get_child_by_name(name).set_value(value)
        self._cam.set_config(config)

    def _do_capture(self, index: int) -> None:
        if self._cam is None:
            self._sink(DeviceFailed("camera", "camera.not_found", "capture without connection"))
            return
        frame = self.latest_frame()
        if frame is not None:
            stats = analyse(frame)
            log.info("preview before capture %d: mean %.1f, contrast %.1f, sharpness %.1f",
                     index, stats.mean, stats.stddev, stats.sharpness)
            if looks_covered(stats):
                self._sink(DeviceFailed("camera", "camera.lens_cap",
                                        f"preview mean {stats.mean:.1f}, contrast {stats.stddev:.1f}"))
                return
        t0 = time.monotonic()
        try:
            self._set("viewfinder", 0)  # mirror down: the camera focuses on release
            path = self._cam.capture(self._gp.GP_CAPTURE_IMAGE)
            camera_file = self._cam.file_get(path.folder, path.name, self._gp.GP_FILE_TYPE_NORMAL)
            data = bytes(camera_file.get_data_and_size())
            self._cam.file_delete(path.folder, path.name)
        except self._gp.GPhoto2Error as exc:
            self._restart_preview()
            if exc.code == GP_ERROR:
                self._sink(DeviceFailed("camera", "camera.capture_failed",
                                        f"camera refused to release: {exc}"))
            else:
                self._disconnect()
                self._fail(exc, "capture")
            return
        log.info("capture %d: %.1f MB in %.2f s", index, len(data) / 1e6, time.monotonic() - t0)
        self._restart_preview()
        self._sink(CaptureDone(index, data))

    def _restart_preview(self) -> None:
        if self._cam is None:
            return
        try:
            self._set("viewfinder", 1)
        except self._gp.GPhoto2Error as exc:
            log.warning("could not restart live view: %s", exc)

    def _fetch_preview(self) -> None:
        try:
            self._read_preview()
            self._preview_errors = 0
        except self._gp.GPhoto2Error as exc:
            self._preview_errors += 1
            log.warning("preview frame failed (%d): %s", self._preview_errors, exc)
            if self._preview_errors >= PREVIEW_ERROR_LIMIT:
                self._disconnect()
                self._fail(exc, "preview")

    def _read_preview(self) -> None:
        camera_file = self._cam.capture_preview()  # keep the object alive while reading
        data = bytes(camera_file.get_data_and_size())
        with self._lock:
            self._frame = data
        if self._listener:
            self._listener()

    def _fail(self, exc, during: str) -> None:
        code = getattr(exc, "code", None)
        error_id = "camera.not_found" if code in _NOT_FOUND else "camera.hung"
        self._sink(DeviceFailed("camera", error_id, f"{during}: {exc}"))

    def _disconnect(self) -> None:
        cam, self._cam = self._cam, None
        if cam is None:
            return
        try:
            config = cam.get_config()
            config.get_child_by_name("viewfinder").set_value(0)
            cam.set_config(config)
        except Exception:  # best effort: the camera may already be gone
            pass
        try:
            cam.exit()
        except Exception as exc:
            log.warning("camera exit failed: %s", exc)
        with self._lock:
            self._frame = None
