"""photobox-collage-preview: the collage as the box would print it, with sample photos, to try
out backgrounds, motifs and motif texts on the PC. Start values come from `photobox.toml` in
the stick folder and the options; in the window, style, background, motif and motif text can be
switched. The window updates when a file changes.

    photobox-collage-preview [--stick ORDNER] [--style hochzeit] [--background stil]
                             [--motif stil] [--text "Anna & Ben|12.06.2027"] [--position 1]
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import replace
from pathlib import Path

from photobox.core.artwork import THEMES_DIR, ArtworkError, render_svg, theme_file
from photobox.core.collage import compose, load_design, photo_count
from photobox.core.config import STYLES, THEME_ARTWORK, Config, load_config

IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".svg"}


def build(stick: Path | None, overrides: dict, ui_overrides: dict) -> tuple[bytes, list[str]]:
    """The collage and the warnings (missing files, invalid settings)."""
    loaded = load_config(stick) if stick else None
    config = loaded.config if loaded else Config()
    warnings = list(loaded.warnings) if loaded else []
    config = replace(config, collage=replace(config.collage, **overrides),
                     ui=replace(config.ui, **ui_overrides))
    design, design_warnings = load_design(stick, config.collage, style=config.ui.style)
    from photobox.ui.style_preview import sample_image
    shots = photo_count(config.flow.shots, design)
    return compose([sample_image(i) for i in range(shots)], design=design), \
        warnings + design_warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="photobox-collage-preview",
                                     description=__doc__.splitlines()[0])
    parser.add_argument("--stick", type=Path, help="folder with photobox.toml and the pictures "
                        "(default: none, only the options)")
    parser.add_argument("--style", choices=STYLES)
    parser.add_argument("--background", help='file in the stick folder, or "stil"')
    parser.add_argument("--motif", help='file in the stick folder, or "stil"')
    parser.add_argument("--text", help='motif text, "|" for a new line')
    parser.add_argument("--position", type=int, choices=range(1, 5))
    parser.add_argument("--out", type=Path, help="save the collage as JPEG and quit")
    parser.add_argument("--screenshot", type=Path,
                        help="save a screenshot of the window once the collage is shown and quit")
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)

    overrides = {key: value for key, value in (
        ("background", args.background), ("motif", args.motif), ("motif_text", args.text),
        ("motif_position", args.position)) if value is not None}
    ui_overrides = {"style": args.style} if args.style else {}

    if args.out:
        data, warnings = build(args.stick, overrides, ui_overrides)
        for warning in warnings:
            print(f"warning: {warning}", file=sys.stderr)
        args.out.write_bytes(data)
        return 0

    import threading

    from PyQt5.QtCore import (QFileSystemWatcher, QObject, Qt, QTimer, QUrl, pyqtProperty,
                              pyqtSignal, pyqtSlot)
    from PyQt5.QtGui import QGuiApplication
    from PyQt5.QtQml import QQmlApplicationEngine

    from photobox.ui.bridge import JpegProvider

    # start values: photobox.toml in the stick folder, then the options
    loaded = load_config(args.stick) if args.stick else None
    config = loaded.config if loaded else Config()
    start = {"style": args.style or config.ui.style,
             "background": overrides.get("background", config.collage.background),
             "motif": overrides.get("motif", config.collage.motif),
             "motif_text": overrides.get("motif_text", config.collage.motif_text)}

    class Preview(QObject):
        """Settings chosen in the window; the collage is built on a worker thread so that
        typing stays fluent. Only the newest settings are built once the worker is free."""
        changed = pyqtSignal()
        settingsChanged = pyqtSignal()
        _done = pyqtSignal(int, object, object)

        def __init__(self, parent=None):
            super().__init__(parent)
            self.data = b""
            self._values = dict(start)
            self._version = 0
            self._generation = 0
            self._busy = False
            self._warnings: list[str] = []
            # results come from the worker thread: deliver them in the GUI thread
            self._done.connect(self._on_done, Qt.QueuedConnection)
            self._watcher = QFileSystemWatcher(self)
            self._watch()
            self._watcher.fileChanged.connect(lambda _path: self._request())
            self._watcher.directoryChanged.connect(lambda _path: self._request())
            self._request()

        def _watch(self):
            paths = [str(p) for p in THEMES_DIR.glob("*/*.svg")]
            paths += [str(p) for p in THEMES_DIR.iterdir() if p.is_dir()]
            if args.stick:
                paths.append(str(args.stick))
                paths += [str(p) for p in args.stick.iterdir() if p.is_file()]
            if self._watcher.files() or self._watcher.directories():
                self._watcher.removePaths(self._watcher.files() + self._watcher.directories())
            self._watcher.addPaths(paths)

        def _request(self):
            self._generation += 1
            if not self._busy:
                self._start()

        def _start(self):
            self._busy = True
            generation, values = self._generation, dict(self._values)
            style = values.pop("style")

            def work():
                try:
                    data, warnings = build(args.stick, {**overrides, **values}, {"style": style})
                except Exception as exc:  # e.g. a file half written by an editor
                    data, warnings = None, [f"error: {exc}"]
                self._done.emit(generation, data, warnings)
            threading.Thread(target=work, name="collage-preview", daemon=True).start()

        @pyqtSlot(int, object, object)
        def _on_done(self, generation, data, warnings):
            self._busy = False
            if data:
                self.data = data
                self._version += 1
            self._warnings = warnings
            for warning in warnings:
                print(f"warning: {warning}", file=sys.stderr)
            self._watch()  # files replaced by an editor drop out of the watcher
            self.changed.emit()
            if generation != self._generation:  # settings changed meanwhile
                self._start()
            elif args.screenshot and data:
                QTimer.singleShot(500, self._screenshot)

        def _screenshot(self):
            engine.rootObjects()[0].grabWindow().save(str(args.screenshot))
            QGuiApplication.quit()

        @pyqtProperty(str, notify=changed)
        def url(self):
            return f"image://collage/{self._version}"

        @pyqtProperty(str, notify=changed)
        def warnings(self):
            return "\n".join(self._warnings)

        @pyqtProperty(list, constant=True)
        def styles(self):
            return list(STYLES)

        @pyqtProperty(list, notify=changed)
        def choices(self):
            """Values for background and motif: off, the style's artwork, pictures on the stick."""
            values = [{"value": "", "label": "aus"}, {"value": THEME_ARTWORK, "label": "Stil"}]
            files = sorted(p.name for p in args.stick.iterdir()
                           if p.suffix.lower() in IMAGE_SUFFIXES) if args.stick else []
            for current in (self._values["background"], self._values["motif"]):
                if current and current != THEME_ARTWORK and current not in files:
                    files.append(current)  # named in photobox.toml, maybe missing
            return values + [{"value": name, "label": name} for name in files]

        def _get(self, key):
            return self._values[key]

        def _set(self, key, value):
            if self._values[key] != value:
                self._values[key] = value
                self.settingsChanged.emit()
                self._request()

        style = pyqtProperty(str, lambda self: self._get("style"),
                             lambda self, v: self._set("style", v), notify=settingsChanged)
        background = pyqtProperty(str, lambda self: self._get("background"),
                                  lambda self, v: self._set("background", v),
                                  notify=settingsChanged)
        motif = pyqtProperty(str, lambda self: self._get("motif"),
                             lambda self, v: self._set("motif", v), notify=settingsChanged)
        text = pyqtProperty(str, lambda self: self._get("motif_text"),
                            lambda self, v: self._set("motif_text", v), notify=settingsChanged)

        @pyqtSlot(result=str)
        def defaultText(self):  # noqa: N802 (Qt naming)
            """The text of the style's motif, as a hint in the empty text field."""
            return _default_text(self._values["style"])

    app = QGuiApplication(sys.argv)
    engine = QQmlApplicationEngine()
    preview = Preview(app)
    engine.addImageProvider("collage", JpegProvider(lambda: preview.data))
    engine.rootContext().setContextProperty("preview", preview)
    engine.load(QUrl.fromLocalFile(str(Path(__file__).parent / "qml" / "CollagePreview.qml")))
    if not engine.rootObjects():
        return 1
    return app.exec_()


def _default_text(style: str) -> str:
    try:
        _, field = render_svg(theme_file(style, "motif"), (84, 53))
    except ArtworkError:
        return ""
    return field.default if field else ""


if __name__ == "__main__":
    sys.exit(main())
