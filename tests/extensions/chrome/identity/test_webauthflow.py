from dataclasses import dataclass, field
from typing import Any

import pytest
import shiboken6
from PySide6.QtCore import QCoreApplication, QEvent, QObject, QUrl, Signal
from PySide6.QtTest import QTest

from kondor.extensions.chrome.apievents.apievents import ChromeApiEvents
from kondor.extensions.chrome.chromeobjects import TAB_IDS, ChromeError
from kondor.extensions.chrome.identity import webauthflow
from kondor.extensions.chrome.identity.authflowdetails import (
    INTERACTION_REQUIRED,
    PAGE_NOT_LOADED,
    USER_CLOSED,
    AuthFlowDetails,
)
from kondor.extensions.chrome.identity.webauthflows import (
    FLOW_ENDED_EVENT,
    FLOW_RUNNING,
    WebAuthFlows,
)
from kondor.extensions.chrome.navigation.chromenavigation import ABORTED, ChromeNavigation

pytestmark = pytest.mark.no_qt_log

EXTENSION = "abcdefghijklmnopabcdefghijklmnop"
AUTH_URL = QUrl("https://auth.example/authorize")
REDIRECT = f"https://{EXTENSION}.chromiumapp.org/cb?code=abc"


class FakeTab(QObject):
    urlChanged = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.url = AUTH_URL

    def go(self, url: str) -> None:
        self.url = QUrl(url)
        self.urlChanged.emit()


@dataclass
class Browser:
    flows: WebAuthFlows
    tab: FakeTab = field(default_factory=FakeTab)
    ended: list[list[Any]] = field(default_factory=list)
    opened: list[AuthFlowDetails] = field(default_factory=list)
    closed: list[QObject] = field(default_factory=list)

    def tell(self, name: str, more: dict[str, Any]) -> None:
        details = {"tabId": TAB_IDS.id_of(self.tab), "url": self.tab.url.toString()}
        ChromeNavigation.instance().happened.emit(name, details | more)

    def launch(self, details: AuthFlowDetails) -> int:
        return self.flows.launch(details)


@pytest.fixture
def browser(qapp: object, monkeypatch: pytest.MonkeyPatch) -> Browser:
    seen = Browser(WebAuthFlows())
    monkeypatch.setattr(
        webauthflow, "open_tab", lambda details: seen.opened.append(details) or seen.tab
    )
    monkeypatch.setattr(webauthflow, "close_tab", seen.closed.append)
    ChromeApiEvents.instance().happened.connect(lambda *event: seen.ended.append(list(event)))
    yield seen
    shiboken6.delete(seen.tab)
    QTest.qWait(0)
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    ChromeApiEvents.instance().happened.disconnect()


def interactive() -> AuthFlowDetails:
    return AuthFlowDetails(EXTENSION, AUTH_URL, interactive=True)


def result_of(browser: Browser) -> dict[str, Any]:
    assert len(browser.ended) == 1
    extension_id, event, args = browser.ended[0]
    assert (extension_id, event) == (EXTENSION, FLOW_ENDED_EVENT)
    return dict(args[1])


def settle(qapp: object, ms: int = 0) -> None:
    QTest.qWait(ms)


def test_redirect_ends_the_flow_with_the_full_url_and_closes_the_tab(
    browser: Browser, qapp: object
) -> None:
    flow_id = browser.launch(interactive())
    browser.tab.go(REDIRECT)
    settle(qapp)
    assert browser.ended[0][2][0] == flow_id
    assert result_of(browser) == {"url": REDIRECT}
    assert browser.closed == [browser.tab]


def test_redirect_seen_when_the_navigation_starts_is_enough(browser: Browser) -> None:
    browser.launch(interactive())
    browser.tell("onBeforeNavigate", {"url": REDIRECT})
    assert result_of(browser) == {"url": REDIRECT}


def test_closing_the_tab_means_no_approval(browser: Browser) -> None:
    browser.launch(interactive())
    browser.tab.destroyed.emit()
    assert result_of(browser) == {"error": USER_CLOSED}


def test_a_failed_load_ends_the_flow(browser: Browser) -> None:
    browser.launch(interactive())
    browser.tell("onErrorOccurred", {"error": ABORTED})
    assert browser.ended == []
    browser.tell("onErrorOccurred", {"error": "net::ERR_CONNECTION_REFUSED"})
    assert result_of(browser) == {"error": PAGE_NOT_LOADED}


def test_non_interactive_flow_gives_up_after_the_page_loads(browser: Browser, qapp: object) -> None:
    browser.launch(AuthFlowDetails(EXTENSION, AUTH_URL, timeout_ms=10))
    assert browser.opened[0].interactive is False
    settle(qapp, 50)
    assert browser.ended == []
    browser.tell("onCompleted", {})
    settle(qapp, 50)
    assert result_of(browser) == {"error": INTERACTION_REQUIRED}


def test_non_interactive_flow_without_abort_on_load_counts_from_the_start(
    browser: Browser, qapp: object
) -> None:
    browser.launch(AuthFlowDetails(EXTENSION, AUTH_URL, abort_on_load=False, timeout_ms=10))
    settle(qapp, 50)
    assert result_of(browser) == {"error": INTERACTION_REQUIRED}


def test_interactive_flow_waits_for_the_person(browser: Browser, qapp: object) -> None:
    browser.launch(interactive())
    browser.tell("onCompleted", {})
    settle(qapp, 1200)
    assert browser.ended == []


def test_one_flow_at_a_time_per_extension(browser: Browser) -> None:
    browser.launch(interactive())
    with pytest.raises(ChromeError, match=FLOW_RUNNING):
        browser.launch(interactive())
    browser.tab.go(REDIRECT)
    browser.tab = FakeTab()
    assert browser.launch(interactive()) > 0


def test_events_of_other_tabs_are_ignored(browser: Browser) -> None:
    browser.launch(interactive())
    other = {"tabId": TAB_IDS.id_of(FakeTab()), "url": REDIRECT}
    ChromeNavigation.instance().happened.emit("onBeforeNavigate", other)
    assert browser.ended == []
