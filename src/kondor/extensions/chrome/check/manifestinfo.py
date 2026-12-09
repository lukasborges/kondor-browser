import json
import re
from pathlib import Path
from typing import Any

MESSAGE = re.compile(r"__MSG_(\w+?)__")
ICON_SECTIONS = ("action", "browser_action", "page_action")


def read_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    return data if isinstance(data, dict) else {}


def load_manifest(folder: Path) -> dict[str, Any]:
    return read_json(folder / "manifest.json")


def message_of(entry: Any) -> str:
    return str(entry.get("message", "")) if isinstance(entry, dict) else ""


def locale_messages(folder: Path, manifest: dict[str, Any]) -> dict[str, str]:
    locale = str(manifest.get("default_locale", ""))
    path = folder / "_locales" / locale / "messages.json"
    if not locale or not path.is_file():
        return {}
    try:
        entries = read_json(path)
    except (ValueError, OSError):
        return {}
    return {str(key).lower(): message_of(entry) for key, entry in entries.items()}


def localized(text: str, messages: dict[str, str]) -> str:
    return MESSAGE.sub(lambda match: messages.get(match.group(1).lower(), match.group(0)), text)


def icon_size(key: str) -> int:
    return int(key) if key.isdigit() else 0


def largest_icon(icons: Any) -> str:
    if isinstance(icons, str):
        return icons
    if not isinstance(icons, dict) or not icons:
        return ""
    return str(icons[max(icons, key=lambda key: icon_size(str(key)))])


def default_icon(manifest: dict[str, Any]) -> str:
    for key in ICON_SECTIONS:
        section = manifest.get(key)
        if isinstance(section, dict) and section.get("default_icon"):
            return largest_icon(section["default_icon"])
    return ""


def icon_path(folder: Path, manifest: dict[str, Any]) -> Path | None:
    relative = largest_icon(manifest.get("icons")) or default_icon(manifest)
    path = (folder / relative.lstrip("/")).resolve()
    return path if relative and path.is_file() else None


def options_page(manifest: dict[str, Any]) -> str:
    options = manifest.get("options_ui")
    page = options.get("page", "") if isinstance(options, dict) else ""
    return str(page or manifest.get("options_page", ""))
