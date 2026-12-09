import json
from pathlib import Path
from typing import Any

import pytest

from kondor.extensions.chrome.bookmarks import bookmarkcalls
from kondor.extensions.chrome.bookmarks.chromebookmarks import ChromeBookmarks
from kondor.extensions.chrome.cookies import cookiecalls
from kondor.extensions.chrome.cookies.cookiestore import ChromeCookies
from kondor.extensions.chrome.downloads import downloadcalls
from kondor.extensions.chrome.downloads.chromedownloads import ChromeDownloads
from kondor.extensions.chrome.permissions.chromepermissions import declares


def extension_folder(tmp_path: Path, manifest: dict[str, object]) -> Path:
    (tmp_path / "manifest.json").write_text(json.dumps(manifest))
    return tmp_path


WATCHERS = [
    (downloadcalls.register, ChromeDownloads),
    (cookiecalls.register, ChromeCookies),
    (bookmarkcalls.register, ChromeBookmarks),
]


@pytest.mark.parametrize("watching", WATCHERS)
def test_extension_without_the_permission_leaves_kondor_unwatched(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, watching: tuple[Any, Any]
) -> None:
    register, watcher = watching
    monkeypatch.setattr(watcher, "_instance", None)
    folder = extension_folder(tmp_path, {"name": "Plain", "permissions": ["storage"]})
    register("abcdefghijklmnopabcdefghijklmnop", folder)
    assert watcher._instance is None


@pytest.mark.parametrize("key", ["permissions", "optional_permissions"])
def test_optional_permission_counts_as_declared(tmp_path: Path, key: str) -> None:
    folder = extension_folder(tmp_path, {"name": "Saver", key: ["downloads"]})
    assert declares(folder, "downloads")
