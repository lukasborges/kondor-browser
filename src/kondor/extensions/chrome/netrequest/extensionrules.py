from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from kondor.extensions.chrome.chromeobjects import ChromeError
from kondor.extensions.chrome.netrequest import rulestore
from kondor.extensions.chrome.netrequest.rulestore import Ruleset, SavedRules
from kondor.extensions.chrome.netrules.netrule import NetRule, rule_from, rules_from
from kondor.extensions.chrome.netrules.ruleindex import RuleIndex

DYNAMIC = "_dynamic"
SESSION = "_session"
MAX_DYNAMIC_RULES = 30000
MAX_SESSION_RULES = 5000
MAX_REGEX_RULES = 1000
MAX_ENABLED_RULESETS = 50


def checked_rule(source: tuple[str, str], raw: Any) -> NetRule:
    rule = rule_from(source, raw)
    if rule is None:
        rule_id = raw.get("id") if isinstance(raw, dict) else None
        raise ChromeError(f"Rule with id {rule_id} is invalid.")
    return rule


def unique(rules: list[NetRule]) -> list[NetRule]:
    seen: set[int] = set()
    for rule in rules:
        if rule.id in seen:
            raise ChromeError(f"Rule with id {rule.id} does not have a unique ID.")
        seen.add(rule.id)
    return rules


def changed_rules(kept: list[dict[str, Any]], options: dict[str, Any]) -> list[dict[str, Any]]:
    removed = set(options.get("removeRuleIds") or [])
    return [raw for raw in kept if raw.get("id") not in removed] + list(
        options.get("addRules") or []
    )


def regex_count(rules: list[NetRule]) -> int:
    return sum(1 for rule in rules if rule.condition.raw.get("regexFilter"))


@dataclass
class ExtensionRules:
    extension_id: str
    folder: Path
    rulesets: list[Ruleset]
    saved: SavedRules
    session: list[dict[str, Any]] = field(default_factory=list)
    loaded: dict[str, list[NetRule]] = field(default_factory=dict)

    def ruleset_ids(self) -> list[str]:
        return [ruleset.id for ruleset in self.rulesets]

    def enabled_ids(self) -> list[str]:
        if self.saved.enabled is not None:
            return [name for name in self.saved.enabled if name in self.ruleset_ids()]
        return [ruleset.id for ruleset in self.rulesets if ruleset.enabled]

    def static_rules(self, ruleset_id: str) -> list[NetRule]:
        if ruleset_id not in self.loaded:
            ruleset = next(item for item in self.rulesets if item.id == ruleset_id)
            raws = rulestore.ruleset_rules(self.folder, ruleset)
            self.loaded[ruleset_id] = rules_from((self.extension_id, ruleset_id), raws)
        return self.loaded[ruleset_id]

    def enabled_static_rules(self, ruleset_id: str) -> list[NetRule]:
        disabled = set(self.saved.disabled.get(ruleset_id, []))
        return [rule for rule in self.static_rules(ruleset_id) if rule.id not in disabled]

    def parsed(self, ruleset_id: str, raws: list[dict[str, Any]]) -> list[NetRule]:
        return unique([checked_rule((self.extension_id, ruleset_id), raw) for raw in raws])

    def active(self) -> list[NetRule]:
        static = [rule for name in self.enabled_ids() for rule in self.enabled_static_rules(name)]
        return (
            static + self.parsed(DYNAMIC, self.saved.dynamic) + self.parsed(SESSION, self.session)
        )

    def index(self) -> RuleIndex:
        return RuleIndex(self.active())

    def regex_rules_besides(self, ruleset_id: str) -> int:
        others = self.saved.dynamic if ruleset_id == SESSION else self.session
        other_id = DYNAMIC if ruleset_id == SESSION else SESSION
        return regex_count(self.parsed(other_id, others))


def with_priority(raw: dict[str, Any]) -> dict[str, Any]:
    return {"priority": 1} | raw


def updated(rules: ExtensionRules, ruleset_id: str, options: dict[str, Any]) -> list[Any]:
    kept = rules.saved.dynamic if ruleset_id == DYNAMIC else rules.session
    raws = [with_priority(raw) for raw in changed_rules(kept, options) if isinstance(raw, dict)]
    parsed = rules.parsed(ruleset_id, raws)
    limit = MAX_DYNAMIC_RULES if ruleset_id == DYNAMIC else MAX_SESSION_RULES
    if len(parsed) > limit:
        raise ChromeError(f"The number of {ruleset_id.strip('_')} rules exceeds the limit.")
    if regex_count(parsed) + rules.regex_rules_besides(ruleset_id) > MAX_REGEX_RULES:
        raise ChromeError("The number of regular expression rules exceeds the limit.")
    return raws


def update_dynamic(rules: ExtensionRules, options: dict[str, Any]) -> None:
    rules.saved.dynamic = updated(rules, DYNAMIC, options)
    rulestore.save(rules.extension_id, rules.saved)


def update_session(rules: ExtensionRules, options: dict[str, Any]) -> None:
    rules.session = updated(rules, SESSION, options)


def known_ruleset_ids(rules: ExtensionRules, wanted: Any) -> set[str]:
    names = {str(name) for name in wanted or []}
    for name in names - set(rules.ruleset_ids()):
        raise ChromeError(f"Invalid ruleset id: {name}.")
    return names


def update_enabled(rules: ExtensionRules, options: dict[str, Any]) -> None:
    enabling = known_ruleset_ids(rules, options.get("enableRulesetIds"))
    disabling = known_ruleset_ids(rules, options.get("disableRulesetIds"))
    enabled = (set(rules.enabled_ids()) - disabling) | enabling
    if len(enabled) > MAX_ENABLED_RULESETS:
        raise ChromeError("The number of enabled static rulesets exceeds the limit.")
    rules.saved.enabled = [name for name in rules.ruleset_ids() if name in enabled]
    rulestore.save(rules.extension_id, rules.saved)


def update_static(rules: ExtensionRules, options: dict[str, Any]) -> None:
    ruleset_id = next(iter(known_ruleset_ids(rules, [options.get("rulesetId")])))
    disabled = set(rules.saved.disabled.get(ruleset_id, []))
    disabled = (disabled | set(options.get("disableRuleIds") or [])) - set(
        options.get("enableRuleIds") or []
    )
    rules.saved.disabled[ruleset_id] = sorted(disabled)
    rulestore.save(rules.extension_id, rules.saved)


def rules_in(raws: list[dict[str, Any]], wanted: Any) -> list[dict[str, Any]]:
    ids = (wanted or {}).get("ruleIds") if isinstance(wanted, dict) else None
    return raws if ids is None else [raw for raw in raws if raw.get("id") in ids]
