"""photobox-guide-preview: show a guide on the PC to work on it.

    photobox-guide-preview ink_cassette
    photobox-guide-preview ink_cassette --step 3 --screenshot step3.png

The guide is reloaded whenever a QML file in ui/guides changes.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from photobox.core.errors import CATALOG
from photobox.ui.guide_files import GUIDES_DIR, assets_dir, guide_names, guide_path, scenes

QML_FILE = Path(__file__).parent / "qml" / "GuidePreview.qml"


# Headings of guides that are not shown for an error
TITLES = {"startup": "Photobox vorbereiten", "back_panel": "Rückwand öffnen"}


def title_for(name: str) -> str:
    """Heading that shows this guide on the box (as a realistic heading)."""
    if name in TITLES:
        return TITLES[name]
    for info in CATALOG.values():
        if info.guide == name:
            return info.title
    return name


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="photobox-guide-preview", description=__doc__.splitlines()[0])
    parser.add_argument("name", nargs="?", help="guide name, e.g. ink_cassette (default: list them)")
    parser.add_argument("--step", type=int, default=1, help="start at this step (1-based)")
    parser.add_argument("--screenshot", type=Path, help="save a screenshot after loading and quit")
    parser.add_argument("--pause", action="store_true", help="start paused")
    parser.add_argument("--fullscreen", action="store_true", help="fullscreen, e.g. on the box")
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)

    if not args.name:
        print("\n".join(guide_names()))
        return 0
    if guide_path(args.name) is None:
        print(f"no guide '{args.name}', available: {', '.join(guide_names())}", file=sys.stderr)
        return 2

    from PyQt5.QtCore import QFileSystemWatcher, QObject, QTimer, QUrl, pyqtProperty, pyqtSignal, pyqtSlot
    from PyQt5.QtGui import QGuiApplication
    from PyQt5 import sip
    from PyQt5.QtQml import QQmlApplicationEngine
    from PyQt5.QtQuick import QQuickWindow  # noqa: F401 (makes the root object a QQuickWindow)

    class Preview(QObject):
        changed = pyqtSignal()

        def __init__(self, engine, parent=None):
            super().__init__(parent)
            self._engine = engine
            self._url = QUrl.fromLocalFile(str(guide_path(args.name))).toString()
            self._loaded = self._url

        @pyqtProperty(str, constant=True)
        def name(self):
            return args.name

        @pyqtProperty(str, constant=True)
        def title(self):
            return title_for(args.name)

        @pyqtProperty(str, notify=changed)
        def url(self):
            return self._loaded

        @pyqtProperty(int, constant=True)
        def startStep(self):  # noqa: N802 (Qt naming)
            return max(0, args.step - 1)

        @pyqtProperty(bool, constant=True)
        def autoplay(self):
            return not (args.pause or args.screenshot)

        @pyqtSlot()
        def reload(self):
            self._loaded = ""
            self.changed.emit()
            self._engine.clearComponentCache()
            self._loaded = self._url
            self.changed.emit()

    if args.screenshot:
        # Offscreen, animations only advance with the basic render loop
        os.environ.setdefault("QSG_RENDER_LOOP", "basic")
    app = QGuiApplication(sys.argv[:1])
    engine = QQmlApplicationEngine()
    preview = Preview(engine, app)
    ctx = engine.rootContext()
    ctx.setContextProperty("preview", preview)
    ctx.setContextProperty("guideAssets", QUrl.fromLocalFile(str(assets_dir())).toString())
    ctx.setContextProperty("guideScenes", scenes())
    engine.load(QUrl.fromLocalFile(str(QML_FILE)))
    if not engine.rootObjects():
        return 1
    window = engine.rootObjects()[0]
    if args.fullscreen:
        window.showFullScreen()

    watcher = QFileSystemWatcher([str(p) for p in GUIDES_DIR.glob("*.qml")], app)
    debounce = QTimer(app, singleShot=True, interval=200)
    debounce.timeout.connect(preview.reload)

    def on_change(path):
        if path not in watcher.files():  # editors replace files: watch again
            watcher.addPath(path)
        debounce.start()

    watcher.fileChanged.connect(on_change)

    if args.screenshot:
        def grab():
            window.grabWindow().save(str(args.screenshot))
            app.quit()
        QTimer.singleShot(3000, grab)  # let the cross-fade finish
    result = app.exec_()
    sip.delete(engine)  # destroy QML before the objects it refers to
    return result


if __name__ == "__main__":
    sys.exit(main())
