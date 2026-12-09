import base64
from pathlib import Path

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QMimeDatabase
from PySide6.QtGui import QIcon

from kondor.core.settings.settings import Settings
from kondor.downloads import downloadactions
from kondor.downloads.downloadactions import target_path_of
from kondor.extensions.chrome.chromeobjects import ChromeError
from kondor.extensions.chrome.downloads.downloadfields import (
    COMPLETE,
    IN_PROGRESS,
    DownloadRecord,
    state_of,
)

NOT_IN_PROGRESS = "Download must be in progress"
NOT_RESUMABLE = "Download cannot be resumed"
NOT_COMPLETE = "Download must be complete"
ALREADY_DELETED = "Download file already deleted"
NO_ICON = "Kondor has no icon for this file type"
GENERIC_ICON = "text-x-generic"
PNG_PREFIX = "data:image/png;base64,"
DEFAULT_ICON_SIZE = 32


def pause(record: DownloadRecord) -> None:
    if state_of(record.download) != IN_PROGRESS:
        raise ChromeError(NOT_IN_PROGRESS)
    if not record.download.isPaused():
        record.download.pause()


def resume(record: DownloadRecord) -> None:
    if state_of(record.download) != IN_PROGRESS:
        raise ChromeError(NOT_RESUMABLE)
    if record.download.isPaused():
        record.download.resume()


def cancel(record: DownloadRecord) -> None:
    if state_of(record.download) == IN_PROGRESS:
        record.download.cancel()


def completed_path(record: DownloadRecord) -> Path:
    if state_of(record.download) != COMPLETE:
        raise ChromeError(NOT_COMPLETE)
    return Path(target_path_of(record.download))


def remove_file(record: DownloadRecord) -> None:
    path = completed_path(record)
    if not path.is_file():
        raise ChromeError(ALREADY_DELETED)
    path.unlink()


def open_file(record: DownloadRecord) -> None:
    completed_path(record)
    downloadactions.open_file(record.download)


def show(record: DownloadRecord) -> None:
    downloadactions.show_in_folder(record.download)


def show_default_folder() -> None:
    downloadactions.open_local_path(str(Settings.instance().property("downloadDirectory")))


def png_url(icon: QIcon, size: int) -> str:
    data = QByteArray()
    buffer = QBuffer(data)
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    icon.pixmap(size, size).save(buffer, "PNG")
    return PNG_PREFIX + base64.b64encode(bytes(data.data())).decode("ascii")


def file_icon(record: DownloadRecord, size: int = DEFAULT_ICON_SIZE) -> str:
    mime = QMimeDatabase().mimeTypeForFile(target_path_of(record.download))
    names = (mime.iconName(), mime.genericIconName(), GENERIC_ICON)
    icons = [QIcon.fromTheme(name) for name in names]
    found = [icon for icon in icons if not icon.isNull()]
    if not found:
        raise ChromeError(NO_ICON)
    return png_url(found[0], size)
