import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pytest
from PySide6.QtCore import QObject, QUrl
from PySide6.QtWebEngineCore import QWebEngineDownloadRequest

from kondor.downloads.downloadmodel import DownloadModel
from kondor.extensions.chrome.apievents.apievents import ChromeApiEvents
from kondor.extensions.chrome.downloads.chromedownloads import ChromeDownloads
from kondor.extensions.chrome.downloads.downloadcalls import DOWNLOAD_HANDLERS
from kondor.extensions.chrome.downloads.downloadstarter import Pending
from kondor.extensions.chrome.downloads.downloadtarget import Requested
from kondor.extensions.chrome.permissions import permissionstore
from kondor.extensions.chrome.permissions.chromepermissions import ChromePermissions
from tests.downloads.fakedownload import FakeDownload

EXTENSION = "abcdefghijklmnopabcdefghijklmnop"
OPENER = "ponmlkjihgfedcbaponmlkjihgfedcba"
WITHOUT_PERMISSION = "aaaabbbbccccddddaaaabbbbccccdddd"
FILE_URL = "http://127.0.0.1:8772/report.txt"
MANIFESTS = {
    EXTENSION: {"name": "Saver", "permissions": ["downloads"]},
    OPENER: {"name": "Opener", "permissions": ["downloads", "downloads.open"]},
    WITHOUT_PERMISSION: {"name": "Plain", "permissions": ["storage"]},
}
Reason = QWebEngineDownloadRequest.DownloadInterruptReason


class ChromeFakeDownload(FakeDownload):
    def __init__(self, url: str, directory: Path) -> None:
        super().__init__(QUrl(url).fileName())
        self._url, self._directory = url, str(directory)
        self.reason = Reason.NoReason

    def url(self) -> QUrl:
        return QUrl(self._url)

    def mimeType(self) -> str:
        return "text/plain"

    def suggestedFileName(self) -> str:
        return str(QUrl(self._url).fileName())

    def interruptReason(self) -> QWebEngineDownloadRequest.DownloadInterruptReason:
        return self.reason


class FakeStarter:
    def __init__(self) -> None:
        self.pending: list[Pending] = []

    def start(self, chrome_id: int, requested: Requested) -> None:
        self.pending.append(Pending(QObject(), chrome_id, requested))

    def claim(self, download: Any) -> Pending | None:
        found = [item for item in self.pending if item.requested.url == download.url().toString()]
        if found:
            self.pending.remove(found[0])
        return found[0] if found else None


@dataclass
class Browser:
    folder: Path
    model: DownloadModel
    downloads: ChromeDownloads
    events: list[tuple[str, str, list[Any]]] = field(default_factory=list)
    kept: list[ChromeFakeDownload] = field(default_factory=list)

    def call(self, method: str, *args: Any) -> Any:
        return DOWNLOAD_HANDLERS[f"downloads.{method}"]([EXTENSION, *args])

    def arrive(self, url: str = FILE_URL, is_private: bool = False) -> ChromeFakeDownload:
        download = ChromeFakeDownload(url, self.folder)
        self.kept.append(download)
        self.model.add_download(download.as_request(), is_private)
        return download

    def heard(self, event: str, extension_id: str = EXTENSION) -> list[Any]:
        name = f"downloads.{event}"
        return [
            args[0] for target, sent, args in self.events if (target, sent) == (extension_id, name)
        ]


def register_extensions(folder: Path, downloads: ChromeDownloads) -> None:
    permissions = ChromePermissions()
    ChromePermissions._instance = permissions
    for extension_id, manifest in MANIFESTS.items():
        (folder / extension_id).mkdir()
        (folder / extension_id / "manifest.json").write_text(json.dumps(manifest))
        permissions.register(extension_id, folder / extension_id)
        downloads.listen(extension_id, str(manifest["name"]))


@pytest.fixture
def browser(qapp: object, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Browser:
    monkeypatch.setattr(permissionstore, "store_path", lambda: tmp_path / "granted.json")
    monkeypatch.setattr(ChromePermissions, "_instance", None)
    model = DownloadModel()
    found = Browser(tmp_path / "Downloads", model, ChromeDownloads(model, FakeStarter()))
    found.folder.mkdir()
    monkeypatch.setattr(ChromeDownloads, "_instance", found.downloads)
    register_extensions(tmp_path, found.downloads)
    events = ChromeApiEvents()
    monkeypatch.setattr(ChromeApiEvents, "_instance", events)
    events.happened.connect(lambda *event: found.events.append(event))
    return found
