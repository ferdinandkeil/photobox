"""Fault injection for the simulation.

Faults are switched on and off from the simulation control window. An active fault stays
active until it is switched off ("fixed"), like a real cause such as an empty paper tray.
"""

from __future__ import annotations

import threading
from collections.abc import Callable

# (device, error id, label for the control window). Labels are shown to the developer only.
SIM_FAULTS: list[tuple[str, str, str]] = [
    ("camera", "camera.not_found", "Camera not connected"),
    ("camera", "camera.hung", "Camera hangs"),
    ("camera", "camera.lens_cap", "Lens cap on"),
    ("camera", "camera.capture_failed", "Capture fails"),
    ("printer", "printer.not_found", "Printer not connected"),
    ("printer", "printer.no_paper", "No paper (code 02)"),
    ("printer", "printer.no_tray", "No paper tray (code 03)"),
    ("printer", "printer.no_ink", "No ink cassette (code 07)"),
    ("printer", "printer.wrong_media", "Paper/ink mismatch (code 05/0A)"),
    ("printer", "printer.paper_jam", "Paper jam (code 0B)"),
    ("printer", "printer.unknown", "Unknown printer code"),
    ("storage", "storage.missing", "Stick missing"),
    ("storage", "storage.full", "Stick full"),
    ("storage", "storage.readonly", "Stick read-only"),
]


class FaultSwitch:
    """Thread-safe set of active faults."""

    def __init__(self):
        self._lock = threading.Lock()
        self._active: set[str] = set()
        self._listeners: list[Callable[[], None]] = []

    def set(self, error_id: str, active: bool) -> None:
        with self._lock:
            if active:
                self._active.add(error_id)
            else:
                self._active.discard(error_id)
        for listener in self._listeners:
            listener()

    def is_active(self, error_id: str) -> bool:
        with self._lock:
            return error_id in self._active

    def first_active(self, device: str) -> str | None:
        """First active fault of a device in catalog order, or None."""
        with self._lock:
            for dev, error_id, _ in SIM_FAULTS:
                if dev == device and error_id in self._active:
                    return error_id
        return None

    def subscribe(self, listener: Callable[[], None]) -> None:
        self._listeners.append(listener)
