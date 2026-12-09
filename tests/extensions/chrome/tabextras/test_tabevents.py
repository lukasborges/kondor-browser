from typing import Any

import pytest
from PySide6.QtCore import QObject

from kondor.extensions.chrome.chromeevents import ChromeEvents
from tests.extensions.chrome.tabextras.tabwindow import model_of, tab_ids, window

pytestmark = pytest.mark.no_qt_log
__all__ = ["window"]


def watched(window: QObject) -> list[tuple[str, list[Any]]]:
    heard: list[tuple[str, list[Any]]] = []
    events = ChromeEvents(lambda name, args: heard.append((name, args)), window)
    events.watch_window(window)
    return heard


def test_moving_a_tab_reports_where_it_went(window: QObject) -> None:
    heard = watched(window)
    third = tab_ids(window)[2]
    model_of(window).moveTab(2, 0)
    moved = [args for name, args in heard if name == "tabs.onMoved"]
    assert moved == [[third, {"windowId": moved[0][1]["windowId"], "fromIndex": 2, "toIndex": 0}]]


def test_zoom_change_reports_old_and_new_factor(window: QObject) -> None:
    heard = watched(window)
    model_of(window).all_tabs()[0].setZoomFactor(1.5)
    changes = [args[0] for name, args in heard if name == "tabs.onZoomChange"]
    assert changes[0]["tabId"] == tab_ids(window)[0]
    assert (changes[0]["oldZoomFactor"], changes[0]["newZoomFactor"]) == (1.0, 1.5)
