from typing import Any

import shiboken6
from PySide6.QtCore import QObject, QTimer, Signal

from kondor.browser.profile.profilemanager import ProfileManager
from kondor.browser.tabs.tab import Tab
from kondor.extensions.chrome.chromeobjects import (
    TAB_IDS,
    ChromeError,
    focused_window,
    model_of,
    place_of,
)
from kondor.extensions.chrome.identity.authflowdetails import (
    INTERACTION_REQUIRED,
    PAGE_NOT_LOADED,
    USER_CLOSED,
    AuthFlowDetails,
)
from kondor.extensions.chrome.navigation.chromenavigation import ABORTED, ChromeNavigation


def close_tab(tab: Tab) -> None:
    if not shiboken6.isValid(tab):
        return
    try:
        placed = place_of(tab)
    except ChromeError:
        return
    placed.model.closeTabObject(tab)


def open_tab(details: AuthFlowDetails) -> Tab:
    window = focused_window()
    model = model_of(window) if window is not None else None
    if model is None:
        raise ChromeError("No window to open the authorization page in.")
    profile = ProfileManager.instance().defaultProfile()
    tab: Tab = model.addTabWithProfile(profile, details.url, not details.interactive)
    return tab


class WebAuthFlow(QObject):
    ended = Signal(dict)

    def __init__(self, flow_id: int, details: AuthFlowDetails, parent: QObject | None = None):
        super().__init__(parent)
        self.flow_id = flow_id
        self.details = details
        self._tab: Tab | None = None
        self._is_over = False
        self._deadline = QTimer(self)
        self._deadline.setSingleShot(True)
        self._deadline.timeout.connect(lambda: self.fail(INTERACTION_REQUIRED))

    def start(self) -> None:
        self._tab = open_tab(self.details)
        self._tab.urlChanged.connect(self.tab_url_changed)
        self._tab.destroyed.connect(self.tab_closed)
        ChromeNavigation.instance().happened.connect(self.navigated)
        if not self.details.interactive and not self.details.abort_on_load:
            self._deadline.start(self.details.timeout_ms)

    def is_own_tab(self, tab_id: Any) -> bool:
        tab = self._tab
        return tab is not None and shiboken6.isValid(tab) and TAB_IDS.id_of(tab) == tab_id

    def tab_url_changed(self) -> None:
        if self._tab is not None and shiboken6.isValid(self._tab):
            self.check_url(self._tab.url.toString())

    def navigated(self, name: str, details: dict[str, Any]) -> None:
        if not self.is_own_tab(details.get("tabId")) or self.check_url(str(details.get("url"))):
            return
        if name == "onCompleted" and self.details.waits_for_load():
            self._deadline.start(self.details.timeout_ms)
        if name == "onErrorOccurred" and details.get("error") != ABORTED:
            self.fail(PAGE_NOT_LOADED)

    def check_url(self, url: str) -> bool:
        if not self.details.is_redirect(url):
            return False
        self.finish({"url": url})
        return True

    def tab_closed(self) -> None:
        self._tab = None
        self.fail(USER_CLOSED)

    def fail(self, error: str) -> None:
        self.finish({"error": error})

    def finish(self, result: dict[str, Any]) -> None:
        if self._is_over:
            return
        self._is_over = True
        self._deadline.stop()
        ChromeNavigation.instance().happened.disconnect(self.navigated)
        if self._tab is not None:
            self.let_go_of(self._tab)
        self.ended.emit(result)

    def let_go_of(self, tab: Tab) -> None:
        tab.urlChanged.disconnect(self.tab_url_changed)
        tab.destroyed.disconnect(self.tab_closed)
        QTimer.singleShot(0, tab, lambda: close_tab(tab))
