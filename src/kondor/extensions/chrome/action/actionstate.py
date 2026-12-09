import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from PySide6.QtCore import QUrl
from PySide6.QtGui import QColor

DEFAULT_BADGE_COLOR = [95, 99, 104, 255]
MESSAGE_PREFIX = "__MSG_"
COLOR_NAMES = ("color", "textColor")
Values = dict[str, Any]


@dataclass(frozen=True)
class Change:
    name: str
    tab_id: int | None
    value: Any


@dataclass
class ExtensionAction:
    extension_id: str
    folder: Path
    defaults: Values
    overrides: dict[int | None, Values] = field(default_factory=dict)

    def value(self, name: str, tab_id: int | None) -> Any:
        for scope in (tab_id, None):
            if name in self.overrides.get(scope, {}):
                return self.overrides[scope][name]
        return self.defaults.get(name)

    def apply(self, change: Change) -> None:
        scope = self.overrides.setdefault(change.tab_id, {})
        if change.value is None:
            scope.pop(change.name, None)
        else:
            scope[change.name] = change.value


def color_array(value: Any) -> list[int]:
    if isinstance(value, list):
        return [int(part) for part in value][:4]
    color = QColor(str(value))
    return [color.red(), color.green(), color.blue(), color.alpha()]


def css_color(value: Any) -> str:
    if not isinstance(value, list):
        return ""
    return str(QColor(*value).name(QColor.NameFormat.HexArgb))


def best_icon(icons: Any) -> str:
    if isinstance(icons, dict) and icons:
        return str(icons[max(icons, key=int)])
    return icons if isinstance(icons, str) else ""


def icon_url(folder: Path, path: str) -> str:
    root = folder.resolve()
    file = (root / path.lstrip("/")).resolve()
    if not path or not file.is_relative_to(root) or not file.is_file():
        return ""
    return str(QUrl.fromLocalFile(str(file)).toString())


def popup_url(extension_id: str, popup: Any) -> str:
    text = str(popup or "")
    if not text or "://" in text:
        return text
    return f"chrome-extension://{extension_id}/{text.lstrip('/')}"


def title_of(declared: Values, name: str) -> str:
    title = str(declared.get("default_title", ""))
    return name if not title or title.startswith(MESSAGE_PREFIX) else title


def declared_action(folder: Path) -> tuple[Values, Values] | None:
    try:
        manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None
    declared = manifest.get("action", manifest.get("browser_action"))
    return (manifest, declared) if isinstance(declared, dict) else None


def default_values(found: tuple[Values, Values], folder: Path, name: str) -> Values:
    manifest, declared = found
    icon = best_icon(declared.get("default_icon")) or best_icon(manifest.get("icons"))
    return {
        "title": title_of(declared, name),
        "name": name,
        "icon": icon_url(folder, icon),
        "popup": str(declared.get("default_popup", "")),
        "enabled": True,
    } | {"text": "", "color": DEFAULT_BADGE_COLOR}


def shown_badge(action: ExtensionAction, tab_id: int | None) -> Values:
    return {
        "badgeText": str(action.value("text", tab_id)),
        "badgeColor": css_color(action.value("color", tab_id)),
        "badgeTextColor": css_color(action.value("textColor", tab_id)),
    }


def shown(action: ExtensionAction, tab_id: int | None) -> Values:
    return {
        "id": action.extension_id,
        "title": str(action.value("title", tab_id)),
        "name": str(action.value("name", tab_id)),
        "iconSource": str(action.value("icon", tab_id)),
        "popupUrl": popup_url(action.extension_id, action.value("popup", tab_id)),
        "enabled": bool(action.value("enabled", tab_id)),
    } | shown_badge(action, tab_id)
