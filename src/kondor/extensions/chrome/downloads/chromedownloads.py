from typing import Any, ClassVar, Protocol

import shiboken6
from PySide6.QtCore import QModelIndex, QObject, QPersistentModelIndex

from kondor.downloads.downloadmanager import DownloadManager
from kondor.downloads.downloadmodel import DownloadModel
from kondor.downloads.downloadroles import Role
from kondor.extensions.chrome.apievents.apievents import ChromeApiEvents
from kondor.extensions.chrome.chromeobjects import ChromeError
from kondor.extensions.chrome.downloads.downloadfields import (
    IN_PROGRESS,
    Creator,
    DownloadRecord,
    item_of,
    now,
    state_of,
)
from kondor.extensions.chrome.downloads.downloadquery import searched
from kondor.extensions.chrome.downloads.downloadstarter import DownloadStarter, Pending
from kondor.extensions.chrome.downloads.downloadtarget import Requested, place
from kondor.extensions.chrome.permissions.chromepermissions import ChromePermissions

type Index = QModelIndex | QPersistentModelIndex
QUIET_FIELDS = ("bytesReceived", "estimatedEndTime")
DOWNLOADS_PERMISSION = "downloads"


class Starter(Protocol):
    def start(self, chrome_id: int, requested: Requested) -> None: ...

    def claim(self, download: Any) -> Pending | None: ...


def has_permission(extension_id: str, name: str) -> bool:
    return name in ChromePermissions.instance().held(extension_id).permissions


def delta_of(previous: dict[str, Any], current: dict[str, Any]) -> dict[str, Any]:
    delta: dict[str, Any] = {"id": current["id"]}
    for field in sorted(previous.keys() | current.keys()):
        if field in QUIET_FIELDS or previous.get(field) == current.get(field):
            continue
        change = {"previous": previous[field]} if field in previous else {}
        delta[field] = change | ({"current": current[field]} if field in current else {})
    return delta


class ChromeDownloads(QObject):
    _instance: ClassVar["ChromeDownloads | None"] = None

    def __init__(self, model: DownloadModel, starter: Starter | None = None) -> None:
        super().__init__()
        self._model = model
        self._starter = starter or DownloadStarter(self)
        self._rows: list[DownloadRecord | None] = []
        self._shown: dict[int, dict[str, Any]] = {}
        self._listeners: dict[str, str] = {}
        self._next_id = 1
        self.watch()

    @classmethod
    def instance(cls) -> "ChromeDownloads":
        if cls._instance is None:
            cls._instance = cls(DownloadManager.instance().download_model())
        return cls._instance

    def watch(self) -> None:
        self._model.rowsInserted.connect(self.note_inserted)
        self._model.rowsAboutToBeRemoved.connect(self.note_removing)
        self._model.dataChanged.connect(self.note_changed)
        self.note_inserted(QModelIndex(), 0, self._model.rowCount() - 1)

    def listen(self, extension_id: str, name: str) -> None:
        self._listeners[extension_id] = name

    def creator(self, extension_id: str) -> Creator:
        return Creator(extension_id, self._listeners.get(extension_id, ""))

    def tell(self, event: str, details: Any) -> None:
        for extension_id in sorted(self._listeners):
            if has_permission(extension_id, DOWNLOADS_PERMISSION):
                ChromeApiEvents.instance().happened.emit(
                    extension_id, f"downloads.{event}", [details]
                )

    def new_id(self) -> int:
        self._next_id += 1
        return self._next_id - 1

    def start(self, requested: Requested) -> int:
        chrome_id = self.new_id()
        self._starter.start(chrome_id, requested)
        return chrome_id

    def record_at(self, row: int) -> DownloadRecord | None:
        download = self._model.download_at(row)
        if download is None or self._model.data(self._model.index(row), Role.IsPrivateRole):
            return None
        pending = self._starter.claim(download)
        if pending is None:
            return DownloadRecord(self.new_id(), download, now())
        place(download, pending.requested)
        return DownloadRecord(pending.chrome_id, download, now(), pending.requested.creator)

    def note_inserted(self, parent: Index, first: int, last: int) -> None:
        for row in range(first, last + 1):
            record = self.record_at(row)
            self._rows.insert(row, record)
            if record is not None:
                self._shown[record.id] = item_of(record)
                self.tell("onCreated", self._shown[record.id])

    def note_removing(self, parent: Index, first: int, last: int) -> None:
        for row in reversed(range(first, last + 1)):
            record = self._rows.pop(row)
            if record is not None:
                self._shown.pop(record.id, None)
                self.tell("onErased", record.id)

    def note_changed(self, top_left: Index, bottom_right: Index, roles: Any = None) -> None:
        for row in range(top_left.row(), bottom_right.row() + 1):
            record = self._rows[row] if 0 <= row < len(self._rows) else None
            if record is not None and shiboken6.isValid(record.download):
                self.report_change(record)

    def report_change(self, record: DownloadRecord) -> None:
        if record.ended is None and state_of(record.download) != IN_PROGRESS:
            record.ended = now()
        current = item_of(record)
        delta = delta_of(self._shown.get(record.id, {}), current)
        self._shown[record.id] = current
        if len(delta) > 1:
            self.tell("onChanged", delta)

    def records(self) -> list[DownloadRecord]:
        return [r for r in self._rows if r is not None and shiboken6.isValid(r.download)]

    def record(self, chrome_id: Any) -> DownloadRecord:
        found = [record for record in self.records() if record.id == chrome_id]
        if not found:
            raise ChromeError(f"Invalid download id {chrome_id}.")
        return found[0]

    def search(self, query: dict[str, Any]) -> list[dict[str, Any]]:
        return searched([item_of(record) for record in self.records()], query)

    def erase(self, query: dict[str, Any]) -> list[int]:
        erased = [int(item["id"]) for item in self.search(query)]
        for chrome_id in erased:
            record = self.record(chrome_id)
            if state_of(record.download) == IN_PROGRESS:
                record.download.cancel()
            self._model.remove_download(self._rows.index(record))
        return erased
