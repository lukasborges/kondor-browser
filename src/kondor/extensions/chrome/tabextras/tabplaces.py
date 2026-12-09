from typing import Any

from kondor.extensions.chrome.chromeinfo import tab_info
from kondor.extensions.chrome.chromeobjects import (
    WINDOW_IDS,
    ChromeError,
    PlacedTab,
    find_tab,
)
from kondor.extensions.chrome.chrometabs import current_tab_id, id_list, mapping_argument

NO_WINDOW_MOVES = "Kondor cannot move a tab to another window."
LAST_POSITION = -1


def tab_or_current(args: list[Any]) -> PlacedTab:
    has_id = bool(args) and isinstance(args[0], int)
    return find_tab(int(args[0]) if has_id else current_tab_id())


def duplicate(args: list[Any]) -> dict[str, Any]:
    placed = find_tab(int(args[0]))
    index = placed.model.indexOfTab(placed.tab)
    placed.model.duplicateTab(index)
    copy = placed.model.all_tabs()[index + 1]
    return tab_info(PlacedTab(placed.window, placed.model, copy))


def checked_window(placed: PlacedTab, properties: dict[str, Any]) -> None:
    wanted = properties.get("windowId")
    if wanted is not None and int(wanted) != WINDOW_IDS.id_of(placed.window):
        raise ChromeError(NO_WINDOW_MOVES)


def move_one(placed: PlacedTab, target: int) -> PlacedTab:
    last = placed.model.rowCount() - 1
    position = last if target == LAST_POSITION else min(target, last)
    placed.model.moveTab(placed.model.indexOfTab(placed.tab), position)
    return placed


def move(args: list[Any]) -> dict[str, Any] | list[dict[str, Any]]:
    properties = mapping_argument(args, 1)
    target = int(properties.get("index", LAST_POSITION))
    moved = []
    for offset, tab_id in enumerate(id_list(args[0])):
        placed = find_tab(tab_id)
        checked_window(placed, properties)
        moved.append(move_one(placed, target if target == LAST_POSITION else target + offset))
    infos = [tab_info(placed) for placed in moved]
    return infos if isinstance(args[0], list) else infos[0]


def go_back(args: list[Any]) -> None:
    placed = tab_or_current(args)
    if not placed.tab.canGoBack:
        raise ChromeError("Cannot find a next page in history.")
    placed.tab.goBack()


def go_forward(args: list[Any]) -> None:
    placed = tab_or_current(args)
    if not placed.tab.canGoForward:
        raise ChromeError("Cannot find a next page in history.")
    placed.tab.goForward()
