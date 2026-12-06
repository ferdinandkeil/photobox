"""Application entry point: wires devices, flow and user interface together."""

from __future__ import annotations

import argparse
import logging
import signal
import sys
from dataclasses import dataclass, replace
from pathlib import Path

from photobox import __version__
from photobox.core.collage import load_design, photo_count
from photobox.core.config import load_config, repair_config
from photobox.core.logs import LOG_DIRNAME, setup_logging

log = logging.getLogger("photobox")

QML_DIR = Path(__file__).parent / "ui" / "qml"

# Devices that already have a real implementation (the others are simulated)
REAL_DEVICES = {"camera", "panel", "printer", "storage"}

# Exit code when the operator held Esc: the kiosk session then starts the desktop
EXIT_DESKTOP = 10


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="photobox", description="Photobox. Without --sim: all real devices, fullscreen "
        "(the box). Hold Esc for 3 s to leave to the desktop (exit code 10).")
    parser.add_argument("--sim", action="store_true",
                        help="run with simulated devices (on a PC)")
    parser.add_argument("--data", type=Path, default=Path("sim-data"),
                        help="simulation data directory (stick and printer output), "
                             "default: ./sim-data")
    parser.add_argument("--real", action="append", default=[], choices=sorted(REAL_DEVICES),
                        help="use the real device instead of the simulation (repeatable), "
                             "e.g. --sim --real camera")
    parser.add_argument("--fullscreen", action="store_true", help="fullscreen window")
    parser.add_argument("--version", action="version", version=f"photobox {__version__}")
    return parser.parse_args(argv)


@dataclass(frozen=True)
class SimTiming:
    """Delays of the simulated devices in seconds (tests use faster values)."""

    device: float = 0.4
    print_seconds: float = 4.0
    preview_fps: float = 15.0


