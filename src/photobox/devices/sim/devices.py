"""Simulated camera, printer, storage and panel.

Results are delivered after a short delay from a timer thread, like real devices. The
event sink must therefore be thread-safe (the Qt bridge marshals events to the main thread).
With `delay=0` results are delivered synchronously, which the tests use.
"""

from __future__ import annotations

import io
import logging
import math
import os
import threading
import time
from collections.abc import Callable
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from photobox.core import dcf
from photobox.core.events import (CaptureDone, DeviceFailed, DeviceReady, PrintDone, Progress,
                                  SaveDone)
from photobox.core.ports import Camera, EventSink, Panel, PreviewSource, Printer, Storage

from .faults import FaultSwitch

log = logging.getLogger(__name__)


def _later(delay: float, fn: Callable[[], None]) -> None:
    if delay <= 0:
        fn()
        return
    timer = threading.Timer(delay, fn)
    timer.daemon = True
    timer.start()


def _font(size: int):
    try:
        return ImageFont.truetype("DejaVuSans-Bold.ttf", size)
    except OSError:
        return ImageFont.load_default(size)


class SimCamera(Camera, PreviewSource):
    PREVIEW_SIZE = (768, 512)  # like the EOS 1000D live view
    CAPTURE_SIZE = (1944, 1296)  # quarter of the real sensor, enough for the simulation

    def __init__(self, sink: EventSink, faults: FaultSwitch, delay: float = 0.4,
                 preview_fps: float = 15.0):
        self._sink = sink
        self._faults = faults
        self._delay = delay
        self._interval = 1.0 / preview_fps if preview_fps > 0 else 0
        self._lock = threading.Lock()
        self._frame: bytes | None = None
        self._listener: Callable[[], None] | None = None
        self._running = False
        self._thread: threading.Thread | None = None
        self._captures = 0

    # Camera

    def check(self) -> None:
        def done():
            fault = self._faults.first_active("camera")
            if fault in ("camera.not_found", "camera.hung"):
                self._stop_preview()
                self._sink(DeviceFailed("camera", fault, "simulated"))
            elif fault == "camera.lens_cap":
                self._start_preview()
                self._sink(DeviceFailed("camera", fault, "simulated"))
            else:
                self._start_preview()
                self._sink(DeviceReady("camera"))
        _later(self._delay, done)

    def capture(self, index: int) -> None:
        def done():
            fault = self._faults.first_active("camera")
            if fault:
                self._sink(DeviceFailed("camera", fault, f"simulated during capture {index}"))
                return
            self._captures += 1
            self._sink(CaptureDone(index, self._render(self.CAPTURE_SIZE,
                                                       f"Foto {index + 1}", self._captures)))
        _later(self._delay * 2, done)

    def close(self) -> None:
        self._stop_preview()

    # PreviewSource

    def latest_frame(self) -> bytes | None:
        with self._lock:
            return self._frame

    def set_frame_listener(self, listener: Callable[[], None] | None) -> None:
        self._listener = listener

    # internals

    def _start_preview(self) -> None:
        if self._running or self._interval <= 0:
            return
        self._running = True
        self._thread = threading.Thread(target=self._preview_loop, name="sim-preview", daemon=True)
        self._thread.start()

    def _stop_preview(self) -> None:
        self._running = False
        if self._thread and self._thread is not threading.current_thread():
            self._thread.join(timeout=1)
        self._thread = None

    def _preview_loop(self) -> None:
        n = 0
        while self._running:
            frame = self._render(self.PREVIEW_SIZE, "Live", n)
            with self._lock:
                self._frame = frame
            if self._listener:
                self._listener()
            n += 1
            time.sleep(self._interval)

    @staticmethod
    def _render(size: tuple[int, int], label: str, n: int) -> bytes:
        """A synthetic image: moving colour gradient with label and counter."""
        w, h = size
        img = Image.new("RGB", size)
        draw = ImageDraw.Draw(img)
        phase = n * 0.15
        for y in range(0, h, 8):
            t = y / h
            color = (int(127 + 127 * math.sin(phase + t * 3)),
                     int(127 + 127 * math.sin(phase + t * 3 + 2)),
                     int(127 + 127 * math.sin(phase + t * 3 + 4)))
            draw.rectangle([0, y, w, y + 8], fill=color)
        cx = int(w / 2 + w / 4 * math.sin(phase))
        draw.ellipse([cx - h // 6, h // 3, cx + h // 6, 2 * h // 3], fill="white")
        draw.text((w // 20, h // 20), f"{label} #{n}", fill="black", font=_font(h // 10))
        out = io.BytesIO()
        img.save(out, "JPEG", quality=80)
        return out.getvalue()


class SimPrinter(Printer):
    def __init__(self, sink: EventSink, faults: FaultSwitch, out_dir: Path,
                 delay: float = 0.3, print_seconds: float = 4.0):
        self._sink = sink
        self._faults = faults
        self._out_dir = out_dir
        self._delay = delay
        self._print_seconds = print_seconds

    def check(self) -> None:
        def done():
            if self._faults.is_active("printer.not_found"):
                self._sink(DeviceFailed("printer", "printer.not_found", "simulated"))
            else:
                self._sink(DeviceReady("printer"))
        _later(self._delay, done)

    def print_image(self, image: bytes) -> None:
        def done():
            fault = self._faults.first_active("printer")
            if fault:
                self._sink(DeviceFailed("printer", fault, "simulated"))
                return
            self._out_dir.mkdir(parents=True, exist_ok=True)
            n = len(list(self._out_dir.glob("print-*.jpg"))) + 1
            path = self._out_dir / f"print-{n:04d}.jpg"
            path.write_bytes(image)
            log.info("simulated print written to %s", path)
            self._sink(PrintDone())
        _later(self._print_seconds, done)

    def close(self) -> None:
        pass


class SimStorage(Storage):
    """A directory as USB stick, with real DCF storage."""

    def __init__(self, sink: EventSink, faults: FaultSwitch, stick_dir: Path, delay: float = 0.2):
        self._sink = sink
        self._faults = faults
        self._dir = stick_dir
        self._delay = delay

    def check(self) -> None:
        def done():
            fault = self._faults.first_active("storage")
            if fault:
                self._sink(DeviceFailed("storage", fault, "simulated"))
            elif not self._writable():
                self._sink(DeviceFailed("storage", "storage.readonly", f"{self._dir} not writable"))
            else:
                try:
                    dcf.check_room(self._dir)
                except dcf.StorageFull as exc:
                    self._sink(DeviceFailed("storage", "storage.full", str(exc)))
                    return
                self._sink(DeviceReady("storage"))
        _later(self._delay, done)

    def save(self, photos: list[bytes], collage: bytes) -> None:
        def done():
            fault = self._faults.first_active("storage")
            if fault:
                self._sink(DeviceFailed("storage", fault, "simulated during save"))
                return
            try:
                paths = dcf.save_session(self._dir, photos, collage,
                                         progress=lambda done, total: self._sink(Progress(done, total)))
            except dcf.StorageFull as exc:
                self._sink(DeviceFailed("storage", "storage.full", str(exc)))
                return
            except OSError as exc:
                self._sink(DeviceFailed("storage", "storage.readonly", str(exc)))
                return
            log.info("session saved: %s … %s", paths[0].name, paths[-1].name)
            self._sink(SaveDone(int(paths[0].stem[-4:])))
        _later(self._delay, done)

    def config_dir(self) -> Path | None:
        if self._faults.is_active("storage.missing") or not self._dir.is_dir():
            return None
        return self._dir

    def _writable(self) -> bool:
        try:
            self._dir.mkdir(parents=True, exist_ok=True)
        except OSError:
            return False
        return os.access(self._dir, os.W_OK)


class SimPanel(Panel):
    """Keeps lights and flash level for display in the simulation window."""

    def __init__(self):
        self.lights: frozenset[int] = frozenset()
        self.flash = 0.0
        self._listeners: list[Callable[[], None]] = []

    def subscribe(self, listener: Callable[[], None]) -> None:
        self._listeners.append(listener)

    def set_lights(self, lit: frozenset[int]) -> None:
        self.lights = lit
        self._notify()

    def set_flash(self, level: float) -> None:
        self.flash = level
        self._notify()

    def close(self) -> None:
        self.set_lights(frozenset())
        self.set_flash(0.0)

    def _notify(self) -> None:
        for listener in self._listeners:
            listener()
