import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from PySide6.QtCore import QStandardPaths

STORE_NAME = "chrome-extension-netrules.json"


@dataclass
class Ruleset:
    id: str
    path: str
    enabled: bool


@dataclass
class SavedRules:
    enabled: list[str] | None = None
    disabled: dict[str, list[int]] = field(default_factory=dict)
    dynamic: list[dict[str, Any]] = field(default_factory=list)

    def as_json(self) -> dict[str, Any]:
        kept = {"disabledRules": self.disabled, "dynamicRules": self.dynamic}
        return kept if self.enabled is None else kept | {"enabledRulesets": self.enabled}


def manifest_of(folder: Path) -> dict[str, Any]:
    try:
        manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}
    return manifest if isinstance(manifest, dict) else {}


def ruleset_from(raw: Any) -> Ruleset | None:
    if not isinstance(raw, dict) or not raw.get("id") or not raw.get("path"):
        return None
    return Ruleset(str(raw["id"]), str(raw["path"]), bool(raw.get("enabled")))


def declared_rulesets(manifest: dict[str, Any]) -> list[Ruleset]:
    section = manifest.get("declarative_net_request")
    raws = section.get("rule_resources") if isinstance(section, dict) else []
    rulesets = [ruleset_from(raw) for raw in (raws if isinstance(raws, list) else [])]
    return [ruleset for ruleset in rulesets if ruleset is not None]


def ruleset_rules(folder: Path, ruleset: Ruleset) -> list[Any]:
    try:
        rules = json.loads((folder / ruleset.path.lstrip("/")).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return []
    return rules if isinstance(rules, list) else []


def store_path() -> Path:
    data = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppDataLocation)
    return Path(data) / STORE_NAME


def stored() -> dict[str, Any]:
    try:
        saved = json.loads(store_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return saved if isinstance(saved, dict) else {}


def saved_rules_from(raw: Any) -> SavedRules:
    raw = raw if isinstance(raw, dict) else {}
    enabled = raw.get("enabledRulesets")
    return SavedRules(
        [str(name) for name in enabled] if isinstance(enabled, list) else None,
        {str(key): list(ids) for key, ids in dict(raw.get("disabledRules") or {}).items()},
        list(raw.get("dynamicRules") or []),
    )


def load_saved(extension_id: str) -> SavedRules:
    return saved_rules_from(stored().get(extension_id))


def save(extension_id: str, saved: SavedRules) -> None:
    everything = stored() | {extension_id: saved.as_json()}
    path = store_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(everything, indent=2), encoding="utf-8")
