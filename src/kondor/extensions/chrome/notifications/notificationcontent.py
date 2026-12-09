import html
from pathlib import Path
from typing import Any

from kondor.extensions.chrome.action.actionstate import icon_url
from kondor.extensions.chrome.action.drawnicon import PNG_PREFIX, drawn_icon_url
from kondor.extensions.chrome.notifications.desktopnotifications import Content

CLICK_ACTION = "default"
BUTTON_ACTION = "button-"
STAYS_UNTIL_CLOSED_MS = 0
SERVER_DECIDES_MS = -1


def listed(options: dict[str, Any], key: str) -> list[dict[str, Any]]:
    values = options.get(key)
    values = values if isinstance(values, list) else []
    return [value for value in values if isinstance(value, dict)]


def item_line(item: dict[str, Any]) -> str:
    return f"{item.get('title', '')}: {item.get('message', '')}"


def body_of(options: dict[str, Any]) -> str:
    lines = [str(options.get("message", "")), str(options.get("contextMessage", ""))]
    lines += [item_line(item) for item in listed(options, "items")]
    return html.escape("\n".join(line for line in lines if line), quote=False)


def actions_of(options: dict[str, Any]) -> list[str]:
    actions = [CLICK_ACTION, ""]
    for index, button in enumerate(listed(options, "buttons")):
        actions += [f"{BUTTON_ACTION}{index}", str(button.get("title", ""))]
    return actions


def icon_of(options: dict[str, Any], folder: Path | None) -> str:
    icon = str(options.get("iconUrl", ""))
    if icon.startswith(PNG_PREFIX):
        return drawn_icon_url(icon) or ""
    return icon_url(folder, icon) if folder is not None and icon else ""


def content_of(options: dict[str, Any], folder: Path | None) -> Content:
    stays = bool(options.get("requireInteraction"))
    return Content(
        str(options.get("title", "")),
        body_of(options),
        icon_of(options, folder),
        actions_of(options),
        STAYS_UNTIL_CLOSED_MS if stays else SERVER_DECIDES_MS,
    )
