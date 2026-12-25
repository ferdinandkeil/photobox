"""photobox-style-preview: the real user interface without devices, to choose and check
styles. Every screen can be selected directly; a second window switches style and screen.

    photobox-style-preview [--style disco] [--dark]
    photobox-style-preview --style disco --screenshots DIR [--screen Bereit]
"""

from __future__ import annotations

import argparse
import io
import sys
from pathlib import Path

from photobox.core.config import STYLES
from photobox.core.errors import lookup
from photobox.core.flow import (BTN_CANCEL, BTN_CONTINUE, BTN_PRINT, BTN_TRIGGER, LABEL_CANCEL,
                                LABEL_DONE, LABEL_FIXED, LABEL_GO, LABEL_PRINT, LABEL_START)

QML_DIR = Path(__file__).parent / "qml"

# Screen -> (state of the flow, button labels, error id)
SCREENS: dict[str, tuple[str, dict[int, str], str]] = {
    "Checkliste": ("startup", {BTN_CONTINUE: LABEL_GO}, ""),
    "Prüfung": ("checking", {}, ""),
    "Bereit": ("ready", {BTN_TRIGGER: LABEL_START}, ""),
    "Countdown": ("countdown", {BTN_CANCEL: LABEL_CANCEL}, ""),
    "Zusammensetzen": ("assembling", {}, ""),
    "Speichern": ("saving", {}, ""),
    "Ergebnis": ("result", {BTN_PRINT: LABEL_PRINT, BTN_CONTINUE: LABEL_DONE}, ""),
    "Drucken": ("printing", {}, ""),
    "Fehler": ("error", {BTN_CANCEL: LABEL_CANCEL, BTN_CONTINUE: LABEL_FIXED}, "printer.no_ink"),
    "Fehler ohne Anleitung": ("error", {BTN_CONTINUE: LABEL_FIXED}, "camera.capture_failed"),
    "Noch nicht behoben": ("error", {BTN_CANCEL: LABEL_CANCEL, BTN_CONTINUE: LABEL_FIXED},
                           "printer.no_paper"),
    "Behebung prüfen": ("verifying", {}, "printer.no_paper"),
    "Behoben": ("fixed", {}, ""),
}


