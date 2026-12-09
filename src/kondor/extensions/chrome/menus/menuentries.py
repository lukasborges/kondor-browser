from dataclasses import dataclass, field
from typing import Any

from kondor.extensions.chrome.chrometabs import url_matches

MENU_ACTION = "extensionMenu"
KEY_SEPARATOR = "\n"
PAGE_CONTEXT = "page"
EVERY_CONTEXT = "all"
CONTEXT_KEYS = {"link": "linkUrl", "selection": "selectionText", "editable": "editable"}
TOGGLE_TYPES = ("checkbox", "radio")
SELECTION_PLACEHOLDER = "%s"
Item = dict[str, Any]


@dataclass
class ExtensionMenu:
    extension_id: str
    name: str = ""
    items: dict[str, Item] = field(default_factory=dict)


def item_key(item_id: Any) -> str:
    return str(item_id)


def shown_contexts(shown: Item) -> set[str]:
    found = {name for name, key in CONTEXT_KEYS.items() if shown.get(key)}
    if shown.get("mediaType"):
        found.add(str(shown["mediaType"]))
    return found or {PAGE_CONTEXT}


def contexts_of(menu: ExtensionMenu, item: Item) -> set[str]:
    parent = menu.items.get(item_key(item.get("parentId")))
    if "contexts" in item or parent is None:
        return set(item.get("contexts", [PAGE_CONTEXT]))
    return contexts_of(menu, parent)


def target_url(shown: Item) -> str:
    return str(shown.get("srcUrl") or shown.get("linkUrl") or "")


def applies(menu: ExtensionMenu, item: Item, shown: Item) -> bool:
    contexts = contexts_of(menu, item)
    if item.get("visible") is False:
        return False
    if EVERY_CONTEXT not in contexts and not contexts & shown_contexts(shown):
        return False
    is_document = url_matches(str(shown.get("pageUrl", "")), item.get("documentUrlPatterns"))
    return is_document and url_matches(target_url(shown), item.get("targetUrlPatterns"))


def title_of(item: Item, shown: Item) -> str:
    selection = str(shown.get("selectionText", ""))
    return str(item.get("title", "")).replace(SELECTION_PLACEHOLDER, selection)


def children_of(menu: ExtensionMenu, parent_id: Any, shown: Item) -> list[Item]:
    children = [item for item in menu.items.values() if item.get("parentId") == parent_id]
    return [entry_for(menu, item, shown) for item in children if applies(menu, item, shown)]


def entry_for(menu: ExtensionMenu, item: Item, shown: Item) -> Item:
    if item.get("type") == "separator":
        return {"separator": True}
    entry: Item = {"text": title_of(item, shown), "enabled": item.get("enabled") is not False}
    children = children_of(menu, item["id"], shown)
    if children:
        return entry | {"submenu": children}
    is_toggle = item.get("type") in TOGGLE_TYPES
    key = menu.extension_id + KEY_SEPARATOR + item_key(item["id"])
    toggle = {"checkable": is_toggle, "checked": is_toggle and bool(item.get("checked"))}
    return entry | toggle | {"action": MENU_ACTION, "data": key}


def entries_of(menu: ExtensionMenu, shown: Item) -> list[Item]:
    entries = children_of(menu, None, shown)
    if len(entries) > 1:
        return [{"text": menu.name, "enabled": True, "submenu": entries}]
    return entries


def click_details(shown: Item) -> Item:
    details = {key: value for key, value in shown.items() if value not in ("", None)}
    return details | {"editable": bool(shown.get("editable")), "frameId": 0}


def click_info(item: Item, shown: Item) -> Item:
    info = click_details(shown) | {"menuItemId": item["id"]}
    if item.get("parentId") is not None:
        info["parentMenuItemId"] = item["parentId"]
    if item.get("type") in TOGGLE_TYPES:
        info |= {"wasChecked": bool(item.get("checked")), "checked": not item.get("checked")}
    return info
