from typing import Any

from PySide6.QtCore import QObject
from PySide6.QtGui import QWindow

from kondor.extensions.chrome.chromeobjects import (
    TAB_IDS,
    WINDOW_IDS,
    PlacedTab,
    focused_window,
    tabs_of,
)
from kondor.extensions.chrome.groups.chrometabgroups import group_id_of

WINDOW_STATES = {
    QWindow.Visibility.Maximized: "maximized",
    QWindow.Visibility.Minimized: "minimized",
    QWindow.Visibility.FullScreen: "fullscreen",
}


def tab_place(placed: PlacedTab) -> dict[str, Any]:
    index = placed.model.indexOfTab(placed.tab)
    active = index == placed.model.currentIndex
    return {
        "id": TAB_IDS.id_of(placed.tab),
        "index": index,
        "windowId": WINDOW_IDS.id_of(placed.window),
        "active": active,
        "highlighted": active,
        "selected": active,
    }


def tab_page(placed: PlacedTab) -> dict[str, Any]:
    tab = placed.tab
    return {
        "url": tab.url.toString(),
        "title": tab.title,
        "favIconUrl": tab.iconUrl.toString(),
        "status": "loading" if tab.loading else "complete",
    }


def tab_flags(placed: PlacedTab) -> dict[str, Any]:
    return {
        "pinned": placed.tab.pinned,
        "incognito": False,
        "audible": False,
        "discarded": False,
        "autoDiscardable": True,
        "groupId": group_id_of(placed.tab.group),
        "mutedInfo": {"muted": False},
    }


def tab_info(placed: PlacedTab) -> dict[str, Any]:
    return tab_place(placed) | tab_page(placed) | tab_flags(placed)


def window_state(window: QObject) -> str:
    if not isinstance(window, QWindow):
        return "normal"
    return WINDOW_STATES.get(window.visibility(), "normal")


def window_geometry(window: QObject) -> dict[str, int]:
    if not isinstance(window, QWindow):
        return {}
    return {
        "left": window.x(),
        "top": window.y(),
        "width": window.width(),
        "height": window.height(),
    }


def window_basics(window: QObject) -> dict[str, Any]:
    return {
        "id": WINDOW_IDS.id_of(window),
        "focused": window is focused_window(),
        "incognito": False,
        "alwaysOnTop": False,
        "type": "normal",
        "state": window_state(window),
    }


def window_info(window: QObject, populate: bool = False) -> dict[str, Any]:
    info = window_basics(window) | window_geometry(window)
    if populate:
        info["tabs"] = [tab_info(placed) for placed in tabs_of(window)]
    return info
