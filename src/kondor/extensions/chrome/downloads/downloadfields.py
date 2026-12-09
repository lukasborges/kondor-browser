import re
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from PySide6.QtCore import QMimeDatabase
from PySide6.QtWebEngineCore import QWebEngineDownloadRequest

from kondor.downloads.downloadactions import target_path_of
from kondor.downloads.downloadroles import is_saved_page_on_disk, saved_file_size_of

State = QWebEngineDownloadRequest.DownloadState
IN_PROGRESS = "in_progress"
INTERRUPTED = "interrupted"
COMPLETE = "complete"
CHROME_STATES = {
    State.DownloadRequested: IN_PROGRESS,
    State.DownloadInProgress: IN_PROGRESS,
    State.DownloadCompleted: COMPLETE,
    State.DownloadCancelled: INTERRUPTED,
    State.DownloadInterrupted: INTERRUPTED,
}
USER_CANCELED = "USER_CANCELED"
UNKNOWN_ERROR = "FILE_FAILED"
WORD_START = re.compile(r"(?<!^)(?=[A-Z])")
UNKNOWN_SIZE = 0


@dataclass(frozen=True)
class Creator:
    extension_id: str
    name: str


@dataclass
class DownloadRecord:
    id: int
    download: QWebEngineDownloadRequest
    started: datetime
    creator: Creator | None = None
    ended: datetime | None = None


def now() -> datetime:
    return datetime.now(UTC)


def chrome_time(moment: datetime) -> str:
    return moment.astimezone(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def state_of(download: QWebEngineDownloadRequest) -> str:
    return CHROME_STATES.get(download.state(), IN_PROGRESS)


def error_of(download: QWebEngineDownloadRequest) -> str | None:
    if download.state() == State.DownloadCancelled:
        return USER_CANCELED
    if download.state() != State.DownloadInterrupted:
        return None
    reason = getattr(download.interruptReason(), "name", "")
    if not reason or reason == "NoReason":
        return UNKNOWN_ERROR
    return WORD_START.sub("_", reason).upper()


def received_of(download: QWebEngineDownloadRequest) -> int:
    if is_saved_page_on_disk(download):
        return saved_file_size_of(download)
    return int(download.receivedBytes())


def mime_of(download: QWebEngineDownloadRequest) -> str:
    if download.isSavePageDownload():
        return str(QMimeDatabase().mimeTypeForFile(target_path_of(download)).name())
    return str(download.mimeType())


def total_of(download: QWebEngineDownloadRequest) -> int:
    if is_saved_page_on_disk(download):
        return saved_file_size_of(download)
    total = int(download.totalBytes())
    return total if total > 0 else UNKNOWN_SIZE


def file_exists(download: QWebEngineDownloadRequest) -> bool:
    return state_of(download) != COMPLETE or Path(target_path_of(download)).is_file()


def estimated_end(record: DownloadRecord) -> datetime | None:
    download = record.download
    received, total = received_of(download), total_of(download)
    if state_of(download) != IN_PROGRESS or download.isPaused() or not 0 < received <= total:
        return None
    return record.started + (now() - record.started) * (total / received)


def progress_fields(download: QWebEngineDownloadRequest) -> dict[str, Any]:
    state = state_of(download)
    return {
        "state": state,
        "paused": bool(download.isPaused()),
        "canResume": state == IN_PROGRESS and bool(download.isPaused()),
        "bytesReceived": received_of(download),
        "totalBytes": total_of(download),
        "fileSize": total_of(download),
        "exists": file_exists(download),
    }


def address_fields(download: QWebEngineDownloadRequest) -> dict[str, Any]:
    url = download.url().toString()
    return {"url": url, "finalUrl": url, "referrer": "", "filename": target_path_of(download)}


def source_fields(record: DownloadRecord) -> dict[str, Any]:
    return address_fields(record.download) | {
        "id": record.id,
        "incognito": False,
        "danger": "safe",
        "mime": mime_of(record.download),
        "startTime": chrome_time(record.started),
    }


def optional_fields(record: DownloadRecord) -> dict[str, Any]:
    error, estimated = error_of(record.download), estimated_end(record)
    fields: dict[str, Any] = {"error": error} if error else {}
    if record.ended is not None:
        fields["endTime"] = chrome_time(record.ended)
    if estimated is not None:
        fields["estimatedEndTime"] = chrome_time(estimated)
    if record.creator is not None:
        fields |= {"byExtensionId": record.creator.extension_id}
        fields |= {"byExtensionName": record.creator.name}
    return fields


def item_of(record: DownloadRecord) -> dict[str, Any]:
    fields = source_fields(record) | progress_fields(record.download)
    return fields | optional_fields(record)
