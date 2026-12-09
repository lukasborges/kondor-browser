import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from kondor.extensions.chrome.chromeobjects import ChromeError
from kondor.extensions.chrome.permissions import permissionstore
from kondor.extensions.chrome.permissions.chromepermissions import ChromePermissions
from kondor.extensions.chrome.userscripts import userscriptstore
from kondor.extensions.chrome.userscripts.chromeuserscripts import ChromeUserScripts
from kondor.extensions.chrome.userscripts.userscriptcalls import USER_SCRIPT_HANDLERS

pytestmark = pytest.mark.no_qt_log

EXTENSION = "abcdefghijklmnopabcdefghijklmnop"
MANIFEST = {"permissions": ["userScripts"], "host_permissions": ["https://*.example/*"]}
PAGE = "https://www.example/watch?v=1"
Call = Callable[..., Any]


def script(script_id: str, **extra: Any) -> dict[str, Any]:
    return {"id": script_id, "matches": ["https://*.example/*"], "js": [{"code": "1"}], **extra}


@pytest.fixture
def call(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Call:
    (tmp_path / "manifest.json").write_text(json.dumps(MANIFEST), encoding="utf-8")
    monkeypatch.setattr(userscriptstore, "store_path", lambda: tmp_path / "userscripts.json")
    monkeypatch.setattr(permissionstore, "store_path", lambda: tmp_path / "permissions.json")
    ChromePermissions.instance().register(EXTENSION, tmp_path)
    monkeypatch.setattr(ChromeUserScripts, "_instance", ChromeUserScripts())
    return lambda method, *args: USER_SCRIPT_HANDLERS[f"userScripts.{method}"]([EXTENSION, *args])


def page_ids(call: Call, url: str = PAGE, is_top: bool = True) -> list[str]:
    return [found["id"] for found in call("kondorPageScripts", {"url": url, "isTop": is_top})]


def test_registered_scripts_get_defaults_and_are_kept(call: Call) -> None:
    call("register", [script("a")])
    assert call("getScripts") == [
        script("a", allFrames=False, runAt="document_idle", world="USER_SCRIPT")
    ]
    assert ChromeUserScripts().scripts(EXTENSION, None)[0]["id"] == "a"


@pytest.mark.parametrize(
    ("bad", "message"),
    [
        (script("_a"), "must not start with '_'"),
        ({"id": "a", "js": [{"code": "1"}]}, "must specify 'matches'"),
        (script("a", js=[]), "at least one js source"),
        (script("a", js=[{"code": "1", "file": "a.js"}]), "Exactly one of 'code' and 'file'"),
        (script("a", world="ISOLATED"), "unknown world"),
    ],
)
def test_invalid_scripts_are_refused(call: Call, bad: dict[str, Any], message: str) -> None:
    with pytest.raises(ChromeError, match=message):
        call("register", [bad])
    assert call("getScripts") == []


def test_duplicates_and_unknown_ids_are_refused(call: Call) -> None:
    call("register", [script("a")])
    with pytest.raises(ChromeError, match="Duplicate script ID 'a'"):
        call("register", [script("a")])
    with pytest.raises(ChromeError, match="Nonexistent script ID 'b'"):
        call("update", [script("b")])


def test_update_and_unregister_change_the_named_scripts(call: Call) -> None:
    call("register", [script("a"), script("b")])
    call("update", [{"id": "a", "allFrames": True}])
    call("unregister", {"ids": ["b"]})
    assert [(found["id"], found["allFrames"]) for found in call("getScripts")] == [("a", True)]
    call("unregister")
    assert call("getScripts") == []


def test_pages_get_the_scripts_their_address_matches(call: Call) -> None:
    call(
        "register",
        [
            script("all"),
            script("watch", includeGlobs=["*watch*"]),
            script("not", excludeGlobs=["*v=1*"]),
            script("frames", allFrames=True),
        ],
    )
    assert page_ids(call) == ["all", "watch", "frames"]
    assert page_ids(call, is_top=False) == ["frames"]
    assert page_ids(call, "https://www.other.test/") == []


def test_worlds_are_configured_and_get_their_own_numbers(call: Call) -> None:
    call("configureWorld", {"messaging": True})
    call("configureWorld", {"worldId": "w2", "csp": "script-src 'self'"})
    assert call("getWorldConfigurations") == [
        {"messaging": True},
        {"csp": "script-src 'self'", "worldId": "w2"},
    ]
    default, other = call("kondorWorld", None), call("kondorWorld", "w2")
    assert default["messaging"] and not other["messaging"]
    assert default["number"] != other["number"]
    call("resetWorldConfiguration", "w2")
    assert call("kondorWorld", "w2") == {"number": other["number"], "messaging": True}
