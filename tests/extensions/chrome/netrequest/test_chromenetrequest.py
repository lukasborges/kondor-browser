import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from kondor.extensions.chrome.chromeobjects import ChromeError
from kondor.extensions.chrome.netrequest import rulestore
from kondor.extensions.chrome.netrequest.chromenetrequest import ChromeNetRequest
from kondor.extensions.chrome.netrequest.netrequestcalls import NET_REQUEST_HANDLERS
from kondor.extensions.chrome.netrules.rulecondition import Request
from kondor.extensions.chrome.permissions import permissionstore
from kondor.extensions.chrome.permissions.chromepermissions import ChromePermissions

pytestmark = pytest.mark.no_qt_log

EXTENSION = "abcdefghijklmnopabcdefghijklmnop"
TRACKER = Request("https://ads.example/x.js", "ads.example", "news.example", "script")
IMAGE = Request("https://cdn.example/x.png", "cdn.example", "news.example", "image")
Call = Callable[..., Any]


def block(rule_id: int, url_filter: str) -> dict[str, Any]:
    return {"id": rule_id, "action": {"type": "block"}, "condition": {"urlFilter": url_filter}}


def write_extension(folder: Path, permission: str = "declarativeNetRequest") -> Path:
    resources = [
        {"id": "ads", "enabled": True, "path": "ads.json"},
        {"id": "images", "enabled": False, "path": "images.json"},
    ]
    manifest = {
        "permissions": [permission],
        "host_permissions": ["https://ads.example/*"],
        "declarative_net_request": {"rule_resources": resources},
    }
    (folder / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    (folder / "ads.json").write_text(json.dumps([block(1, "||ads.example^")]), encoding="utf-8")
    (folder / "images.json").write_text(json.dumps([block(1, ".png")]), encoding="utf-8")
    return folder


@pytest.fixture
def rules(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> ChromeNetRequest:
    monkeypatch.setattr(rulestore, "store_path", lambda: tmp_path / "netrules.json")
    monkeypatch.setattr(permissionstore, "store_path", lambda: tmp_path / "permissions.json")
    ChromePermissions.instance().register(EXTENSION, write_extension(tmp_path))
    net_request = ChromeNetRequest()
    net_request.register(EXTENSION, tmp_path)
    return net_request


@pytest.fixture
def call(rules: ChromeNetRequest, monkeypatch: pytest.MonkeyPatch) -> Call:
    monkeypatch.setattr(ChromeNetRequest, "_instance", rules)
    return lambda method, *args: NET_REQUEST_HANDLERS[f"declarativeNetRequest.{method}"](
        [EXTENSION, *args]
    )


def test_enabled_static_rulesets_apply_and_disabled_ones_do_not(rules: ChromeNetRequest) -> None:
    assert rules.outcome_for(TRACKER).blocks
    assert not rules.outcome_for(IMAGE).blocks


def test_enabling_a_ruleset_applies_it_and_is_remembered(call: Call, tmp_path: Path) -> None:
    call("updateEnabledRulesets", {"enableRulesetIds": ["images"], "disableRulesetIds": ["ads"]})
    assert call("getEnabledRulesets") == ["images"]
    later = ChromeNetRequest()
    later.register(EXTENSION, tmp_path)
    assert later.outcome_for(IMAGE).blocks and not later.outcome_for(TRACKER).blocks


def test_unknown_rulesets_are_refused(call: Call) -> None:
    with pytest.raises(ChromeError, match="Invalid ruleset id: nope"):
        call("updateEnabledRulesets", {"enableRulesetIds": ["nope"]})


def test_static_rules_can_be_switched_off_one_by_one(call: Call, rules: ChromeNetRequest) -> None:
    call("updateStaticRules", {"rulesetId": "ads", "disableRuleIds": [1]})
    assert call("getDisabledRuleIds", {"rulesetId": "ads"}) == [1]
    assert not rules.outcome_for(TRACKER).blocks


def test_dynamic_rules_are_added_removed_and_kept(call: Call, tmp_path: Path) -> None:
    call("updateDynamicRules", {"addRules": [block(5, ".png"), block(6, "nothing")]})
    call("updateDynamicRules", {"removeRuleIds": [6]})
    assert call("getDynamicRules") == [{"priority": 1, **block(5, ".png")}]
    later = ChromeNetRequest()
    later.register(EXTENSION, tmp_path)
    assert later.outcome_for(IMAGE).blocks


def test_duplicate_and_invalid_rules_change_nothing(call: Call) -> None:
    with pytest.raises(ChromeError, match="does not have a unique ID"):
        call("updateDynamicRules", {"addRules": [block(5, "a"), block(5, "b")]})
    with pytest.raises(ChromeError, match="Rule with id 7 is invalid"):
        call("updateDynamicRules", {"addRules": [{"id": 7, "action": {"type": "explode"}}]})
    assert call("getDynamicRules") == []


def test_session_rules_apply_until_the_browser_closes(call: Call, tmp_path: Path) -> None:
    call("updateSessionRules", {"addRules": [block(9, ".png"), block(8, "nothing")]})
    assert call("getSessionRules", {"ruleIds": [9]}) == [{"priority": 1, **block(9, ".png")}]
    assert ChromeNetRequest.instance().outcome_for(IMAGE).blocks
    later = ChromeNetRequest()
    later.register(EXTENSION, tmp_path)
    assert not later.outcome_for(IMAGE).blocks


def test_an_allow_rule_lets_a_blocked_request_through(call: Call, rules: ChromeNetRequest) -> None:
    allow = {
        "id": 2,
        "action": {"type": "allow"},
        "condition": {"initiatorDomains": ["news.example"]},
    }
    call("updateDynamicRules", {"addRules": [allow]})
    assert not rules.outcome_for(TRACKER).blocks


def test_allow_all_requests_covers_what_the_page_loads(call: Call, rules: ChromeNetRequest) -> None:
    condition = {"requestDomains": ["news.example"], "resourceTypes": ["main_frame"]}
    allow = {"id": 2, "action": {"type": "allowAllRequests"}, "condition": condition}
    call("updateDynamicRules", {"addRules": [allow]})
    framed = Request(
        TRACKER.url, TRACKER.host, "news.example", "script", "get", "https://news.example/"
    )
    assert not rules.outcome_for(framed).blocks
