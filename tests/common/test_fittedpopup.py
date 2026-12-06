import pytest
from PySide6.QtCore import QObject
from PySide6.QtQml import QQmlEngine
from pytestqt.qtbot import QtBot

from tests.qmlsupport import error_text, load_component

pytestmark = pytest.mark.no_qt_log

WINDOW_QML = """import QtQuick
import QtQuick.Controls
import Kondor
ApplicationWindow {
    visible: true
    width: %d; height: 400
    FittedPopup { objectName: "popup"; preferredWidth: 440 }
}
"""
NARROW_WIDTH = 360
WIDE_WIDTH = 900
PREFERRED_WIDTH = 440


def popup_width(qtbot: QtBot, engine: QQmlEngine, window_width: int) -> float:
    component = load_component(engine, WINDOW_QML % window_width)
    window = component.create()
    assert window is not None, error_text(component)
    qtbot.waitExposed(window)
    width = window.findChild(QObject, "popup").property("width")
    window.close()
    window.deleteLater()
    return float(width)


def test_keeps_its_preferred_width_in_a_wide_window(
    qtbot: QtBot, kondor_engine: QQmlEngine
) -> None:
    assert popup_width(qtbot, kondor_engine, WIDE_WIDTH) == PREFERRED_WIDTH


def test_shrinks_to_fit_a_narrow_window(qtbot: QtBot, kondor_engine: QQmlEngine) -> None:
    assert popup_width(qtbot, kondor_engine, NARROW_WIDTH) < NARROW_WIDTH
