from collections.abc import Callable, Mapping
from typing import Any

from kondor.extensions.chrome.action.actionstate import (
    COLOR_NAMES,
    Change,
    color_array,
    icon_url,
    popup_url,
)
from kondor.extensions.chrome.action.chromeactions import ChromeActions
from kondor.extensions.chrome.action.drawnicon import drawn_icon_url

ACTION_PREFIX = "action."
DETAIL_KEYS = {
    "Title": ("title", "title"),
    "BadgeText": ("text", "text"),
    "BadgeBackgroundColor": ("color", "color"),
    "BadgeTextColor": ("textColor", "color"),
    "Popup": ("popup", "popup"),
}
Handler = Callable[[list[Any]], Any]


def tab_id_of(details: Any) -> int | None:
    tab_id = details.get("tabId") if isinstance(details, dict) else details
    return None if tab_id is None else int(tab_id)


def stored_value(name: str, value: Any) -> Any:
    if value is None or name not in COLOR_NAMES:
        return value
    return color_array(value)


def setter(name: str, key: str) -> Handler:
    def handle(args: list[Any]) -> None:
        value = stored_value(name, args[1].get(key))
        ChromeActions.instance().change(str(args[0]), Change(name, tab_id_of(args[1]), value))

    return handle


def getter(name: str) -> Handler:
    def handle(args: list[Any]) -> Any:
        action = ChromeActions.instance().action_of(str(args[0]))
        value = action.value(name, tab_id_of(args[1] if len(args) > 1 else None))
        return popup_url(action.extension_id, value) if name == "popup" else value

    return handle


def enabler(is_enabled: bool) -> Handler:
    def handle(args: list[Any]) -> None:
        tab_id = tab_id_of(args[1] if len(args) > 1 else None)
        ChromeActions.instance().change(str(args[0]), Change("enabled", tab_id, is_enabled))

    return handle


def set_icon(args: list[Any]) -> None:
    actions = ChromeActions.instance()
    details = args[1]
    path = details.get("path")
    icon = icon_url(actions.action_of(str(args[0])).folder, str(path)) if path else None
    icon = icon or drawn_icon_url(str(details.get("dataUrl", "")))
    actions.change(str(args[0]), Change("icon", tab_id_of(details), icon))


def property_handlers() -> dict[str, Handler]:
    setters = {f"action.set{label}": setter(*keys) for label, keys in DETAIL_KEYS.items()}
    getters = {f"action.get{label}": getter(keys[0]) for label, keys in DETAIL_KEYS.items()}
    return setters | getters


ACTION_HANDLERS: Mapping[str, Handler] = {
    **property_handlers(),
    "action.setIcon": set_icon,
    "action.enable": enabler(True),
    "action.disable": enabler(False),
    "action.isEnabled": getter("enabled"),
    "action.getUserSettings": lambda args: {"isOnToolbar": True},
}
