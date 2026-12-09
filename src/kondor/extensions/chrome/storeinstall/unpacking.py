from pathlib import Path
from typing import Any

from PySide6.QtCore import QTemporaryDir, QUrl

from kondor.core.settings.settings import Settings
from kondor.extensions.chrome.check.extensioncheck import check_as_values, check_extension
from kondor.extensions.chrome.store.crxpackage import unpack_crx

UNPACKED_NAME = "extension"


def local_path(location: str) -> Path:
    url = QUrl(location)
    return Path(url.toLocalFile() if url.isLocalFile() else location)


def remote_control_on() -> bool:
    return bool(Settings.instance().property("remoteControlEnabled"))


class Unpacked:
    def __init__(self, crx: bytes) -> None:
        self.temporary = QTemporaryDir()
        self.folder = Path(self.temporary.path()) / UNPACKED_NAME
        self.extension_id = unpack_crx(crx, self.folder)
        self.check = check_extension(self.folder)

    def values(self) -> dict[str, Any]:
        return check_as_values(self.check, remote_control_on())
