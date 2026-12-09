import json
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pytest

from kondor.bookmarks.bookmarkmanager import BookmarkManager
from kondor.core.database import database
from kondor.core.database.database import Database
from kondor.extensions.chrome.apievents.apievents import ChromeApiEvents
from kondor.extensions.chrome.bookmarks.bookmarkcalls import BOOKMARK_HANDLERS, register
from kondor.extensions.chrome.bookmarks.chromebookmarks import ChromeBookmarks
from kondor.extensions.chrome.permissions import permissionstore
from kondor.extensions.chrome.permissions.chromepermissions import ChromePermissions

EXTENSION = "abcdefghijklmnopabcdefghijklmnop"
STRANGER = "ponmlkjihgfedcbaponmlkjihgfedcba"


@dataclass
class World:
    manager: BookmarkManager
    events: list[tuple[str, str, list[Any]]] = field(default_factory=list)

    def hear(self, extension_id: str, event: str, args: list[Any]) -> None:
        self.events.append((extension_id, event, args))

    def call(self, method: str, *args: Any) -> Any:
        return BOOKMARK_HANDLERS[f"bookmarks.{method}"]([EXTENSION, *args])

    def heard(self, name: str) -> list[list[Any]]:
        return [args for _, event, args in self.events if event == f"bookmarks.{name}"]

    def bar_ids(self) -> list[str]:
        return [node["id"] for node in self.call("getChildren", "1")]


def write_manifest(folder: Path, permissions: list[str]) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    manifest = {"manifest_version": 3, "name": "Test", "permissions": permissions}
    (folder / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return folder


def recreated_database(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(database, "database_path", lambda: str(tmp_path / "kondor.db"))
    Database.reset_instance()
    assert Database.instance().is_valid()


def registered_permissions(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(permissionstore, "store_path", lambda: tmp_path / "granted.json")
    permissions = ChromePermissions()
    permissions.register(EXTENSION, write_manifest(tmp_path / "with", ["bookmarks"]))
    permissions.register(STRANGER, write_manifest(tmp_path / "without", ["tabs"]))
    monkeypatch.setattr(ChromePermissions, "_instance", permissions)


@pytest.fixture
def world(kondor_types: None, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[World]:
    recreated_database(tmp_path, monkeypatch)
    registered_permissions(tmp_path, monkeypatch)
    found = World(BookmarkManager())
    monkeypatch.setattr(ChromeBookmarks, "_instance", ChromeBookmarks(found.manager))
    register(EXTENSION, tmp_path / "with")
    register(STRANGER, tmp_path / "without")
    ChromeApiEvents.instance().happened.connect(found.hear)
    yield found
    ChromeApiEvents.instance().happened.disconnect(found.hear)
    Database.reset_instance()
