import re
from dataclasses import dataclass
from typing import Any

from kondor.extensions.chrome.netrules.rulecondition import Condition

ALLOW = "allow"
ALLOW_ALL_REQUESTS = "allowAllRequests"
BLOCK = "block"
UPGRADE_SCHEME = "upgradeScheme"
REDIRECT = "redirect"
MODIFY_HEADERS = "modifyHeaders"
ACTION_ORDER = (ALLOW, ALLOW_ALL_REQUESTS, BLOCK, UPGRADE_SCHEME, REDIRECT, MODIFY_HEADERS)
DEFAULT_PRIORITY = 1


@dataclass
class NetRule:
    extension_id: str
    ruleset_id: str
    id: int
    priority: int
    action: dict[str, Any]
    condition: Condition

    @property
    def kind(self) -> str:
        return str(self.action["type"])

    def rank(self) -> tuple[int, int]:
        return self.priority, -ACTION_ORDER.index(self.kind)


def is_usable(raw: Any) -> bool:
    if not isinstance(raw, dict) or not isinstance(raw.get("id"), int):
        return False
    action, condition = raw.get("action"), raw.get("condition", {})
    is_known = isinstance(action, dict) and action.get("type") in ACTION_ORDER
    return is_known and isinstance(condition, dict)


def compiles(condition: Condition) -> bool:
    try:
        return condition.pattern is not None
    except (re.error, RecursionError, OverflowError):
        return False


def rule_from(source: tuple[str, str], raw: Any) -> NetRule | None:
    if not is_usable(raw):
        return None
    condition = Condition(raw.get("condition", {}))
    if condition.raw.get("regexFilter") and not compiles(condition):
        return None
    priority = raw.get("priority", DEFAULT_PRIORITY)
    if not isinstance(priority, int) or priority < 1:
        return None
    return NetRule(*source, raw["id"], priority, raw["action"], condition)


def rules_from(source: tuple[str, str], raws: Any) -> list[NetRule]:
    raws = raws if isinstance(raws, list) else []
    rules = [rule_from(source, raw) for raw in raws]
    return [rule for rule in rules if rule is not None]
