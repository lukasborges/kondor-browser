import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from PySide6.QtCore import QStandardPaths

STORE_NAME = "chrome-extension-userscripts.json"
Scripts = dict[str, dict[str, Any]]
Worlds = dict[str, dict[str, Any]]


@dataclass
class UserScriptState:
    scripts: Scripts = field(default_factory=dict)
    worlds: Worlds = field(default_factory=dict)

    def as_json(self) -> dict[str, Any]:
        return {"scripts": self.scripts, "worlds": self.worlds}


def store_path() -> Path:
    data = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppDataLocation)
    return Path(data) / STORE_NAME


def stored() -> dict[str, Any]:
    try:
        saved = json.loads(store_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return saved if isinstance(saved, dict) else {}


def state_from(raw: Any) -> UserScriptState:
    raw = raw if isinstance(raw, dict) else {}
    scripts, worlds = raw.get("scripts"), raw.get("worlds")
    return UserScriptState(
        dict(scripts) if isinstance(scripts, dict) else {},
        dict(worlds) if isinstance(worlds, dict) else {},
    )


def load_states() -> dict[str, UserScriptState]:
    return {str(extension_id): state_from(raw) for extension_id, raw in stored().items()}


def save_states(states: dict[str, UserScriptState]) -> None:
    saved = {extension_id: state.as_json() for extension_id, state in states.items()}
    path = store_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(saved, indent=2), encoding="utf-8")
