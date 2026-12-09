from base64 import b64decode
from typing import Any

import pytest
from PySide6.QtCore import QObject
from PySide6.QtGui import QColor, QImage

from kondor.extensions.chrome.apievents.apievents import ChromeApiEvents
from kondor.extensions.chrome.tabextras.tabcapture import NOT_CAPTURED, TabCaptures
from tests.extensions.chrome.tabextras.tabwindow import call, model_of, window

pytestmark = pytest.mark.no_qt_log
__all__ = ["window"]
EXTENSION = "abcdefghijklmnopabcdefghijklmnop"
GRAB_WIDTH = 4


def grab_result() -> QObject:
    image = QImage(GRAB_WIDTH, 3, QImage.Format.Format_RGB32)
    image.fill(QColor("red"))
    result = QObject()
    result.setProperty("image", image)
    return result


@pytest.fixture
def heard(monkeypatch: pytest.MonkeyPatch) -> list[list[Any]]:
    monkeypatch.setattr(TabCaptures, "_instance", TabCaptures())
    events: list[list[Any]] = []
    ChromeApiEvents.instance().happened.connect(lambda *event: events.append(list(event)))
    return events


def test_capture_answers_the_active_tab_as_a_data_url(
    window: QObject, heard: list[list[Any]]
) -> None:
    tab = model_of(window).all_tabs()[model_of(window).currentIndex]
    tab.screenshotRequested.connect(lambda _: tab.setScreenshot(grab_result()))
    capture_id = call("tabs.kondorCapture", EXTENSION, {"format": "png"})
    extension_id, name, (answered_id, outcome) = heard[-1]
    assert (extension_id, name, answered_id) == (EXTENSION, "tabs.kondorCaptured", capture_id)
    assert outcome["dataUrl"].startswith("data:image/png;base64,")
    assert QImage.fromData(b64decode(outcome["dataUrl"].split(",")[1])).width() == GRAB_WIDTH


def test_capture_that_never_draws_fails(window: QObject, heard: list[list[Any]]) -> None:
    capture_id = call("tabs.kondorCapture", EXTENSION)
    TabCaptures.instance().fail(capture_id)
    assert heard[-1][2] == [capture_id, {"error": NOT_CAPTURED}]
