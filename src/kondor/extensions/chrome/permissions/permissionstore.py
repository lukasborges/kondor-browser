import json
from pathlib import Path
from typing import Any

from PySide6.QtCore import QStandardPaths

from kondor.extensions.chrome.permissions.permissionset import PermissionSet, asked

STORE_NAME = "chrome-extension-permissions.json"


def store_path() -> Path:
    data = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppDataLocation)
    return Path(data) / STORE_NAME


def stored() -> dict[str, Any]:
    try:
        granted = json.loads(store_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return granted if isinstance(granted, dict) else {}


def load_granted() -> dict[str, PermissionSet]:
    return {str(extension_id): asked(saved) for extension_id, saved in stored().items()}


def save_granted(granted: dict[str, PermissionSet]) -> None:
    saved = {key: held.as_chrome() for key, held in granted.items() if not held.is_empty()}
    path = store_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(saved, indent=2), encoding="utf-8")
