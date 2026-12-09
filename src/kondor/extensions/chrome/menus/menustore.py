import json
from pathlib import Path
from typing import Any

from PySide6.QtCore import QStandardPaths

from kondor.extensions.chrome.menus.menuentries import ExtensionMenu

STORE_NAME = "chrome-extension-menus.json"


def store_path() -> Path:
    data = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppDataLocation)
    return Path(data) / STORE_NAME


def stored() -> dict[str, Any]:
    try:
        menus = json.loads(store_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return menus if isinstance(menus, dict) else {}


def menu_from(extension_id: str, saved: Any) -> ExtensionMenu:
    saved = saved if isinstance(saved, dict) else {}
    items = saved.get("items")
    return ExtensionMenu(
        extension_id, str(saved.get("name", "")), dict(items) if isinstance(items, dict) else {}
    )


def load_menus() -> dict[str, ExtensionMenu]:
    return {str(key): menu_from(str(key), saved) for key, saved in stored().items()}


def save_menus(menus: dict[str, ExtensionMenu]) -> None:
    saved = {key: {"name": menu.name, "items": menu.items} for key, menu in menus.items()}
    path = store_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(saved, indent=2), encoding="utf-8")
