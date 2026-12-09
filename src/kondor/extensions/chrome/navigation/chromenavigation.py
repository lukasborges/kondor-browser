import time
from dataclasses import dataclass
from typing import Any, ClassVar

import shiboken6
from PySide6.QtCore import QObject, QTimer, QUrl, Signal, Slot

from kondor.browser.tabs.tab import Tab
from kondor.extensions.chrome.chromeobjects import TAB_IDS

TOP_FRAME_ID = 0
NO_PARENT_FRAME = -1
LOAD_SUCCEEDED = 2
LOAD_FAILED = 3
ABORTED = "net::ERR_ABORTED"
STARTED_BY = {"transitionType": "link", "transitionQualifiers": []}
SAME_DOCUMENT_SETTLE_MS = 100


@dataclass
class Load:
    count: int = 0
    url: str = ""
    loading: bool = False
    committed: bool = True


@dataclass(frozen=True)
class Move:
    tab: Tab
    before: str
    count: int


def is_watched(tab: QObject) -> bool:
    return isinstance(tab, Tab) and shiboken6.isValid(tab) and not tab.isPrivate


def main_frame(tab: Tab, url: str) -> dict[str, Any]:
    return {
        "tabId": TAB_IDS.id_of(tab),
        "frameId": TOP_FRAME_ID,
        "parentFrameId": NO_PARENT_FRAME,
        "url": url,
        "processId": -1,
        "frameType": "outermost_frame",
        "documentLifecycle": "active",
    }


def without_fragment(url: str) -> str:
    return url.split("#", 1)[0]


class ChromeNavigation(QObject):
    happened = Signal(str, dict)
    _instance: ClassVar["ChromeNavigation | None"] = None

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._loads: dict[int, Load] = {}

    @classmethod
    def instance(cls) -> "ChromeNavigation":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def load_of(self, tab: Tab) -> Load:
        return self._loads.setdefault(TAB_IDS.id_of(tab), Load())

    def load_count(self, tab: Tab) -> int:
        return self.load_of(tab).count

    def tell(self, name: str, tab: Tab, more: dict[str, Any] | None = None) -> None:
        details = main_frame(tab, self.load_of(tab).url) | {"timeStamp": time.time() * 1000}
        self.happened.emit(name, details | (more or {}))

    @Slot(QObject, QUrl)
    def loadStarted(self, tab: QObject, url: QUrl) -> None:
        if not is_watched(tab):
            return
        load = self.load_of(tab)
        self._loads[TAB_IDS.id_of(tab)] = Load(load.count + 1, url.toString(), True, False)
        self.tell("onBeforeNavigate", tab)

    def commit(self, tab: Tab) -> None:
        load = self.load_of(tab)
        if not load.committed:
            load.committed = True
            self.tell("onCommitted", tab, STARTED_BY)

    @Slot(QObject, int, str)
    def loadEnded(self, tab: QObject, status: int, error: str) -> None:
        if not is_watched(tab) or not self.load_of(tab).loading:
            return
        self.load_of(tab).loading = False
        if status == LOAD_SUCCEEDED:
            self.complete(tab)
        else:
            self.fail(tab, error if status == LOAD_FAILED and error else ABORTED)

    def complete(self, tab: Tab) -> None:
        self.commit(tab)
        self.tell("onDOMContentLoaded", tab)
        self.tell("onCompleted", tab)

    def fail(self, tab: Tab, error: str) -> None:
        self.load_of(tab).committed = True
        self.tell("onErrorOccurred", tab, {"error": error})

    @Slot(QObject, QUrl)
    def urlChanged(self, tab: QObject, url: QUrl) -> None:
        if not is_watched(tab):
            return
        load = self.load_of(tab)
        before, load.url = load.url, url.toString()
        if not load.loading and before not in ("", load.url):
            move = Move(tab, before, load.count)
            QTimer.singleShot(SAME_DOCUMENT_SETTLE_MS, self, lambda: self.moved_in_document(move))

    def moved_in_document(self, move: Move) -> None:
        if not is_watched(move.tab) or self.load_count(move.tab) != move.count:
            return
        only_fragment = without_fragment(move.before) == without_fragment(
            self.load_of(move.tab).url
        )
        name = "onReferenceFragmentUpdated" if only_fragment else "onHistoryStateUpdated"
        self.tell(name, move.tab, STARTED_BY)
