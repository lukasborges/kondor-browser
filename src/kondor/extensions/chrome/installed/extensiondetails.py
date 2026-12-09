import re
from pathlib import Path
from typing import Any

from PySide6.QtCore import QUrl
from PySide6.QtWebEngineCore import QWebEngineExtensionInfo

from kondor.extensions.chrome.installed.extensionid import manifest_of
from kondor.extensions.chrome.wrap.localemessages import default_locale_of, messages_for

MESSAGE_PATTERN = re.compile(r"^__MSG_(\w+)__$")


def localized(folder: Path, raw: Any) -> str:
    text = str(raw or "")
    match = MESSAGE_PATTERN.match(text)
    if match is None:
        return text
    messages = messages_for(folder, default_locale_of(folder))
    entry = messages.get(match.group(1).lower(), {})
    return str(entry.get("message", text))


def icon_size(size: Any) -> int:
    try:
        return int(size)
    except (TypeError, ValueError):
        return 0


def largest_icon(folder: Path, manifest: dict[str, Any]) -> str:
    icons = manifest.get("icons")
    if not isinstance(icons, dict) or not icons:
        return ""
    largest = max(icons, key=icon_size)
    path = folder / str(icons[largest]).lstrip("/")
    return QUrl.fromLocalFile(str(path)).toString() if path.is_file() else ""


def options_page(manifest: dict[str, Any]) -> str:
    page = manifest.get("options_page")
    options_ui = manifest.get("options_ui")
    if not page and isinstance(options_ui, dict):
        page = options_ui.get("page")
    return str(page or "").lstrip("/")


def options_url(extension_id: str, manifest: dict[str, Any]) -> str:
    page = options_page(manifest)
    return f"chrome-extension://{extension_id}/{page}" if page else ""


def names_from(
    info: QWebEngineExtensionInfo | None, folder: Path, manifest: dict[str, Any]
) -> dict[str, str]:
    if info is not None:
        return {"name": info.name(), "description": info.description()}
    return {
        "name": localized(folder, manifest.get("name")),
        "description": localized(folder, manifest.get("description")),
    }


def describe(
    extension_id: str, folder: Path, info: QWebEngineExtensionInfo | None
) -> dict[str, Any]:
    loaded_folder = Path(info.path()) if info is not None else folder
    manifest = manifest_of(folder)
    return names_from(info, folder, manifest) | {
        "id": extension_id,
        "version": str(manifest.get("version", "")),
        "iconSource": largest_icon(loaded_folder, manifest),
        "optionsUrl": options_url(extension_id, manifest),
    }
