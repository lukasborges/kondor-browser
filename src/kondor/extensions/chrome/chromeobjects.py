from dataclasses import dataclass

from PySide6.QtCore import QObject

from kondor.app.windows.windowmanager import WindowManager
from kondor.browser.tabs.tab import Tab
from kondor.browser.tabs.tabmodel import TabModel

WINDOW_ID_CURRENT = -2
TAB_ID_PROPERTY = "kondorChromeTabId"
WINDOW_ID_PROPERTY = "kondorChromeWindowId"


class ChromeError(Exception):
    pass


class ObjectIds:
    def __init__(self, property_name: str) -> None:
        self._property_name = property_name
        self._next = 1

    def id_of(self, item: QObject) -> int:
        value = item.property(self._property_name)
        if value is None:
            value = self._next
            self._next += 1
            item.setProperty(self._property_name, value)
        return int(value)


TAB_IDS = ObjectIds(TAB_ID_PROPERTY)
WINDOW_IDS = ObjectIds(WINDOW_ID_PROPERTY)


@dataclass(frozen=True)
class PlacedTab:
    window: QObject
    model: TabModel
    tab: Tab


def normal_windows() -> list[QObject]:
    windows = WindowManager.instance().windows()
    return [window for window in windows if not WindowManager.is_private_window(window)]


def model_of(window: QObject) -> TabModel | None:
    model = window.findChild(TabModel)
    return model if isinstance(model, TabModel) else None


def tabs_of(window: QObject) -> list[PlacedTab]:
    model = model_of(window)
    if model is None:
        return []
    return [PlacedTab(window, model, tab) for tab in model.all_tabs() if not tab.isPrivate]


def all_tabs() -> list[PlacedTab]:
    return [placed for window in normal_windows() for placed in tabs_of(window)]


def focused_window() -> QObject | None:
    return WindowManager.instance().window_for_request(False)


def find_window(window_id: int) -> QObject:
    if window_id == WINDOW_ID_CURRENT:
        window = focused_window()
        if window is not None:
            return window
    for window in normal_windows():
        if WINDOW_IDS.id_of(window) == window_id:
            return window
    raise ChromeError(f"No window with id: {window_id}.")


def find_tab(tab_id: int) -> PlacedTab:
    for placed in all_tabs():
        if TAB_IDS.id_of(placed.tab) == tab_id:
            return placed
    raise ChromeError(f"No tab with id: {tab_id}.")


def place_of(tab: Tab) -> PlacedTab:
    for placed in all_tabs():
        if placed.tab is tab:
            return placed
    raise ChromeError("This tab is not available to extensions.")
