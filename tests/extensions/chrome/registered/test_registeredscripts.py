import json
from pathlib import Path
from typing import Any

import pytest

from kondor.extensions.chrome.chromeobjects import ChromeError
from kondor.extensions.chrome.permissions import permissionstore
from kondor.extensions.chrome.permissions.chromepermissions import ChromePermissions
from kondor.extensions.chrome.permissions.permissionset import asked
from kondor.extensions.chrome.registered import scriptstore
from kondor.extensions.chrome.registered.registeredcalls import REGISTERED_HANDLERS
from kondor.extensions.chrome.registered.registeredscripts import RegisteredScripts
from kondor.extensions.chrome.startup import installrecord
from kondor.extensions.chrome.startup.installrecord import INSTALL_HANDLERS, INSTALL_METHOD

EXTENSION = "abcdefghijklmnopabcdefghijklmnop"
MANIFEST = {
    "manifest_version": 3,
    "permissions": ["scripting"],
    "host_permissions": ["https://*.video.example/*"],
    "optional_host_permissions": ["*://*/*"],
}
WATCH = {"id": "watch", "matches": ["https://www.video.example/watch*"], "js": ["watch.js"]}
EVERYWHERE = {"id": "all", "matches": ["*://*/*"], "css": ["all.css"], "allFrames": True}


@pytest.fixture
def scripts(
    isolated_profile: object, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> RegisteredScripts:
    (tmp_path / "manifest.json").write_text(json.dumps(MANIFEST), encoding="utf-8")
    monkeypatch.setattr(scriptstore, "store_path", lambda: tmp_path / "scripts.json")
    monkeypatch.setattr(permissionstore, "store_path", lambda: tmp_path / "permissions.json")
    monkeypatch.setattr(installrecord, "record_path", lambda: tmp_path / "versions.json")
    permissions = ChromePermissions()
    permissions.register(EXTENSION, tmp_path)
    monkeypatch.setattr(ChromePermissions, "_instance", permissions)
    registry = RegisteredScripts()
    monkeypatch.setattr(RegisteredScripts, "_instance", registry)
    return registry


def call(method: str, *args: Any) -> Any:
    return REGISTERED_HANDLERS[method]([EXTENSION, *args])


def ids_for(url: str, is_top: bool = True) -> list[str]:
    return [script["id"] for script in call("kondor.scriptsFor", {"url": url, "isTop": is_top})]


def test_registered_script_comes_back_with_chrome_defaults(scripts: RegisteredScripts) -> None:
    call("scripting.registerContentScripts", [WATCH])
    assert call("scripting.getRegisteredContentScripts") == [
        WATCH
        | {
            "allFrames": False,
            "runAt": "document_idle",
            "world": "ISOLATED",
            "matchOriginAsFallback": False,
            "persistAcrossSessions": True,
        }
    ]


def test_script_runs_only_in_pages_it_matches(scripts: RegisteredScripts) -> None:
    call("scripting.registerContentScripts", [WATCH])
    assert ids_for("https://www.video.example/watch?v=1") == ["watch"]
    assert ids_for("https://www.video.example/") == []


def test_script_stays_out_of_frames_unless_it_asks_for_all_of_them(
    scripts: RegisteredScripts,
) -> None:
    call("scripting.registerContentScripts", [WATCH, EVERYWHERE])
    assert ids_for("https://www.video.example/watch", is_top=False) == ["all"]


def test_excluded_pages_are_skipped(scripts: RegisteredScripts) -> None:
    excluding = EVERYWHERE | {"excludeMatches": ["https://www.video.example/embed/*"]}
    call("scripting.registerContentScripts", [excluding])
    assert ids_for("https://www.video.example/embed/1") == []
    assert ids_for("https://www.video.example/watch") == ["all"]


def test_script_reaches_an_optional_host_only_once_it_is_granted(
    scripts: RegisteredScripts,
) -> None:
    call("scripting.registerContentScripts", [EVERYWHERE])
    assert ids_for("https://other.example/") == []
    ChromePermissions.instance().request(EXTENSION, asked({"origins": ["https://other.example/*"]}))
    assert ids_for("https://other.example/") == ["all"]


def test_same_id_cannot_be_registered_twice(scripts: RegisteredScripts) -> None:
    call("scripting.registerContentScripts", [WATCH])
    with pytest.raises(ChromeError, match="Duplicate script ID 'watch'"):
        call("scripting.registerContentScripts", [WATCH])


def test_script_without_matches_is_refused(scripts: RegisteredScripts) -> None:
    with pytest.raises(ChromeError, match="must specify 'matches'"):
        call("scripting.registerContentScripts", [{"id": "bare", "js": ["a.js"]}])


def test_update_changes_only_what_it_names(scripts: RegisteredScripts) -> None:
    call("scripting.registerContentScripts", [WATCH])
    call("scripting.updateContentScripts", [{"id": "watch", "runAt": "document_start"}])
    updated = call("scripting.getRegisteredContentScripts", {"ids": ["watch"]})[0]
    assert (updated["runAt"], updated["js"]) == ("document_start", ["watch.js"])


def test_unregister_takes_the_named_scripts_or_all_of_them(scripts: RegisteredScripts) -> None:
    call("scripting.registerContentScripts", [WATCH, EVERYWHERE])
    call("scripting.unregisterContentScripts", {"ids": ["watch"]})
    assert [script["id"] for script in call("scripting.getRegisteredContentScripts")] == ["all"]
    call("scripting.unregisterContentScripts")
    assert call("scripting.getRegisteredContentScripts") == []


def test_unknown_id_is_an_error(scripts: RegisteredScripts) -> None:
    with pytest.raises(ChromeError, match="Nonexistent script ID 'ghost'"):
        call("scripting.unregisterContentScripts", {"ids": ["ghost"]})


def test_only_scripts_kept_across_sessions_survive_a_restart(scripts: RegisteredScripts) -> None:
    for_this_session = EVERYWHERE | {"persistAcrossSessions": False}
    call("scripting.registerContentScripts", [WATCH, for_this_session])
    assert list(RegisteredScripts().of(EXTENSION)) == ["watch"]


def test_new_version_of_the_extension_starts_without_scripts(scripts: RegisteredScripts) -> None:
    INSTALL_HANDLERS[INSTALL_METHOD]([EXTENSION, "1.0"])
    call("scripting.registerContentScripts", [WATCH])
    INSTALL_HANDLERS[INSTALL_METHOD]([EXTENSION, "1.1"])
    assert call("scripting.getRegisteredContentScripts") == []
