from collections.abc import Callable, Mapping
from typing import Any

from PySide6.QtCore import QObject

from kondor.browser.tabs.closedtabs import ClosedTab
from kondor.extensions.chrome.chromeinfo import tab_info
from kondor.extensions.chrome.chromeobjects import (
    WINDOW_IDS,
    ChromeError,
    PlacedTab,
    model_of,
    normal_windows,
)
from kondor.extensions.chrome.chrometabs import mapping_argument

MAX_SESSION_RESULTS = 25
NOT_FOUND = "Could not find a closed tab with that session id."
NOTHING_CLOSED = "There are no recently closed tabs."
TOO_MANY = f"maxResults must be between 0 and {MAX_SESSION_RESULTS}."
CLOSED_TAB_DEFAULTS = {
    "active": False,
    "highlighted": False,
    "selected": False,
    "pinned": False,
    "incognito": False,
    "discarded": False,
    "autoDiscardable": True,
    "audible": False,
    "mutedInfo": {"muted": False},
    "groupId": -1,
    "favIconUrl": "",
}


def closed_entries() -> list[tuple[QObject, ClosedTab]]:
    found: list[tuple[QObject, ClosedTab]] = []
    for window in normal_windows():
        model = model_of(window)
        found += [(window, closed) for closed in (model.closed_tabs() if model else [])]
    return sorted(found, key=lambda entry: entry[1].closed_at, reverse=True)


def session_of(window: QObject, closed: ClosedTab) -> dict[str, Any]:
    tab = CLOSED_TAB_DEFAULTS | {
        "sessionId": str(closed.serial),
        "url": closed.url.toString(),
        "title": closed.title,
        "index": closed.index,
        "windowId": WINDOW_IDS.id_of(window),
    }
    return {"lastModified": int(closed.closed_at), "tab": tab}


def get_recently_closed(args: list[Any]) -> list[dict[str, Any]]:
    wanted = int(mapping_argument(args, 0).get("maxResults", MAX_SESSION_RESULTS))
    if not 0 <= wanted <= MAX_SESSION_RESULTS:
        raise ChromeError(TOO_MANY)
    return [session_of(window, closed) for window, closed in closed_entries()[:wanted]]


def chosen_entry(args: list[Any]) -> tuple[QObject, ClosedTab]:
    entries = closed_entries()
    if not args or args[0] is None:
        if not entries:
            raise ChromeError(NOTHING_CLOSED)
        return entries[0]
    found = [entry for entry in entries if str(entry[1].serial) == str(args[0])]
    if not found:
        raise ChromeError(NOT_FOUND)
    return found[0]


def restore(args: list[Any]) -> dict[str, Any]:
    window, closed = chosen_entry(args)
    model = model_of(window)
    tab = model.reopen_closed(closed.serial) if model is not None else None
    if model is None or tab is None:
        raise ChromeError(NOT_FOUND)
    return {"lastModified": int(closed.closed_at), "tab": tab_info(PlacedTab(window, model, tab))}


def get_devices(args: list[Any]) -> list[Any]:
    return []


SESSION_HANDLERS: Mapping[str, Callable[[list[Any]], Any]] = {
    "sessions.getRecentlyClosed": get_recently_closed,
    "sessions.restore": restore,
    "sessions.getDevices": get_devices,
}
