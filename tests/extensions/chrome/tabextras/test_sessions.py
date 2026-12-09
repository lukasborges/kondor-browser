import pytest
from PySide6.QtCore import QObject

from kondor.extensions.chrome.chromeobjects import ChromeError
from tests.extensions.chrome.tabextras.tabwindow import call, model_of, urls, window

pytestmark = pytest.mark.no_qt_log
__all__ = ["window"]


def test_closed_tabs_are_listed_newest_first(window: QObject) -> None:
    model_of(window).closeTab(0)
    model_of(window).closeTab(0)
    sessions = call("sessions.getRecentlyClosed", {})
    assert [session["tab"]["url"] for session in sessions] == [
        "https://b.example/",
        "https://a.example/",
    ]
    assert call("sessions.getRecentlyClosed", {"maxResults": 1})[0]["tab"]["url"] == (
        "https://b.example/"
    )


def test_restore_reopens_the_chosen_tab(window: QObject) -> None:
    model_of(window).closeTab(0)
    model_of(window).closeTab(0)
    oldest = call("sessions.getRecentlyClosed", {})[1]["tab"]["sessionId"]
    restored = call("sessions.restore", oldest)
    assert restored["tab"]["url"] == "https://a.example/"
    assert "https://a.example/" in urls(window)
    assert len(call("sessions.getRecentlyClosed", {})) == 1


def test_restore_without_closed_tabs_is_refused(window: QObject) -> None:
    with pytest.raises(ChromeError, match="no recently closed"):
        call("sessions.restore")
    assert call("sessions.getDevices") == []
