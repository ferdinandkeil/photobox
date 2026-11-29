"""Bridge between the core and QML.

Exposes the flow snapshot as Qt properties and forwards button presses. Images reach QML
through image providers (`image://preview/…`, `image://collage/…`). QML only displays;
it never decides.
"""

from __future__ import annotations

import threading

from PyQt5.QtCore import QObject, QSize, Qt, QUrl, pyqtProperty, pyqtSignal, pyqtSlot
from PyQt5.QtGui import QImage
from PyQt5.QtQuick import QQuickImageProvider

from photobox.core.errors import Action
from photobox.core.events import ButtonPressed, ButtonReleased
from photobox.core.flow import HOLD_SECONDS, Flow, Snapshot
from photobox.core.ports import PreviewSource
from photobox.ui.guide_files import guide_path


class JpegProvider(QQuickImageProvider):
    """Serves the most recent JPEG from a callable; decoding happens in Qt (C++)."""

    def __init__(self, source):
        super().__init__(QQuickImageProvider.Image)
        self._source = source

    def requestImage(self, _id, _requested_size: QSize):
        data = self._source()
        image = QImage.fromData(data, "JPG") if data else QImage()
        if image.isNull():
            image = QImage(16, 16, QImage.Format_RGB32)
            image.fill(Qt.black)
        return image, image.size()


