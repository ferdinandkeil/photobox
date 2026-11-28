"""Events reported to the flow by devices, timers and the operator."""

from __future__ import annotations

from dataclasses import dataclass


class Event:
    """Base class of all events."""


@dataclass(frozen=True)
class ButtonPressed(Event):
    button: int  # 1 = red (trigger), 2–4 from right to left


@dataclass(frozen=True)
class ButtonReleased(Event):
    button: int


@dataclass(frozen=True)
class TimerExpired(Event):
    name: str


@dataclass(frozen=True)
class DeviceReady(Event):
    device: str  # "camera", "printer", "storage"


@dataclass(frozen=True)
class DeviceFailed(Event):
    device: str
    error_id: str  # id from the error catalog
    detail: str = ""  # raw finding for the log, e.g. "Gutenprint code 03"


@dataclass(frozen=True)
class CaptureDone(Event):
    index: int  # 0-based
    image: bytes  # JPEG


@dataclass(frozen=True)
class AssemblyDone(Event):
    image: bytes  # collage as JPEG


@dataclass(frozen=True)
class AssemblyFailed(Event):
    detail: str


@dataclass(frozen=True)
class SaveDone(Event):
    first_number: int  # DCF number of the first file of the session


@dataclass(frozen=True)
class PrintDone(Event):
    pass


@dataclass(frozen=True)
class Progress(Event):
    """A step of the running background task (building the collage, saving)."""

    done: int
    total: int
