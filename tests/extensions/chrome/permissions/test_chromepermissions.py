import json
from pathlib import Path
from typing import Any

import pytest

from kondor.extensions.chrome.chromeobjects import ChromeError
from kondor.extensions.chrome.permissions import permissionstore
from kondor.extensions.chrome.permissions.chromepermissions import ChromePermissions
from kondor.extensions.chrome.permissions.permissioncalls import PERMISSION_HANDLERS
from kondor.extensions.chrome.permissions.permissionset import pattern_covers

EXTENSION = "abcdefghijklmnopabcdefghijklmnop"
MANIFEST = {
    "manifest_version": 3,
    "permissions": ["storage", "scripting"],
    "host_permissions": ["https://*.video.example/*"],
    "optional_permissions": ["downloads"],
    "optional_host_permissions": ["*://*/*"],
}


class Heard:
    def __init__(self, permissions: ChromePermissions) -> None:
        self.events: list[tuple[str, str, dict[str, Any]]] = []
        permissions.changed.connect(lambda *event: self.events.append(event))


@pytest.fixture
def extension_folder(tmp_path: Path) -> Path:
    (tmp_path / "manifest.json").write_text(json.dumps(MANIFEST), encoding="utf-8")
    return tmp_path


@pytest.fixture
def permissions(
    isolated_profile: object, extension_folder: Path, monkeypatch: pytest.MonkeyPatch
) -> ChromePermissions:
    monkeypatch.setattr(permissionstore, "store_path", lambda: extension_folder / "granted.json")
    registry = ChromePermissions()
    registry.register(EXTENSION, extension_folder)
    monkeypatch.setattr(ChromePermissions, "_instance", registry)
    return registry


def call(method: str, details: dict[str, Any] | None = None) -> Any:
    args = [EXTENSION] if details is None else [EXTENSION, details]
    return PERMISSION_HANDLERS[f"permissions.{method}"](args)


@pytest.mark.parametrize(
    ("granted", "wanted", "covered"),
    [
        ("<all_urls>", "https://a.example/*", True),
        ("*://*/*", "https://a.example/*", True),
        ("https://*.video.example/*", "https://video.example/*", True),
        ("https://*.video.example/*", "https://www.video.example/watch", True),
        ("https://*.video.example/*", "https://notvideo.example/*", False),
        ("https://*/*", "http://a.example/*", False),
        ("https://a.example/*", "<all_urls>", False),
        ("https://a.example/one", "https://a.example/two", False),
    ],
)
def test_host_pattern_covers_the_narrower_ones(granted: str, wanted: str, covered: bool) -> None:
    assert pattern_covers(granted, wanted) is covered


def test_extension_starts_with_what_its_manifest_requires(permissions: ChromePermissions) -> None:
    assert call("getAll") == {
        "permissions": ["scripting", "storage"],
        "origins": ["https://*.video.example/*"],
    }
    assert call("contains", {"permissions": ["storage"]}) is True
    assert call("contains", {"origins": ["https://www.video.example/*"]}) is True
    assert call("contains", {"permissions": ["downloads"]}) is False
    assert call("contains", {"origins": ["https://other.example/*"]}) is False


def test_optional_permission_is_held_once_requested(permissions: ChromePermissions) -> None:
    heard = Heard(permissions)
    assert call("request", {"permissions": ["downloads"], "origins": ["https://x.example/*"]})
    assert call("contains", {"permissions": ["downloads"]}) is True
    assert call("contains", {"origins": ["https://x.example/*"]}) is True
    added = {"permissions": ["downloads"], "origins": ["https://x.example/*"]}
    assert heard.events == [(EXTENSION, "onAdded", added)]


def test_requesting_what_is_already_held_adds_nothing(permissions: ChromePermissions) -> None:
    heard = Heard(permissions)
    assert call("request", {"permissions": ["storage"], "origins": ["https://video.example/*"]})
    assert heard.events == []


def test_permission_outside_the_manifest_cannot_be_requested(
    permissions: ChromePermissions,
) -> None:
    with pytest.raises(ChromeError, match="specified in the manifest"):
        call("request", {"permissions": ["bookmarks"]})
    assert call("contains", {"permissions": ["bookmarks"]}) is False


def test_granted_permission_can_be_given_back(permissions: ChromePermissions) -> None:
    call("request", {"permissions": ["downloads"]})
    heard = Heard(permissions)
    assert call("remove", {"permissions": ["downloads"]}) is True
    assert call("contains", {"permissions": ["downloads"]}) is False
    assert heard.events == [(EXTENSION, "onRemoved", {"permissions": ["downloads"], "origins": []})]


def test_required_permission_cannot_be_removed(permissions: ChromePermissions) -> None:
    with pytest.raises(ChromeError, match="required"):
        call("remove", {"permissions": ["storage"]})
    assert call("contains", {"permissions": ["storage"]}) is True


def test_granted_permissions_are_still_held_at_the_next_start(
    permissions: ChromePermissions, extension_folder: Path
) -> None:
    call("request", {"permissions": ["downloads"]})
    next_start = ChromePermissions()
    next_start.register(EXTENSION, extension_folder)
    assert "downloads" in next_start.held(EXTENSION).permissions


def test_extension_kondor_did_not_load_holds_nothing(permissions: ChromePermissions) -> None:
    assert PERMISSION_HANDLERS["permissions.getAll"](["unknown"]) == {
        "permissions": [],
        "origins": [],
    }