class SimApp:
    """All components of a photobox with simulated devices, optionally some real ones.

    Requires an existing QGuiApplication.
    """

    def __init__(self, data_dir: Path, timing: SimTiming = SimTiming(), parent=None,
                 with_logging: bool = True, real: frozenset[str] = frozenset()):
        from PyQt5.QtCore import QUrl
        from PyQt5.QtQml import QQmlApplicationEngine

        from photobox.core.flow import Flow
        from photobox.devices.sim.devices import SimCamera, SimPanel, SimPrinter, SimStorage
        from photobox.devices.sim.faults import FaultSwitch
        from photobox.ui.bridge import Bridge, JpegProvider
        from photobox.ui.guide_files import assets_dir, scenes
        from photobox.ui.qt_adapters import EventPump, QtScheduler, ThreadAssembler
        from photobox.ui.sim_control import SimControl

        data_dir = data_dir.resolve()
        stick_dir = data_dir / "stick"
        stick_dir.mkdir(parents=True, exist_ok=True)  # simulated stick is inserted at start

        self.pump = EventPump(parent)
        self.faults = FaultSwitch()
        if "storage" in real:
            from photobox.devices.real.storage import StickStorage
            self.storage = StickStorage(self.pump.post)
        else:
            self.storage = SimStorage(self.pump.post, self.faults, stick_dir, delay=timing.device)

        config_dir = self.storage.config_dir()
        if with_logging:
            start_number, _ = setup_logging(config_dir / LOG_DIRNAME if config_dir else None)
            log.info("photobox %s, start %04d, data in %s, real devices: %s",
                     __version__, start_number, data_dir, ", ".join(sorted(real)) or "none")
        loaded = load_config(config_dir)
        for warning in loaded.warnings:
            log.warning("config: %s", warning)
        if loaded.source:
            log.info("config loaded from %s", loaded.source)
        repaired = repair_config(config_dir, loaded)
        if repaired:
            log.info("config: %s", repaired)
        design, warnings = load_design(config_dir, loaded.config.collage,
                                       style=loaded.config.ui.style)
        for warning in warnings:
            log.warning("collage: %s", warning)
        config = loaded.config
        shots = photo_count(config.flow.shots, design)
        if shots != config.flow.shots:
            log.info("collage: motif takes a tile, %d photos per session", shots)
            config = replace(config, flow=replace(config.flow, shots=shots))
        self.style = loaded.config.ui.style
        self.dark_ready = loaded.config.ui.dark_ready

        if "camera" in real:
            from photobox.devices.real.camera import GPhotoCamera
            self.camera = GPhotoCamera(self.pump.post, loaded.config.camera)
        else:
            self.camera = SimCamera(self.pump.post, self.faults, delay=timing.device,
                                    preview_fps=timing.preview_fps)
        if "printer" in real:
            from photobox.devices.real.printer import CupsPrinter
            self.printer = CupsPrinter(self.pump.post)
        else:
            self.printer = SimPrinter(self.pump.post, self.faults, data_dir / "printer",
                                      delay=timing.device, print_seconds=timing.print_seconds)
        if "panel" in real:
            from photobox.devices.real.panel import GpioPanel
            self.panel = GpioPanel(self.pump.post)
        else:
            self.panel = SimPanel()
        self.flow = Flow(config, self.camera, self.printer, self.storage, self.panel,
                         QtScheduler(self.pump.post, parent),
                         ThreadAssembler(self.pump.post, design))
        self.pump.connect_handler(self.flow.handle)

        # Parent the QML-facing objects so they outlive the QML engine during shutdown
        self.bridge = Bridge(self.flow, self.camera, self.panel, parent, style=self.style,
                             dark_ready=self.dark_ready)
        self.sim_control = SimControl(self.faults, parent)
        simulated = REAL_DEVICES - real

        self.engine = QQmlApplicationEngine(parent)
        self.engine.addImageProvider("preview", JpegProvider(self.camera.latest_frame))
        self.engine.addImageProvider("collage", JpegProvider(self.bridge.collage_bytes))
        ctx = self.engine.rootContext()
        ctx.setContextProperty("bridge", self.bridge)
        ctx.setContextProperty("simControl", self.sim_control)
        ctx.setContextProperty("guideAssets", QUrl.fromLocalFile(str(assets_dir())).toString())
        ctx.setContextProperty("guideScenes", scenes())
        self.engine.load(QUrl.fromLocalFile(str(QML_DIR / "Main.qml")))
        if simulated:  # control window for simulated faults, not on the box
            self.engine.load(QUrl.fromLocalFile(str(QML_DIR / "SimControl.qml")))
        if len(self.engine.rootObjects()) < (2 if simulated else 1):
            raise RuntimeError("QML could not be loaded")
        self.window = self.engine.rootObjects()[0]
        self.window.setProperty("simulation", bool(simulated))

    def start(self) -> None:
        self.flow.start()

    def close(self) -> None:
        # Destroy the QML engine first so no QML binding outlives the objects it refers to
        from PyQt5 import sip
        if self.engine is not None:
            self.window = None
            sip.delete(self.engine)
            self.engine = None
        self.camera.close()
        self.printer.close()
        self.panel.close()
        if hasattr(self.storage, "close"):
            self.storage.close()


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    if args.sim:
        real = frozenset(args.real)
    else:  # the box: every device real, fullscreen
        real = frozenset(REAL_DEVICES)
        args.fullscreen = True

    # Qt imports only here so that the core stays importable without Qt
    from PyQt5.QtCore import QTimer
    from PyQt5.QtGui import QGuiApplication

    app = QGuiApplication(sys.argv[:1])
    app.setApplicationName("photobox")
    try:
        sim = SimApp(args.data, parent=app, real=real)
    except RuntimeError as exc:
        log.error("%s", exc)
        return 1
    if args.fullscreen:
        # On the box: no simulation bar, no mouse pointer (whatever the screen resolution)
        from PyQt5.QtCore import Qt
        from PyQt5.QtGui import QCursor
        sim.window.setProperty("simulation", False)
        app.setOverrideCursor(QCursor(Qt.BlankCursor))
        sim.window.showFullScreen()

    # Let Python handle SIGINT/SIGTERM while Qt's event loop runs
    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, lambda *_: app.quit())
    heartbeat = QTimer()
    heartbeat.timeout.connect(lambda: None)
    heartbeat.start(250)

    sim.start()
    try:
        result = app.exec_()
    finally:
        log.info("shutting down")
        sim.close()  # disconnects the camera cleanly
    if result == EXIT_DESKTOP:
        log.info("leaving to the desktop")
    return result


if __name__ == "__main__":
    sys.exit(main())
