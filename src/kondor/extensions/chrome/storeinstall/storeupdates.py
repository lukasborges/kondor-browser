from typing import ClassVar

from PySide6.QtCore import QObject, QTimer

from kondor.core.settings.settings import Settings
from kondor.extensions.catalog.catalogupdater import (
    FIRST_CHECK_DELAY_MILLISECONDS,
    UPDATE_INTERVAL_MILLISECONDS,
)
from kondor.extensions.chrome.installed.chromeextensions import ChromeExtensions
from kondor.extensions.chrome.store.crxdownload import CrxDownload
from kondor.extensions.chrome.store.crxpackage import CrxError
from kondor.extensions.chrome.store.updatecheck import UpdateCheck, is_newer
from kondor.extensions.chrome.storeinstall.unpacking import Unpacked

STORE_SOURCE = "store"
UNSUPPORTED = "unsupported"


def is_auto_update_on() -> bool:
    return bool(Settings.instance().property("extensionsAutoUpdate"))


def newer_ids(offers: dict[str, str], installed: dict[str, str]) -> list[str]:
    return [key for key, version in offers.items() if is_newer(version, installed.get(key, ""))]


class StoreUpdates(QObject):
    _instance: ClassVar["StoreUpdates | None"] = None

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.pending: list[str] = []
        self.checker = UpdateCheck(parent=self)
        self.checker.checked.connect(self.queue)
        self.download = CrxDownload(parent=self)
        self.download.finished.connect(self.install)
        self.download.failed.connect(lambda message: self.next())
        self.timer = QTimer(self)
        self.timer.setInterval(UPDATE_INTERVAL_MILLISECONDS)
        self.timer.timeout.connect(self.check_for_updates)

    @classmethod
    def instance(cls) -> "StoreUpdates":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def start(self) -> None:
        self.timer.start()
        QTimer.singleShot(FIRST_CHECK_DELAY_MILLISECONDS, self, self.check_for_updates)

    def check_for_updates(self) -> None:
        installed = ChromeExtensions.instance().store_ids_and_versions()
        if is_auto_update_on() and installed and not self.pending:
            self.checker.check(installed)

    def queue(self, offers: dict[str, str]) -> None:
        self.pending = newer_ids(offers, ChromeExtensions.instance().store_ids_and_versions())
        self.next()

    def next(self) -> None:
        if self.pending:
            self.download.start(self.pending[0])

    def install(self, crx: bytes) -> None:
        expected = self.pending.pop(0) if self.pending else ""
        try:
            unpacked = Unpacked(crx)
        except (CrxError, OSError):
            return self.next()
        if unpacked.extension_id == expected and unpacked.check.verdict != UNSUPPORTED:
            ChromeExtensions.instance().install_folder(unpacked.folder, STORE_SOURCE)
        self.next()
