import pytest
from PySide6.QtCore import QObject

from kondor.extensions.chrome.chromeobjects import ChromeError
from tests.extensions.chrome.tabextras.tabwindow import call, model_of, tab_ids, urls, window

pytestmark = pytest.mark.no_qt_log
__all__ = ["window"]


def test_duplicate_opens_the_same_page_next_to_the_tab(window: QObject) -> None:
    first = tab_ids(window)[0]
    copy = call("tabs.duplicate", first)
    assert copy["index"] == 1 and copy["url"] == "https://a.example/"
    assert urls(window)[:2] == ["https://a.example/", "https://a.example/"]


def test_move_to_an_index_and_to_the_end(window: QObject) -> None:
    first, second, third = tab_ids(window)
    assert call("tabs.move", third, {"index": 0})["index"] == 0
    moved = call("tabs.move", [third, first], {"index": -1})
    assert [tab["index"] for tab in moved] == [1, 2]
    assert tab_ids(window) == [second, third, first]


def test_moving_to_another_window_is_refused(window: QObject) -> None:
    with pytest.raises(ChromeError, match="another window"):
        call("tabs.move", tab_ids(window)[0], {"index": 0, "windowId": 999})


def test_go_back_without_history_is_refused(window: QObject) -> None:
    with pytest.raises(ChromeError, match="history"):
        call("tabs.goBack", tab_ids(window)[0])


def test_go_back_asks_the_tab_to_go_back(window: QObject) -> None:
    tab = model_of(window).all_tabs()[0]
    tab.setCanGoBack(True)
    asked: list[bool] = []
    tab.backRequested.connect(lambda: asked.append(True))
    call("tabs.goBack", tab_ids(window)[0])
    assert asked == [True]
