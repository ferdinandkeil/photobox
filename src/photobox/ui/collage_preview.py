"""photobox-collage-preview: the collage as the box would print it, with sample photos, to try
out backgrounds, motifs and motif texts on the PC. Settings come from `photobox.toml` in the
stick folder; options override them. The window updates when a file changes.

    photobox-collage-preview [--stick ORDNER] [--style hochzeit] [--background stil]
                             [--motif stil] [--text "Anna & Ben|12.06.2027"] [--position 1]
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import replace
from pathlib import Path

from photobox.core.artwork import THEMES_DIR
from photobox.core.collage import compose, load_design, photo_count
from photobox.core.config import STYLES, Config, load_config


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
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)

    overrides = {key: value for key, value in (
        ("background", args.background), ("motif", args.motif), ("motif_text", args.text),
        ("motif_position", args.position)) if value is not None}
    ui_overrides = {"style": args.style} if args.style else {}

    def render() -> bytes:
        data, warnings = build(args.stick, overrides, ui_overrides)
        for warning in warnings:
            print(f"warning: {warning}", file=sys.stderr)
        return data

    if args.out:
        args.out.write_bytes(render())
        return 0

    from PyQt5.QtCore import QFileSystemWatcher, QObject, QTimer, QUrl, pyqtProperty, pyqtSignal
    from PyQt5.QtGui import QGuiApplication
    from PyQt5.QtQml import QQmlApplicationEngine

    from photobox.ui.bridge import JpegProvider

    class Preview(QObject):
        changed = pyqtSignal()

        def __init__(self, parent=None):
            super().__init__(parent)
            self.data = render()
            self._version = 0
            self._watcher = QFileSystemWatcher(self)
            self._watch()
            self._watcher.fileChanged.connect(self._schedule)
            self._watcher.directoryChanged.connect(self._schedule)
            # editors save in several steps: rebuild once things are quiet
            self._timer = QTimer(self, singleShot=True, interval=300)
            self._timer.timeout.connect(self._reload)

        def _watch(self):
            paths = [str(p) for p in THEMES_DIR.glob("*/*.svg")]
            paths += [str(p) for p in THEMES_DIR.iterdir() if p.is_dir()]
            if args.stick:
                paths.append(str(args.stick))
                paths += [str(p) for p in args.stick.iterdir() if p.is_file()]
            if self._watcher.files() or self._watcher.directories():
                self._watcher.removePaths(self._watcher.files() + self._watcher.directories())
            self._watcher.addPaths(paths)

        def _schedule(self, _path):
            self._timer.start()

        def _reload(self):
            try:
                self.data = render()
            except Exception as exc:  # keep the last picture while a file is half written
                print(f"error: {exc}", file=sys.stderr)
            self._watch()  # files replaced by an editor drop out of the watcher
            self._version += 1
            self.changed.emit()

        @pyqtProperty(str, notify=changed)
        def url(self):
            return f"image://collage/{self._version}"

    app = QGuiApplication(sys.argv)
    engine = QQmlApplicationEngine()
    preview = Preview(app)
    engine.addImageProvider("collage", JpegProvider(lambda: preview.data))
    engine.rootContext().setContextProperty("preview", preview)
    engine.load(QUrl.fromLocalFile(str(Path(__file__).parent / "qml" / "CollagePreview.qml")))
    if not engine.rootObjects():
        return 1
    return app.exec_()


if __name__ == "__main__":
    sys.exit(main())
