from dataclasses import dataclass
from itertools import count
from pathlib import Path, PurePosixPath
from typing import Any

from PySide6.QtWebEngineCore import QWebEngineDownloadRequest

from kondor.extensions.chrome.chromeobjects import ChromeError
from kondor.extensions.chrome.downloads.downloadfields import Creator

UNIQUIFY = "uniquify"
OVERWRITE = "overwrite"
CONFLICT_ACTIONS = (UNIQUIFY, OVERWRITE, "prompt")
INVALID_FILENAME = "Invalid filename"
INVALID_URL = "Invalid URL"
PLAIN_METHOD = "GET"
DOWNLOADABLE_SCHEMES = ("http:", "https:", "data:", "file:", "ftp:")


@dataclass(frozen=True)
class Requested:
    creator: Creator
    url: str
    filename: str = ""
    conflict: str = UNIQUIFY


def checked_filename(value: Any) -> str:
    name = str(value or "").replace("\\", "/")
    path = PurePosixPath(name)
    if path.is_absolute() or ".." in path.parts or (name and not path.name.strip()):
        raise ChromeError(INVALID_FILENAME)
    return name


def checked_url(value: Any) -> str:
    url = str(value or "")
    if not url.lower().startswith(DOWNLOADABLE_SCHEMES):
        raise ChromeError(INVALID_URL)
    return url


def check_request_kind(options: dict[str, Any]) -> None:
    method = str(options.get("method") or PLAIN_METHOD).upper()
    if method != PLAIN_METHOD or options.get("body") is not None:
        raise ChromeError("Kondor can only download with GET requests.")


def requested_of(creator: Creator, options: dict[str, Any]) -> Requested:
    check_request_kind(options)
    conflict = str(options.get("conflictAction") or UNIQUIFY)
    if conflict not in CONFLICT_ACTIONS:
        raise ChromeError(f"Invalid conflictAction {conflict!r}.")
    url, filename = checked_url(options.get("url")), checked_filename(options.get("filename"))
    return Requested(creator, url, filename, conflict)


def unique_name(directory: Path, name: str) -> str:
    if not (directory / name).exists():
        return name
    path = Path(name)
    for number in count(1):
        candidate = f"{path.stem} ({number}){path.suffix}"
        if not (directory / candidate).exists():
            return candidate
    return name


def planned_path(folder: Path, requested: Requested, offered: str) -> Path:
    relative = PurePosixPath(requested.filename or offered)
    directory = folder / relative.parent
    directory.mkdir(parents=True, exist_ok=True)
    if requested.conflict == OVERWRITE:
        return directory / relative.name
    return directory / unique_name(directory, relative.name)


def place(download: QWebEngineDownloadRequest, requested: Requested) -> None:
    if download.isSavePageDownload():
        return
    folder = Path(download.downloadDirectory())
    path = planned_path(folder, requested, str(download.suggestedFileName()))
    download.setDownloadDirectory(str(path.parent))
    download.setDownloadFileName(path.name)
