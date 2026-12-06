"""Qt implementations of core services: event pump, timers, background assembly."""

from __future__ import annotations

import logging
import threading

from PyQt5.QtCore import QObject, Qt, QTimer, pyqtSignal

from photobox.core import collage
from photobox.core.events import AssemblyDone, AssemblyFailed, Event, Progress, TimerExpired
from photobox.core.ports import Assembler, EventSink, Scheduler

log = logging.getLogger(__name__)


class EventPump(QObject):
    """Thread-safe event sink: events from any thread reach the handler on the main thread."""

    _posted = pyqtSignal(object)

    def __init__(self, parent: QObject | None = None):
        super().__init__(parent)
        self._handler = None
        self._posted.connect(self._deliver, Qt.QueuedConnection)

    def connect_handler(self, handler) -> None:
        self._handler = handler

    def post(self, event: Event) -> None:
        self._posted.emit(event)

    def _deliver(self, event: Event) -> None:
        if self._handler is None:
            log.warning("event %r dropped: no handler", event)
            return
        self._handler(event)


class QtScheduler(Scheduler):
    """Named QTimers on the main thread (QTimer uses a monotonic clock)."""

    def __init__(self, sink: EventSink, parent: QObject | None = None):
        self._sink = sink
        self._parent = parent
        self._timers: dict[str, QTimer] = {}

    def start(self, name: str, seconds: float, repeat: bool = False) -> None:
        self.cancel(name)
        timer = QTimer(self._parent)
        timer.setTimerType(Qt.PreciseTimer)
        timer.setSingleShot(not repeat)
        timer.timeout.connect(lambda: self._sink(TimerExpired(name)))
        timer.start(int(seconds * 1000))
        self._timers[name] = timer

    def cancel(self, name: str) -> None:
        timer = self._timers.pop(name, None)
        if timer is not None:
            timer.stop()
            timer.deleteLater()


class ThreadAssembler(Assembler):
    """Builds the collage on a worker thread so the user interface stays responsive."""

    def __init__(self, sink: EventSink, design: collage.Design = collage.Design()):
        self._sink = sink
        self._design = design

    def assemble(self, images: list[bytes]) -> None:
        def work():
            try:
                self._sink(AssemblyDone(collage.compose(
                    images, progress=lambda done, total: self._sink(Progress(done, total)),
                    design=self._design)))
            except Exception as exc:  # report every failure as an event, never lose it
                log.exception("collage failed")
                self._sink(AssemblyFailed(str(exc)))
        threading.Thread(target=work, name="assembler", daemon=True).start()