class Bridge(QObject):
    changed = pyqtSignal()
    previewChanged = pyqtSignal()
    panelChanged = pyqtSignal()
    _frameArrived = pyqtSignal()

    def __init__(self, flow: Flow, preview: PreviewSource, panel=None, parent=None,
                 style: str = "standard", dark_ready: bool = False):
        super().__init__(parent)
        self._flow = flow
        self._style = style
        self._dark_ready = dark_ready
        self._snap: Snapshot = flow.snapshot
        self._preview_seq = 0
        self._collage_seq = 0
        self._panel = panel
        self._frame_pending = threading.Event()
        flow.subscribe(self._on_snapshot)
        self._frameArrived.connect(self._on_frame, Qt.QueuedConnection)
        preview.set_frame_listener(self._frame_from_thread)
        if panel is not None and hasattr(panel, "subscribe"):
            panel.subscribe(self.panelChanged.emit)

    # ---- inputs ---------------------------------------------------------------------------

    @pyqtSlot(int)
    def pressButton(self, button: int) -> None:
        self._flow.handle(ButtonPressed(button))

    @pyqtSlot(int)
    def releaseButton(self, button: int) -> None:  # noqa: N802 (Qt naming)
        self._flow.handle(ButtonReleased(button))

    @pyqtSlot()
    def leaveToDesktop(self) -> None:  # noqa: N802 (Qt naming)
        """Esc held for 3 s on a keyboard: quit, the kiosk session starts the desktop."""
        from PyQt5.QtGui import QGuiApplication

        from photobox.app import EXIT_DESKTOP
        QGuiApplication.instance().exit(EXIT_DESKTOP)

    # ---- properties for QML ---------------------------------------------------------------

    @pyqtProperty(str, notify=changed)
    def state(self) -> str:
        return self._snap.state.value

    @pyqtProperty(int, notify=changed)
    def countdown(self) -> int:
        return self._snap.countdown

    @pyqtProperty(int, notify=changed)
    def shot(self) -> int:
        return self._snap.shot

    @pyqtProperty(str, constant=True)
    def style(self) -> str:
        """Style of the user interface ([ui] style in photobox.toml)."""
        return self._style

    @pyqtProperty(bool, constant=True)
    def darkReady(self) -> bool:  # noqa: N802 (Qt naming)
        """Dark start screen ([ui] dark_ready)."""
        return self._dark_ready

    @pyqtProperty(bool, constant=True)
    def printingEnabled(self) -> bool:  # noqa: N802 (Qt naming)
        return self._flow.printing_enabled

    @pyqtProperty(int, notify=changed)
    def shots(self) -> int:
        return self._snap.shots

    @pyqtProperty(str, notify=changed)
    def errorTitle(self) -> str:
        return self._snap.error.title if self._snap.error else ""

    @pyqtProperty(str, notify=changed)
    def errorText(self) -> str:
        return self._snap.error.text if self._snap.error else ""

    @pyqtProperty(str, notify=changed)
    def errorGuide(self) -> str:
        return self._snap.error.guide if self._snap.error else ""

    @pyqtProperty(str, notify=changed)
    def errorGuideUrl(self) -> str:
        """URL of the guide's QML file, "" if the error has no guide."""
        return self.guideUrl(self.errorGuide)

    @pyqtSlot(str, result=str)
    def guideUrl(self, name: str) -> str:  # noqa: N802 (Qt naming)
        """URL of a guide's QML file, "" if there is no such guide."""
        path = guide_path(name)
        return QUrl.fromLocalFile(str(path)).toString() if path else ""

    @pyqtProperty(int, notify=changed)
    def holding(self) -> int:
        """Button being held for a hold action ("Abbrechen"), 0 = none."""
        return self._snap.holding

    @pyqtProperty(float, constant=True)
    def holdSeconds(self) -> float:  # noqa: N802 (Qt naming)
        return HOLD_SECONDS

    @pyqtProperty(float, constant=True)
    def resultSeconds(self) -> float:  # noqa: N802 (Qt naming)
        """Time until the result returns to ready by itself."""
        return self._flow.result_seconds

    @pyqtProperty(str, notify=changed)
    def hint(self) -> str:
        return self._snap.hint

    @pyqtProperty(float, notify=changed)
    def progress(self) -> float:
        """Progress of the running task 0..1, -1 = not measurable."""
        return self._snap.progress

    @pyqtProperty(float, notify=changed)
    def progressStep(self) -> float:  # noqa: N802 (Qt naming)
        return self._snap.progress_step

    @pyqtProperty(str, notify=changed)
    def checkText(self) -> str:
        return self._snap.error.check_text if self._snap.error else ""

    @pyqtProperty(bool, notify=changed)
    def notFixed(self) -> bool:
        return self._snap.not_fixed

    @pyqtProperty(bool, notify=changed)
    def errorCanCancel(self) -> bool:
        return bool(self._snap.error and Action.CANCEL in self._snap.error.actions)

    @pyqtProperty("QVariantList", notify=changed)
    def lights(self) -> list:
        """Lit state of buttons 1–4 (index 0 = button 1, the red one)."""
        return [b in self._snap.lights for b in (1, 2, 3, 4)]

    @pyqtProperty("QVariantList", notify=changed)
    def labels(self) -> list:
        """On-screen labels of buttons 1–4 ("" = no function in this state)."""
        return [self._snap.label(b) for b in (1, 2, 3, 4)]

    @pyqtProperty(float, notify=panelChanged)
    def flash(self) -> float:
        return float(getattr(self._panel, "flash", 0.0))

    @pyqtProperty(str, notify=previewChanged)
    def previewUrl(self) -> str:
        return f"image://preview/{self._preview_seq}"

    @pyqtProperty(str, notify=changed)
    def collageUrl(self) -> str:
        return f"image://collage/{self._collage_seq}" if self._snap.collage else ""

    # ---- image providers ------------------------------------------------------------------

    def collage_bytes(self) -> bytes | None:
        return self._snap.collage

    # ---- internals ------------------------------------------------------------------------

    def _on_snapshot(self, snap: Snapshot) -> None:
        if snap.collage is not self._snap.collage:
            self._collage_seq += 1
        self._snap = snap
        self.changed.emit()

    def _frame_from_thread(self) -> None:
        # Coalesce: at most one pending notification, so a slow UI never builds a backlog.
        if not self._frame_pending.is_set():
            self._frame_pending.set()
            self._frameArrived.emit()

    def _on_frame(self) -> None:
        self._frame_pending.clear()
        self._preview_seq += 1
        self.previewChanged.emit()
