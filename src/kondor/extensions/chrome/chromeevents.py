from collections.abc import Callable
from typing import Any

import shiboken6
from PySide6.QtCore import QObject
from PySide6.QtQuick import QQuickWindow

from kondor.app.windows.windowmanager import WindowManager
from kondor.browser.tabs.tab import Tab
from kondor.browser.tabs.tabmodel import TabModel
from kondor.extensions.chrome.chromeinfo import tab_info, window_info
from kondor.extensions.chrome.chromeobjects import (
    TAB_IDS,
    WINDOW_IDS,
    PlacedTab,
    model_of,
    normal_windows,
)
from kondor.extensions.chrome.tabextras.tabzoom import DEFAULT_FACTOR, ZOOM_SETTINGS

Emit = Callable[[str, list[Any]], None]
ZOOM_PRECISION = 0.0001
TAB_CHANGES: dict[str, Callable[[Tab], dict[str, Any]]] = {
    "urlChanged": lambda tab: {"url": tab.url.toString()},
    "titleChanged": lambda tab: {"title": tab.title},
    "loadingChanged": lambda tab: {"status": "loading" if tab.loading else "complete"},
    "pinnedChanged": lambda tab: {"pinned": tab.pinned},
}


def rows_of(model: TabModel, first: int, last: int) -> list[Tab]:
    return model.all_tabs()[first : last + 1]


class ChromeEvents(QObject):
    def __init__(self, emit: Emit, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._emit = emit
        self._windows: dict[int, QObject] = {}
        self._zooms: dict[int, float] = {}

    def start(self) -> None:
        WindowManager.instance().windowCountChanged.connect(self.sync_windows)
        for window in normal_windows():
            self.watch_window(window)

    def sync_windows(self) -> None:
        current = {WINDOW_IDS.id_of(window): window for window in normal_windows()}
        for window_id in [known for known in self._windows if known not in current]:
            del self._windows[window_id]
            self._emit("windows.onRemoved", [window_id])
        for window in [w for window_id, w in current.items() if window_id not in self._windows]:
            self.watch_window(window)
            self._emit("windows.onCreated", [window_info(window)])

    def watch_window(self, window: QObject) -> None:
        self._windows[WINDOW_IDS.id_of(window)] = window
        model = model_of(window)
        if isinstance(window, QQuickWindow):
            window.activeChanged.connect(lambda: self.focus_changed(window))
        if model is None:
            return
        self.watch_model(window, model)
        for tab in model.all_tabs():
            self.watch_tab(window, model, tab)

    def watch_model(self, window: QObject, model: TabModel) -> None:
        model.rowsInserted.connect(
            lambda _, first, last: self.tabs_inserted(window, rows_of(model, first, last))
        )
        model.rowsAboutToBeRemoved.connect(
            lambda _, first, last: self.tabs_removed(window, rows_of(model, first, last))
        )
        model.currentIndexChanged.connect(lambda: self.tab_activated(window, model))
        model.rowsMoved.connect(
            lambda _, first, _last, _parent, row: self.tab_moved(window, first, row)
        )

    def watch_tab(self, window: QObject, model: TabModel, tab: Tab) -> None:
        if tab.isPrivate:
            return
        placed = PlacedTab(window, model, tab)
        for signal_name, change in TAB_CHANGES.items():
            signal = getattr(tab, signal_name)
            signal.connect(lambda change=change: self.tab_updated(placed, change(tab)))
        self._zooms[TAB_IDS.id_of(tab)] = float(tab.zoomFactor)
        tab.zoomFactorChanged.connect(lambda: self.zoom_changed(tab))

    def tabs_inserted(self, window: QObject, tabs: list[Tab]) -> None:
        model = model_of(window)
        if model is None:
            return
        for tab in [tab for tab in tabs if not tab.isPrivate]:
            self.watch_tab(window, model, tab)
            self._emit("tabs.onCreated", [tab_info(PlacedTab(window, model, tab))])

    def tabs_removed(self, window: QObject, tabs: list[Tab]) -> None:
        details = {"windowId": WINDOW_IDS.id_of(window), "isWindowClosing": False}
        for tab in [tab for tab in tabs if not tab.isPrivate]:
            self._emit("tabs.onRemoved", [TAB_IDS.id_of(tab), details])

    def tab_updated(self, placed: PlacedTab, change: dict[str, Any]) -> None:
        if shiboken6.isValid(placed.tab) and placed.model.indexOfTab(placed.tab) >= 0:
            self._emit("tabs.onUpdated", [TAB_IDS.id_of(placed.tab), change, tab_info(placed)])

    def tab_activated(self, window: QObject, model: TabModel) -> None:
        tabs = model.all_tabs()
        index = model.currentIndex
        if 0 <= index < len(tabs) and not tabs[index].isPrivate:
            details = {"tabId": TAB_IDS.id_of(tabs[index]), "windowId": WINDOW_IDS.id_of(window)}
            self._emit("tabs.onActivated", [details])

    def tab_moved(self, window: QObject, source: int, row: int) -> None:
        model = model_of(window)
        target = row - 1 if row > source else row
        tab = model.all_tabs()[target] if model is not None else None
        if tab is not None and not tab.isPrivate:
            details = {"windowId": WINDOW_IDS.id_of(window), "fromIndex": source, "toIndex": target}
            self._emit("tabs.onMoved", [TAB_IDS.id_of(tab), details])

    def zoom_changed(self, tab: Tab) -> None:
        if not shiboken6.isValid(tab):
            return
        tab_id = TAB_IDS.id_of(tab)
        new, old = float(tab.zoomFactor), self._zooms.get(tab_id, DEFAULT_FACTOR)
        self._zooms[tab_id] = new
        if abs(new - old) > ZOOM_PRECISION:
            change = {"tabId": tab_id, "oldZoomFactor": old, "newZoomFactor": new}
            self._emit("tabs.onZoomChange", [change | {"zoomSettings": dict(ZOOM_SETTINGS)}])

    def focus_changed(self, window: QQuickWindow) -> None:
        if shiboken6.isValid(window) and window.isActive():
            self._emit("windows.onFocusChanged", [WINDOW_IDS.id_of(window)])
