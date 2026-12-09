import json
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from kondor.extensions.chrome.chromeobjects import ChromeError
from kondor.extensions.chrome.downloads import downloadoperations as operations
from kondor.extensions.chrome.downloads.chromedownloads import ChromeDownloads, has_permission
from kondor.extensions.chrome.downloads.downloadfields import DownloadRecord
from kondor.extensions.chrome.downloads.downloadtarget import requested_of
from kondor.extensions.chrome.permissions.chromepermissions import declares, manifest_of

DOWNLOAD_PREFIX = "downloads."
DOWNLOADS = "downloads"
DOWNLOADS_OPEN = "downloads.open"
MESSAGE_PREFIX = "__MSG_"
MESSAGE_SUFFIX = "__"
ICON_OPTIONS_POSITION = 2


def message_of(folder: Path, locale: str, key: str) -> str:
    try:
        messages = json.loads(
            (folder / "_locales" / locale / "messages.json").read_text("utf-8-sig")
        )
    except (OSError, ValueError):
        return ""
    return str(messages.get(key, {}).get("message", "")) if isinstance(messages, dict) else ""


def extension_name(folder: Path) -> str:
    manifest = manifest_of(folder)
    name = str(manifest.get("name", ""))
    if not name.startswith(MESSAGE_PREFIX):
        return name
    key = name.removeprefix(MESSAGE_PREFIX).removesuffix(MESSAGE_SUFFIX)
    return message_of(folder, str(manifest.get("default_locale", "en")), key) or name


def register(extension_id: str, folder: Path) -> None:
    if declares(folder, DOWNLOADS):
        ChromeDownloads.instance().listen(extension_id, extension_name(folder))


def allowed(extension_id: Any, permission: str = DOWNLOADS) -> ChromeDownloads:
    if not has_permission(str(extension_id), permission):
        raise ChromeError(f"The {permission!r} permission is required.")
    return ChromeDownloads.instance()


def record_for(args: list[Any], permission: str = DOWNLOADS) -> DownloadRecord:
    return allowed(args[0], permission).record(args[1])


def options_in(args: list[Any], position: int = 1) -> dict[str, Any]:
    value = args[position] if len(args) > position else None
    return value if isinstance(value, dict) else {}


def download(args: list[Any]) -> int:
    downloads = allowed(args[0])
    return downloads.start(requested_of(downloads.creator(str(args[0])), options_in(args)))


def search(args: list[Any]) -> list[dict[str, Any]]:
    return allowed(args[0]).search(options_in(args))


def erase(args: list[Any]) -> list[int]:
    return allowed(args[0]).erase(options_in(args))


def remove_file(args: list[Any]) -> None:
    record = record_for(args)
    operations.remove_file(record)
    ChromeDownloads.instance().report_change(record)


def file_icon(args: list[Any]) -> str:
    size = options_in(args, ICON_OPTIONS_POSITION).get("size") or operations.DEFAULT_ICON_SIZE
    return operations.file_icon(record_for(args), int(size))


def show_default_folder(args: list[Any]) -> None:
    allowed(args[0])
    operations.show_default_folder()


def on_record(operation: Callable[[DownloadRecord], None], permission: str = DOWNLOADS) -> Any:
    return lambda args: operation(record_for(args, permission))


def accepted(args: list[Any]) -> None:
    allowed(args[0])


DOWNLOAD_HANDLERS: Mapping[str, Callable[[list[Any]], Any]] = {
    "downloads.download": download,
    "downloads.search": search,
    "downloads.erase": erase,
    "downloads.pause": on_record(operations.pause),
    "downloads.resume": on_record(operations.resume),
    "downloads.cancel": on_record(operations.cancel),
    "downloads.removeFile": remove_file,
    "downloads.open": on_record(operations.open_file, DOWNLOADS_OPEN),
    "downloads.show": on_record(operations.show),
    "downloads.showDefaultFolder": show_default_folder,
    "downloads.getFileIcon": file_icon,
    "downloads.setUiOptions": accepted,
    "downloads.setShelfEnabled": accepted,
    "downloads.acceptDanger": accepted,
}
