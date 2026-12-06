"""End-to-end smoke test: the simulated photobox with QML, driven like an operator.

Runs offscreen. Screenshots of each state go to the pytest temp directory (or to
PHOTOBOX_SCREENSHOTS if set) for visual review.
"""

import os
import time
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if os.environ["QT_QPA_PLATFORM"] == "offscreen":
    # Without a display there may be no OpenGL (e.g. on the Pi): use Qt Quick's software renderer
    os.environ.setdefault("QT_QUICK_BACKEND", "software")

from PyQt5.QtCore import QCoreApplication  # noqa: E402
from PyQt5.QtGui import QGuiApplication  # noqa: E402

from photobox.app import SimApp, SimTiming  # noqa: E402


@pytest.fixture(scope="module")
def qapp():
    app = QGuiApplication.instance() or QGuiApplication(["test"])
    yield app


def wait_for(sim, predicate, timeout=10.0):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        QCoreApplication.processEvents()
        if predicate():
            return True
        time.sleep(0.01)
    raise AssertionError(f"timeout, state is {sim.flow.snapshot.state.value}")


def shot(sim, out_dir: Path, name: str):
    """Save a screenshot for visual review. Not available with the software renderer offscreen."""
    for _ in range(5):
        QCoreApplication.processEvents()
    image = sim.window.grabWindow()
    if not image.isNull():
        image.save(str(out_dir / f"{name}.png"))


def state(sim):
    return sim.bridge.state


def test_full_session_with_printer_error(qapp, tmp_path):
    out = Path(os.environ.get("PHOTOBOX_SCREENSHOTS", tmp_path))
    out.mkdir(parents=True, exist_ok=True)
    # Configuration on the simulated stick shortens the countdown (and tests the config path)
    stick = tmp_path / "data" / "stick"
    stick.mkdir(parents=True)
    (stick / "photobox.toml").write_text("[flow]\ncountdown_first = 1\ncountdown_next = 1\n")
    sim = SimApp(tmp_path / "data", SimTiming(device=0.05, print_seconds=0.2, preview_fps=20),
                 with_logging=False)
    try:
        sim.start()
        assert state(sim) == "startup"
        sim.bridge.pressButton(4)  # "Los" after the checklist
        wait_for(sim, lambda: state(sim) == "ready")
        shot(sim, out, "1-ready")

        sim.bridge.pressButton(1)
        wait_for(sim, lambda: state(sim) == "countdown")
        assert sim.bridge.countdown == 1
        wait_for(sim, lambda: sim.bridge.previewUrl != "image://preview/0")
        shot(sim, out, "2-countdown")

        wait_for(sim, lambda: state(sim) == "result", timeout=30)
        shot(sim, out, "3-result")
        saved = sorted(p.name for p in (stick / "DCIM" / "100PHOTO").iterdir())
        assert saved == [f"PBOX000{i}.JPG" for i in range(1, 6)]

        # Printer runs out of paper: error, fix, retry prints the same collage
        sim.faults.set("printer.no_paper", True)
        assert sim.bridge.labels[1] == "Drucken"
        sim.bridge.pressButton(2)
        wait_for(sim, lambda: state(sim) == "error")
        assert sim.bridge.errorTitle == "Kein Papier"
        shot(sim, out, "4-error")

        # Fix not done yet: the retry shows "Noch nicht behoben"
        sim.bridge.pressButton(4)
        wait_for(sim, lambda: state(sim) == "verifying")
        shot(sim, out, "5-verifying")
        wait_for(sim, lambda: state(sim) == "error")
        assert sim.bridge.notFixed
        shot(sim, out, "6-not-fixed")

        sim.faults.set("printer.no_paper", False)
        sim.bridge.pressButton(4)
        wait_for(sim, lambda: state(sim) == "fixed")
        shot(sim, out, "7-fixed")
        wait_for(sim, lambda: state(sim) == "ready")
        prints = list((tmp_path / "data" / "printer").glob("print-*.jpg"))
        assert len(prints) == 1
    finally:
        sim.close()


def test_session_with_motif_takes_three_photos(qapp, tmp_path):
    from PIL import Image

    stick = tmp_path / "data" / "stick"
    stick.mkdir(parents=True)
    Image.new("RGBA", (400, 250), (30, 200, 30, 255)).save(stick / "motiv.png")
    (stick / "photobox.toml").write_text(
        '[flow]\ncountdown_first = 1\ncountdown_next = 1\n[collage]\nmotif = "motiv.png"\n')
    sim = SimApp(tmp_path / "data", SimTiming(device=0.05, print_seconds=0.2, preview_fps=20),
                 with_logging=False)
    try:
        sim.start()
        assert sim.flow.snapshot.shots == 3
        sim.bridge.pressButton(4)
        wait_for(sim, lambda: state(sim) == "ready")
        sim.bridge.pressButton(1)
        wait_for(sim, lambda: state(sim) == "result", timeout=30)
        saved = sorted(p.name for p in (stick / "DCIM" / "100PHOTO").iterdir())
        assert saved == [f"PBOX000{i}.JPG" for i in range(1, 5)]  # 3 photos + collage
    finally:
        sim.close()
