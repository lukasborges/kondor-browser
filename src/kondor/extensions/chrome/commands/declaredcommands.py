import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from PySide6.QtGui import QKeySequence

ACTION_COMMANDS = ("_execute_action", "_execute_browser_action")
PLATFORM_KEYS = ("linux", "default")
OTHER_PLATFORM_MODIFIERS = ("Command", "MacCtrl", "Search")
QT_KEY_NAMES = {
    "Comma": ",",
    "Period": ".",
    "PageUp": "PgUp",
    "PageDown": "PgDown",
    "Insert": "Ins",
    "Delete": "Del",
    "MediaNextTrack": "Media Next",
    "MediaPrevTrack": "Media Previous",
    "MediaPlayPause": "Media Play",
    "MediaStop": "Media Stop",
}


@dataclass(frozen=True)
class Command:
    extension_id: str
    name: str
    description: str
    shortcut: str
    sequence: str

    def as_chrome(self) -> dict[str, str]:
        return {"name": self.name, "description": self.description, "shortcut": self.shortcut}

    def as_shortcut(self) -> dict[str, str]:
        return {"extensionId": self.extension_id, "name": self.name, "sequence": self.sequence}


def suggested_key(declared: dict[str, Any]) -> str:
    suggested = declared.get("suggested_key")
    if isinstance(suggested, str):
        return suggested
    suggested = suggested if isinstance(suggested, dict) else {}
    return next((str(suggested[key]) for key in PLATFORM_KEYS if suggested.get(key)), "")


def qt_sequence(shortcut: str) -> str:
    keys = [key.strip() for key in shortcut.split("+")] if shortcut else []
    if not keys or any(key in OTHER_PLATFORM_MODIFIERS for key in keys):
        return ""
    sequence = "+".join(QT_KEY_NAMES.get(key, key) for key in keys)
    return "" if QKeySequence(sequence).isEmpty() else sequence


def command_from(extension_id: str, name: str, declared: Any) -> Command:
    declared = declared if isinstance(declared, dict) else {}
    shortcut = suggested_key(declared)
    sequence = qt_sequence(shortcut)
    description = str(declared.get("description", ""))
    return Command(extension_id, name, description, shortcut if sequence else "", sequence)


def manifest_commands(folder: Path) -> dict[str, Any]:
    try:
        manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}
    commands = manifest.get("commands") if isinstance(manifest, dict) else None
    return commands if isinstance(commands, dict) else {}


def declared_commands(extension_id: str, folder: Path) -> list[Command]:
    declared = manifest_commands(folder)
    return [command_from(extension_id, str(name), value) for name, value in declared.items()]
