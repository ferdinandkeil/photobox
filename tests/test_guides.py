"""Guides: file lookup and every guide QML loads without errors (offscreen)."""

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QUICK_BACKEND", "software")

from PyQt5.QtCore import QUrl  # noqa: E402
from PyQt5.QtGui import QGuiApplication  # noqa: E402
from PyQt5.QtQml import QQmlComponent, QQmlEngine  # noqa: E402

from photobox.ui.guide_files import guide_names, guide_path  # noqa: E402


def test_guide_path_rejects_unknown_and_unsafe_names():
    assert guide_path("ink_cassette") is not None
    assert guide_path("") is None
    assert guide_path("does_not_exist") is None
    assert guide_path("../qml/Main") is None


@pytest.fixture(scope="module")
def engine():
    app = QGuiApplication.instance() or QGuiApplication(["test"])  # noqa: F841
    eng = QQmlEngine()
    eng.rootContext().setContextProperty("guideAssets", "file:///nonexistent")
    eng.rootContext().setContextProperty("guideScenes", {})
    yield eng


@pytest.mark.parametrize("name", guide_names())
def test_guide_loads(engine, name):
    component = QQmlComponent(engine, QUrl.fromLocalFile(str(guide_path(name))))
    obj = component.create()
    assert obj is not None, [e.toString() for e in component.errors()]
    assert obj.property("steps").toVariant()


def test_style_preview_screens_are_valid():
    from photobox.core.errors import CATALOG
    from photobox.core.flow import State
    from photobox.ui.style_preview import SCREENS
    states = {s.value for s in State}
    for state, _labels, error in SCREENS.values():
        assert state in states
        assert not error or error in CATALOG
