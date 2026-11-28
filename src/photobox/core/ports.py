"""Ports through which the flow talks to the outside world.

The core only knows these interfaces. Real devices, the simulation and test doubles
implement them. All commands return immediately; results arrive as events through the
sink passed in on construction (`EventSink`).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable
from pathlib import Path

from .events import Event

EventSink = Callable[[Event], None]


class Camera(ABC):
    @abstractmethod
    def check(self) -> None:
        """Check or establish the connection → DeviceReady / DeviceFailed("camera", …)."""

    @abstractmethod
    def capture(self, index: int) -> None:
        """Take a photo → CaptureDone / DeviceFailed."""

    @abstractmethod
    def close(self) -> None:
        """Close the connection cleanly (call in error cases too)."""


class PreviewSource(ABC):
    """Live preview for the user interface (not used by the flow)."""

    @abstractmethod
    def latest_frame(self) -> bytes | None:
        """Most recent preview frame as JPEG, or None."""

    @abstractmethod
    def set_frame_listener(self, listener: Callable[[], None] | None) -> None:
        """Called (from any thread) whenever a new frame is available."""


class Printer(ABC):
    @abstractmethod
    def check(self) -> None:
        """Find and check the printer → DeviceReady / DeviceFailed("printer", …)."""

    @abstractmethod
    def print_image(self, image: bytes) -> None:
        """Print an image → PrintDone / DeviceFailed."""

    @abstractmethod
    def close(self) -> None: ...


class Storage(ABC):
    @abstractmethod
    def check(self) -> None:
        """Check the stick (present, writable, room for a session)
        → DeviceReady / DeviceFailed("storage", …)."""

    @abstractmethod
    def save(self, photos: list[bytes], collage: bytes) -> None:
        """Store one session (DCF) → SaveDone / DeviceFailed("storage", …)."""

    @abstractmethod
    def config_dir(self) -> Path | None:
        """Directory holding the optional configuration, or None without a stick."""


class Panel(ABC):
    """Button lights and flash. Button presses arrive as ButtonPressed."""

    @abstractmethod
    def set_lights(self, lit: frozenset[int]) -> None:
        """Lights of buttons 1–4: exactly the buttons in `lit` are lit."""

    @abstractmethod
    def set_flash(self, level: float) -> None:
        """Flash/light from 0.0 (off) to 1.0 (full)."""

    @abstractmethod
    def close(self) -> None: ...


class Scheduler(ABC):
    """Timers based on monotonic time, never wall-clock time."""

    @abstractmethod
    def start(self, name: str, seconds: float, repeat: bool = False) -> None:
        """Start a timer (replaces a running one of the same name) → TimerExpired(name)."""

    @abstractmethod
    def cancel(self, name: str) -> None: ...


class Assembler(ABC):
    @abstractmethod
    def assemble(self, images: list[bytes]) -> None:
        """Build the collage in the background → AssemblyDone / AssemblyFailed."""
