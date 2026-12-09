from dataclasses import dataclass
from typing import Any

from PySide6.QtCore import QObject

from kondor.browser.tabs.groups.tabgroup import GROUP_COLORS, TabGroup
from kondor.browser.tabs.tabmodel import TabModel
from kondor.extensions.chrome.chromeobjects import (
    WINDOW_IDS,
    ChromeError,
    ObjectIds,
    model_of,
    normal_windows,
)

GROUP_IDS = ObjectIds("kondorChromeGroupId")
TAB_GROUP_ID_NONE = -1
CHROME_COLORS = {"grey": "gray", "yellow": "orange", "pink": "red", "cyan": "blue"}
KONDOR_COLORS = {"gray": "grey"}


@dataclass(frozen=True)
class PlacedGroup:
    window: QObject
    model: TabModel
    group: TabGroup


def group_id_of(group: TabGroup | None) -> int:
    return GROUP_IDS.id_of(group) if group is not None else TAB_GROUP_ID_NONE


def groups_in(window: QObject) -> list[PlacedGroup]:
    model = model_of(window)
    if model is None:
        return []
    groups = {id(tab.group): tab.group for tab in model.all_tabs() if tab.group is not None}
    return [PlacedGroup(window, model, group) for group in groups.values()]


def all_groups() -> list[PlacedGroup]:
    return [placed for window in normal_windows() for placed in groups_in(window)]


def find_group(group_id: int) -> PlacedGroup:
    for placed in all_groups():
        if group_id_of(placed.group) == group_id:
            return placed
    raise ChromeError(f"No group with id: {group_id}.")


def group_info(placed: PlacedGroup) -> dict[str, Any]:
    color = placed.group.color
    return {
        "id": group_id_of(placed.group),
        "windowId": WINDOW_IDS.id_of(placed.window),
        "title": placed.group.name,
        "color": KONDOR_COLORS.get(color, color),
        "collapsed": placed.group.collapsed,
    }


def kondor_color(color: str) -> str:
    color = CHROME_COLORS.get(color, color)
    return color if color in GROUP_COLORS else GROUP_COLORS[0]
