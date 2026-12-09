import json
from pathlib import Path
from typing import Any

import pytest

from kondor.extensions.chrome.chromeobjects import ChromeError
from kondor.extensions.chrome.netrequest import rulestore
from kondor.extensions.chrome.netrequest.chromenetrequest import ChromeNetRequest
from kondor.extensions.chrome.netrequest.extensionrules import update_dynamic
from kondor.extensions.chrome.netrules.rulecondition import Request
from kondor.extensions.chrome.permissions import permissionstore
from kondor.extensions.chrome.permissions.chromepermissions import ChromePermissions

pytestmark = pytest.mark.no_qt_log

EXTENSION = "abcdefghijklmnopabcdefghijklmnop"
REACHED = Request("https://ads.example/x.js", "ads.example", "", "script")
UNREACHED = Request("https://other.example/x.js", "other.example", "", "script")
REDIRECT = {"type": "redirect", "redirect": {"url": "https://safe.example/"}}


def registered(folder: Path, permissions: list[str]) -> ChromeNetRequest:
    manifest = {"permissions": permissions, "host_permissions": ["https://ads.example/*"]}
    (folder / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    ChromePermissions.instance().register(EXTENSION, folder)
    net_request = ChromeNetRequest()
    net_request.register(EXTENSION, folder)
    return net_request


def with_rule(net_request: ChromeNetRequest, action: dict[str, Any]) -> ChromeNetRequest:
    rule = {"id": 1, "action": action, "condition": {"urlFilter": "x.js"}}
    net_request.change(EXTENSION, update_dynamic, {"addRules": [rule]})
    return net_request


@pytest.fixture(autouse=True)
def stores(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(rulestore, "store_path", lambda: tmp_path / "netrules.json")
    monkeypatch.setattr(permissionstore, "store_path", lambda: tmp_path / "permissions.json")


def test_extensions_without_the_permission_cannot_use_the_api(tmp_path: Path) -> None:
    with pytest.raises(ChromeError, match="cannot use declarativeNetRequest"):
        registered(tmp_path, ["storage"]).rules_of(EXTENSION)


def test_blocking_needs_no_host_access_with_the_plain_permission(tmp_path: Path) -> None:
    net_request = with_rule(registered(tmp_path, ["declarativeNetRequest"]), {"type": "block"})
    assert net_request.outcome_for(UNREACHED).blocks


def test_host_access_permission_acts_only_on_reached_hosts(tmp_path: Path) -> None:
    permission = ["declarativeNetRequestWithHostAccess"]
    net_request = with_rule(registered(tmp_path, permission), {"type": "block"})
    assert net_request.outcome_for(REACHED).blocks
    assert not net_request.outcome_for(UNREACHED).blocks


def test_redirects_always_need_host_access(tmp_path: Path) -> None:
    net_request = with_rule(registered(tmp_path, ["declarativeNetRequest"]), REDIRECT)
    assert net_request.outcome_for(REACHED).redirect == "https://safe.example/"
    assert not net_request.outcome_for(UNREACHED).redirect


def test_matched_rules_are_reported(tmp_path: Path) -> None:
    net_request = with_rule(registered(tmp_path, ["declarativeNetRequest"]), {"type": "block"})
    net_request.outcome_for(REACHED)
    matched = net_request.matched_rules(EXTENSION, 0)
    assert matched[0]["rule"] == {"ruleId": 1, "rulesetId": "_dynamic"}
