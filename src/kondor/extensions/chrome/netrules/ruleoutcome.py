from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any

from kondor.extensions.chrome.netrules.netrule import (
    ALLOW,
    ALLOW_ALL_REQUESTS,
    BLOCK,
    MODIFY_HEADERS,
    NetRule,
)
from kondor.extensions.chrome.netrules.redirecttarget import target_of

ALLOWING = (ALLOW, ALLOW_ALL_REQUESTS)


@dataclass
class Outcome:
    blocks: bool = False
    redirect: str = ""
    headers: list[dict[str, Any]] = field(default_factory=list)
    matched: list[NetRule] = field(default_factory=list)

    @property
    def changes_anything(self) -> bool:
        return self.blocks or bool(self.redirect) or bool(self.headers)


def chosen(rules: Iterable[NetRule]) -> NetRule | None:
    acting = [rule for rule in rules if rule.kind != MODIFY_HEADERS]
    return max(acting, key=NetRule.rank, default=None)


def header_rules(rules: Iterable[NetRule], choice: NetRule | None) -> list[NetRule]:
    floor = choice.priority if choice is not None and choice.kind in ALLOWING else 0
    modifying = [rule for rule in rules if rule.kind == MODIFY_HEADERS and rule.priority > floor]
    return sorted(modifying, key=NetRule.rank, reverse=True)


def add_choice(outcome: Outcome, choice: NetRule, url: str) -> None:
    outcome.matched.append(choice)
    if choice.kind == BLOCK:
        outcome.blocks = True
    elif choice.kind not in ALLOWING and not outcome.redirect:
        target = target_of(choice, url)
        outcome.redirect = target if target != url else ""


def add_extension(outcome: Outcome, rules: list[NetRule], url: str) -> None:
    choice = chosen(rules)
    if choice is not None:
        add_choice(outcome, choice, url)
    for rule in header_rules(rules, choice):
        outcome.matched.append(rule)
        outcome.headers.extend(rule.action.get("requestHeaders", []))


def outcome_of(matches_by_extension: Iterable[list[NetRule]], url: str) -> Outcome:
    outcome = Outcome()
    for rules in matches_by_extension:
        add_extension(outcome, rules, url)
    if outcome.blocks:
        outcome.redirect, outcome.headers = "", []
    return outcome
