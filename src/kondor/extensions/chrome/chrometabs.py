from fnmatch import fnmatchcase
from typing import Any

from PySide6.QtCore import QUrl

from kondor.app.windows import tabsearch
from kondor.browser.profile.profilemanager import ProfileManager
from kondor.extensions.chrome.chromeinfo import tab_info
from kondor.extensions.chrome.chromeobjects import (
    WINDOW_ID_CURRENT,
    WINDOW_IDS,
    ChromeError,
    PlacedTab,
    all_tabs,
    find_tab,
    find_window,
    focused_window,
    model_of,
    normal_windows,
)
from kondor.extensions.scripts.matchpatternglobs import match_pattern_as_globs

EQUAL_KEYS = ("active", "highlighted", "pinned", "status", "index", "title", "groupId")
CURRENT_WINDOW_KEYS = ("currentWindow", "lastFocusedWindow")


def mapping_argument(args: list[Any], index: int) -> dict[str, Any]:
    value = args[index] if index < len(args) else None
    return value if isinstance(value, dict) else {}


def id_list(value: Any) -> list[int]:
    values = value if isinstance(value, list) else [value]
    return [int(item) for item in values]


def wanted_window_id(criteria: dict[str, Any]) -> int | None:
    wanted = criteria.get("windowId")
    if wanted == WINDOW_ID_CURRENT or any(criteria.get(key) for key in CURRENT_WINDOW_KEYS):
        window = focused_window()
        return WINDOW_IDS.id_of(window) if window is not None else -1
    return int(wanted) if wanted is not None else None


def url_matches(url: str, patterns: Any) -> bool:
    if patterns is None:
        return True
    pattern_list = patterns if isinstance(patterns, list) else [patterns]
    globs = [glob for pattern in pattern_list for glob in match_pattern_as_globs(str(pattern))]
    return any(fnmatchcase(url, glob) for glob in globs)


def matches(info: dict[str, Any], criteria: dict[str, Any], window_id: int | None) -> bool:
    if window_id is not None and info["windowId"] != window_id:
        return False
    if any(key in criteria and info.get(key) != criteria[key] for key in EQUAL_KEYS):
        return False
    return url_matches(info["url"], criteria.get("url"))


def query(args: list[Any]) -> list[dict[str, Any]]:
    criteria = mapping_argument(args, 0)
    window_id = wanted_window_id(criteria)
    infos = [tab_info(placed) for placed in all_tabs()]
    return [info for info in infos if matches(info, criteria, window_id)]


def get(args: list[Any]) -> dict[str, Any]:
    return tab_info(find_tab(int(args[0])))


def get_current(args: list[Any]) -> None:
    return None


def target_window(properties: dict[str, Any]) -> Any:
    if "windowId" in properties:
        return find_window(int(properties["windowId"]))
    window = focused_window()
    if window is None:
        raise ChromeError("No window to open the tab in.")
    return window


def create(args: list[Any]) -> dict[str, Any]:
    properties = mapping_argument(args, 0)
    window = target_window(properties)
    model = model_of(window)
    if model is None:
        raise ChromeError("The window has no tabs.")
    url = QUrl(str(properties.get("url", "")))
    background = properties.get("active") is False
    tab = model.addTabWithProfile(ProfileManager.instance().defaultProfile(), url, background)
    return tab_info(PlacedTab(window, model, tab))


def tab_to_update(args: list[Any]) -> tuple[PlacedTab, dict[str, Any]]:
    if args and isinstance(args[0], dict):
        return find_tab(current_tab_id()), args[0]
    return find_tab(int(args[0])), mapping_argument(args, 1)


def current_tab_id() -> int:
    current = query([{"active": True, "currentWindow": True}])
    if not current:
        raise ChromeError("No active tab.")
    return int(current[0]["id"])


def apply_update(placed: PlacedTab, properties: dict[str, Any]) -> None:
    if "url" in properties:
        placed.tab.navigateTo(QUrl(str(properties["url"])))
    if properties.get("active") is True:
        placed.model.setCurrentIndex(placed.model.indexOfTab(placed.tab))
    if "pinned" in properties:
        placed.model.setPinned(placed.model.indexOfTab(placed.tab), bool(properties["pinned"]))


def update(args: list[Any]) -> dict[str, Any]:
    placed, properties = tab_to_update(args)
    apply_update(placed, properties)
    return tab_info(placed)


def remove(args: list[Any]) -> None:
    tabs = [find_tab(tab_id).tab for tab_id in id_list(args[0])]
    for tab in tabs:
        tabsearch.close_tab(normal_windows(), tab)


def reload(args: list[Any]) -> None:
    has_id = bool(args) and isinstance(args[0], int)
    find_tab(int(args[0]) if has_id else current_tab_id()).tab.reload()


TAB_HANDLERS = {
    "tabs.query": query,
    "tabs.get": get,
    "tabs.getCurrent": get_current,
    "tabs.create": create,
    "tabs.update": update,
    "tabs.remove": remove,
    "tabs.reload": reload,
}
