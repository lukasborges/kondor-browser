import json
from pathlib import Path
from typing import Any

from PySide6.QtCore import QStandardPaths

STORE_NAME = "chrome-extension-scripts.json"
KEPT_ACROSS_SESSIONS = "persistAcrossSessions"
Scripts = dict[str, dict[str, Any]]


def store_path() -> Path:
    data = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppDataLocation)
    return Path(data) / STORE_NAME


def stored() -> dict[str, Any]:
    try:
        scripts = json.loads(store_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return scripts if isinstance(scripts, dict) else {}


def load_scripts() -> dict[str, Scripts]:
    return {
        str(extension_id): dict(scripts)
        for extension_id, scripts in stored().items()
        if isinstance(scripts, dict)
    }


def kept(scripts: Scripts) -> Scripts:
    return {key: script for key, script in scripts.items() if script[KEPT_ACROSS_SESSIONS]}


def save_scripts(registered: dict[str, Scripts]) -> None:
    saved = {extension_id: kept(scripts) for extension_id, scripts in registered.items()}
    path = store_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(saved, indent=2), encoding="utf-8")
