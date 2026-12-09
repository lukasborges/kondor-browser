import time
from collections import deque
from collections.abc import Callable
from pathlib import Path
from typing import Any, ClassVar
from urllib.parse import urlsplit

from PySide6.QtCore import QObject

from kondor.extensions.chrome.chromeobjects import ChromeError
from kondor.extensions.chrome.netrequest import rulestore
from kondor.extensions.chrome.netrequest.extensionrules import ExtensionRules
from kondor.extensions.chrome.netrules import netrequestinterceptor
from kondor.extensions.chrome.netrules.netrule import (
    ALLOW_ALL_REQUESTS,
    MODIFY_HEADERS,
    REDIRECT,
    NetRule,
)
from kondor.extensions.chrome.netrules.rulecondition import MAIN_FRAME, Request
from kondor.extensions.chrome.netrules.ruleindex import RuleIndex
from kondor.extensions.chrome.netrules.ruleoutcome import Outcome, outcome_of
from kondor.extensions.chrome.permissions.chromepermissions import ChromePermissions

PLAIN = "declarativeNetRequest"
WITH_HOST_ACCESS = "declarativeNetRequestWithHostAccess"
NOT_ALLOWED = "This extension cannot use declarativeNetRequest."
NEEDING_HOST_ACCESS = (REDIRECT, MODIFY_HEADERS)
MATCHES_KEPT = 1000


def declared_permissions(manifest: dict[str, Any]) -> set[str]:
    permissions = manifest.get("permissions")
    return {str(name) for name in permissions} if isinstance(permissions, list) else set()


def frame_request(request: Request) -> Request:
    host = (urlsplit(request.first_party_url).hostname or "").lower()
    return Request(request.first_party_url, host, "", MAIN_FRAME)


def matched_info(rule: NetRule) -> dict[str, Any]:
    rule_info = {"ruleId": rule.id, "rulesetId": rule.ruleset_id}
    return {"rule": rule_info, "tabId": -1, "timeStamp": time.time() * 1000}


class ChromeNetRequest(QObject):
    _instance: ClassVar["ChromeNetRequest | None"] = None

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._rules: dict[str, ExtensionRules] = {}
        self._indexes: dict[str, RuleIndex] = {}
        self._plain: set[str] = set()
        self._matched: dict[str, deque[dict[str, Any]]] = {}

    @classmethod
    def instance(cls) -> "ChromeNetRequest":
        if cls._instance is None:
            cls._instance = cls()
            netrequestinterceptor.use(cls._instance)
        return cls._instance

    def register(self, extension_id: str, folder: Path) -> None:
        manifest = rulestore.manifest_of(folder)
        permissions = declared_permissions(manifest)
        self.forget(extension_id)
        if not permissions & {PLAIN, WITH_HOST_ACCESS}:
            return
        rulesets = rulestore.declared_rulesets(manifest)
        saved = rulestore.load_saved(extension_id)
        self._rules[extension_id] = ExtensionRules(extension_id, folder, rulesets, saved)
        self._plain.update({extension_id} if PLAIN in permissions else set())
        self.reindex(extension_id)

    def forget(self, extension_id: str) -> None:
        self._rules.pop(extension_id, None)
        self._indexes.pop(extension_id, None)
        self._plain.discard(extension_id)

    def reindex(self, extension_id: str) -> None:
        try:
            self._indexes[extension_id] = self._rules[extension_id].index()
        except ChromeError:
            self._indexes[extension_id] = RuleIndex()

    def rules_of(self, extension_id: str) -> ExtensionRules:
        rules = self._rules.get(extension_id)
        if rules is None:
            raise ChromeError(NOT_ALLOWED)
        return rules

    def change(self, extension_id: str, update: Callable[..., None], options: Any) -> None:
        update(self.rules_of(extension_id), options if isinstance(options, dict) else {})
        self.reindex(extension_id)

    def has_rules(self) -> bool:
        return bool(self._indexes)

    def may_act(self, rule: NetRule, request: Request) -> bool:
        if rule.extension_id in self._plain and rule.kind not in NEEDING_HOST_ACCESS:
            return True
        return ChromePermissions.instance().held(rule.extension_id).reaches(request.url)

    def matching(self, index: RuleIndex, request: Request) -> list[NetRule]:
        rules = index.matching(request)
        if index.allows_whole_frames and request.resource_type != MAIN_FRAME:
            framed = index.matching(frame_request(request))
            rules += [rule for rule in framed if rule.kind == ALLOW_ALL_REQUESTS]
        return [rule for rule in rules if self.may_act(rule, request)]

    def outcome_for(self, request: Request) -> Outcome:
        indexes = reversed(list(self._indexes.values()))
        outcome = outcome_of((self.matching(index, request) for index in indexes), request.url)
        for rule in outcome.matched:
            kept = self._matched.setdefault(rule.extension_id, deque(maxlen=MATCHES_KEPT))
            kept.append(matched_info(rule))
        return outcome

    def matched_rules(self, extension_id: str, since: float) -> list[dict[str, Any]]:
        self.rules_of(extension_id)
        kept = self._matched.get(extension_id, ())
        return [info for info in kept if info["timeStamp"] >= since]
