from typing import Any

from kondor.extensions.chrome.chromeobjects import (
    WINDOW_IDS,
    ChromeError,
    PlacedTab,
    find_tab,
)
from kondor.extensions.chrome.groups.chrometabgroups import (
    PlacedGroup,
    all_groups,
    find_group,
    group_id_of,
    group_info,
    kondor_color,
)

MATCHED_KEYS = ("title", "color", "collapsed", "windowId")


def mapping_at(args: list[Any], index: int) -> dict[str, Any]:
    value = args[index] if index < len(args) else None
    return value if isinstance(value, dict) else {}


def tab_ids_of(value: Any) -> list[int]:
    values = value if isinstance(value, list) else [value]
    return [int(item) for item in values]


def get(args: list[Any]) -> dict[str, Any]:
    return group_info(find_group(int(args[0])))


def query(args: list[Any]) -> list[dict[str, Any]]:
    criteria = mapping_at(args, 0)
    infos = [group_info(placed) for placed in all_groups()]
    keys = [key for key in MATCHED_KEYS if key in criteria]
    return [info for info in infos if all(info[key] == criteria[key] for key in keys)]


def apply_group_update(placed: PlacedGroup, properties: dict[str, Any]) -> None:
    if "title" in properties:
        placed.group.setName(str(properties["title"]))
    if "color" in properties:
        placed.group.setColor(kondor_color(str(properties["color"])))
    if "collapsed" in properties:
        placed.model.setGroupCollapsed(placed.group, bool(properties["collapsed"]))


def update(args: list[Any]) -> dict[str, Any]:
    placed = find_group(int(args[0]))
    apply_group_update(placed, mapping_at(args, 1))
    return group_info(placed)


def move(args: list[Any]) -> dict[str, Any]:
    placed = find_group(int(args[0]))
    index = int(mapping_at(args, 1).get("index", -1))
    placed.model.moveGroup(placed.group, index if index >= 0 else placed.model.rowCount())
    return group_info(placed)


def same_window(tabs: list[PlacedTab], window_id: int | None) -> PlacedTab:
    first = tabs[0]
    wanted = WINDOW_IDS.id_of(first.window) if window_id is None else window_id
    if any(WINDOW_IDS.id_of(placed.window) != wanted for placed in tabs):
        raise ChromeError("Kondor cannot move tabs between windows into a group.")
    return first


def new_group(tabs: list[PlacedTab], options: dict[str, Any]) -> PlacedGroup:
    window_id = mapping_at([options.get("createProperties")], 0).get("windowId")
    first = same_window(tabs, None if window_id is None else int(window_id))
    group = first.model.newGroupForTab(first.model.indexOfTab(first.tab))
    if group is None:
        raise ChromeError("Pinned tabs cannot be grouped.")
    return PlacedGroup(first.window, first.model, group)


def group_tabs(args: list[Any]) -> int:
    options = mapping_at(args, 0)
    tabs = [find_tab(tab_id) for tab_id in tab_ids_of(options.get("tabIds"))]
    if not tabs:
        raise ChromeError("No tabs to group.")
    if "groupId" in options:
        return add_to(find_group(int(options["groupId"])), tabs)
    return add_to(new_group(tabs, options), tabs[1:])


def add_to(target: PlacedGroup, tabs: list[PlacedTab]) -> int:
    if tabs:
        same_window(tabs, WINDOW_IDS.id_of(target.window))
    for placed in tabs:
        target.model.addTabToGroup(target.model.indexOfTab(placed.tab), target.group)
    return group_id_of(target.group)


def ungroup(args: list[Any]) -> None:
    for tab_id in tab_ids_of(args[0]):
        placed = find_tab(tab_id)
        placed.model.removeTabFromGroup(placed.model.indexOfTab(placed.tab))


GROUP_HANDLERS = {
    "tabGroups.get": get,
    "tabGroups.query": query,
    "tabGroups.update": update,
    "tabGroups.move": move,
    "tabs.group": group_tabs,
    "tabs.ungroup": ungroup,
}