def sample_image(n: int, size=(1200, 800)) -> bytes:
    """A colourful stand-in for a photo."""
    from PIL import Image, ImageDraw
    colours = [("#ff9a8b", "#ff6a88"), ("#8ec5fc", "#e0c3fc"), ("#a8e063", "#56ab2f"),
               ("#f6d365", "#fda085")]
    top, bottom = colours[n % 4]
    img = Image.new("RGB", size, top)
    draw = ImageDraw.Draw(img)
    for y in range(size[1]):
        t = y / size[1]
        c = tuple(int(int(top[i:i + 2], 16) * (1 - t) + int(bottom[i:i + 2], 16) * t)
                  for i in (1, 3, 5))
        draw.line([(0, y), (size[0], y)], fill=c)
    draw.ellipse([size[0] / 2 - 160, size[1] / 2 - 220, size[0] / 2 + 160, size[1] / 2 + 100],
                 fill="#ffffffaa")
    out = io.BytesIO()
    img.save(out, "JPEG", quality=85)
    return out.getvalue()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="photobox-style-preview", description=__doc__.splitlines()[0])
    parser.add_argument("--style", choices=STYLES, default=STYLES[0])
    parser.add_argument("--dark", action="store_true", help="dark start screen")
    parser.add_argument("--screenshots", type=Path,
                        help="save every screen of the style to this directory and quit")
    parser.add_argument("--screen", choices=list(SCREENS), action="append",
                        help="with --screenshots: only this screen (repeatable)")
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)

    from PyQt5 import sip
    from PyQt5.QtCore import QObject, QTimer, QUrl, pyqtProperty, pyqtSignal, pyqtSlot
    from PyQt5.QtGui import QGuiApplication
    from PyQt5.QtQml import QQmlApplicationEngine
    from PyQt5.QtQuick import QQuickWindow  # noqa: F401 (root objects as QQuickWindow)

    from photobox.core.collage import compose
    from photobox.ui.bridge import JpegProvider
    from photobox.ui.guide_files import assets_dir, guide_path, scenes

    class PreviewBridge(QObject):
        """Offers what Main.qml reads from the real Bridge, for a chosen screen."""
        changed = pyqtSignal()
        previewChanged = pyqtSignal()
        panelChanged = pyqtSignal()

        def __init__(self, parent=None):
            super().__init__(parent)
            self._style = args.style
            self._screen = "Bereit"
            self._dark = args.dark
            self._step = 0
            # demonstrate the progress bars: one step every 0.9 s, then again from the start
            self._timer = QTimer(self, interval=900)
            self._timer.timeout.connect(self._next_step)
            self._timer.start()

        def _steps(self):
            return {"checking": 3, "assembling": 9, "saving": 9}.get(self.state, 0)

        def _next_step(self):
            if self._steps():
                self._step = (self._step + 1) % (self._steps() + 2)
                self.changed.emit()

        @pyqtProperty(float, notify=changed)
        def progress(self):
            return min(self._step, self._steps()) / self._steps() if self._steps() else -1.0

        @pyqtProperty(float, notify=changed)
        def progressStep(self):  # noqa: N802 (Qt naming)
            return 1 / self._steps() if self._steps() else 0.0

        @pyqtProperty("QStringList", constant=True)
        def styles(self):
            return list(STYLES)

        @pyqtProperty("QStringList", constant=True)
        def screens(self):
            return list(SCREENS)

        @pyqtProperty(str, notify=changed)
        def style(self):
            return self._style

        @style.setter
        def style(self, value):
            self._style = value
            self.changed.emit()

        @pyqtProperty(bool, notify=changed)
        def darkReady(self):  # noqa: N802 (Qt naming)
            return self._dark

        @darkReady.setter
        def darkReady(self, value):  # noqa: N802
            self._dark = value
            self.changed.emit()

        @pyqtProperty(str, notify=changed)
        def screen(self):
            return self._screen

        @screen.setter
        def screen(self, value):
            self._screen = value
            self._step = 0
            self.changed.emit()

        def _error(self):
            return lookup(SCREENS[self._screen][2]) if SCREENS[self._screen][2] else None

        @pyqtProperty(str, notify=changed)
        def state(self):
            return SCREENS[self._screen][0]

        @pyqtProperty("QVariantList", notify=changed)
        def labels(self):
            return [SCREENS[self._screen][1].get(b, "") for b in (1, 2, 3, 4)]

        @pyqtProperty("QVariantList", notify=changed)
        def lights(self):
            return [bool(label) for label in self.labels]

        @pyqtProperty(float, notify=panelChanged)
        def flash(self):
            return 0.02

        @pyqtProperty(int, constant=True)
        def countdown(self):
            return 3

        @pyqtProperty(int, constant=True)
        def shot(self):
            return 1

        @pyqtProperty(int, constant=True)
        def shots(self):
            return 4

        @pyqtProperty(bool, constant=True)
        def printingEnabled(self):  # noqa: N802 (Qt naming)
            return True

        @pyqtProperty(str, constant=True)
        def previewUrl(self):  # noqa: N802
            return "image://preview/0"

        @pyqtProperty(str, constant=True)
        def collageUrl(self):  # noqa: N802
            return "image://collage/0"

        @pyqtProperty(str, notify=changed)
        def errorTitle(self):  # noqa: N802
            return self._error().title if self._error() else ""

        @pyqtProperty(str, notify=changed)
        def errorText(self):  # noqa: N802
            return self._error().text if self._error() else ""

        @pyqtProperty(str, notify=changed)
        def errorGuideUrl(self):  # noqa: N802
            return self.guideUrl(self._error().guide) if self._error() else ""

        @pyqtProperty(str, notify=changed)
        def checkText(self):  # noqa: N802
            return self._error().check_text if self._error() else ""

        @pyqtProperty(bool, notify=changed)
        def notFixed(self):  # noqa: N802
            return self._screen == "Noch nicht behoben"

        @pyqtSlot(str, result=str)
        def guideUrl(self, name):  # noqa: N802
            path = guide_path(name)
            return QUrl.fromLocalFile(str(path)).toString() if path else ""

        @pyqtSlot(int)
        def pressButton(self, button):  # noqa: N802
            pass

        @pyqtSlot(int)
        def releaseButton(self, button):  # noqa: N802
            pass

        @pyqtSlot()
        def leaveToDesktop(self):  # noqa: N802
            print("Esc held: the box would leave to the desktop now")

        @pyqtProperty(int, constant=True)
        def holding(self):
            return 0

        @pyqtProperty(float, constant=True)
        def holdSeconds(self):  # noqa: N802
            return 2.0

        @pyqtProperty(float, constant=True)
        def resultSeconds(self):  # noqa: N802
            return 30.0

        @pyqtProperty(str, constant=True)
        def hint(self):
            return ""

    app = QGuiApplication(sys.argv[:1])
    bridge = PreviewBridge(app)
    preview_image = sample_image(1)
    collage_image = compose([sample_image(i) for i in range(4)])
    engine = QQmlApplicationEngine()
    engine.addImageProvider("preview", JpegProvider(lambda: preview_image))
    engine.addImageProvider("collage", JpegProvider(lambda: collage_image))
    ctx = engine.rootContext()
    ctx.setContextProperty("bridge", bridge)
    ctx.setContextProperty("guideAssets", QUrl.fromLocalFile(str(assets_dir())).toString())
    ctx.setContextProperty("guideScenes", scenes())
    engine.load(QUrl.fromLocalFile(str(QML_DIR / "Main.qml")))
    engine.load(QUrl.fromLocalFile(str(QML_DIR / "StylePreview.qml")))
    if len(engine.rootObjects()) < 2:
        return 1
    window = engine.rootObjects()[0]
    window.setProperty("simulation", False)
    if args.screenshots:
        args.screenshots.mkdir(parents=True, exist_ok=True)
        names = args.screen or list(SCREENS)

        def shoot(i=0):
            if i > 0:
                name = names[i - 1]
                number = list(SCREENS).index(name) + 1  # the same file name with or without --screen
                variant = "-dunkel" if args.dark else ""
                window.grabWindow().save(
                    str(args.screenshots / f"{args.style}{variant}-{number:02d}-{name}.png"))
            if i == len(names):
                app.quit()
                return
            bridge.screen = names[i]
            QTimer.singleShot(1500, lambda: shoot(i + 1))

        QTimer.singleShot(500, shoot)
    result = app.exec_()
    sip.delete(engine)
    return result


if __name__ == "__main__":
    sys.exit(main())
