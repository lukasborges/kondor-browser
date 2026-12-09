import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from PySide6.QtCore import QStandardPaths

STORE_NAME = "chrome-extension-sidepanels.json"
OPTION_KEYS = ("path", "enabled")


@dataclass
class PanelState:
    name: str
    options: dict[str, Any]
    by_tab: dict[int, dict[str, Any]] = field(default_factory=dict)

    def options_for(self, tab_id: int | None) -> dict[str, Any]:
        return self.options | self.by_tab.get(-1 if tab_id is None else tab_id, {})

    def change(self, wanted: dict[str, Any]) -> None:
        change = {key: wanted[key] for key in OPTION_KEYS if key in wanted}
        tab_id = wanted.get("tabId")
        if tab_id is None:
            self.options |= change
        else:
            self.by_tab[int(tab_id)] = self.by_tab.get(int(tab_id), {}) | change


def declared_path(folder: Path) -> str:
    try:
        manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return ""
    panel = manifest.get("side_panel") if isinstance(manifest, dict) else None
    return str(panel.get("default_path", "")) if isinstance(panel, dict) else ""


def panel_state(folder: Path, name: str) -> PanelState:
    return PanelState(name, {"path": declared_path(folder), "enabled": True})


def store_path() -> Path:
    data = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppDataLocation)
    return Path(data) / STORE_NAME


def load_opening_on_action() -> set[str]:
    try:
        saved = json.loads(store_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return set()
    return {str(extension_id) for extension_id in saved} if isinstance(saved, list) else set()


def save_opening_on_action(extension_ids: set[str]) -> None:
    path = store_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(sorted(extension_ids), indent=2), encoding="utf-8")
