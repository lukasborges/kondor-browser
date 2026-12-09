from typing import Any, ClassVar

from PySide6.QtCore import Property, QObject, Signal, Slot

from kondor.core.settings.settings import Settings
from kondor.extensions.chrome.installed.chromeextensions import ChromeExtensions
from kondor.extensions.chrome.store.crxdownload import CrxDownload
from kondor.extensions.chrome.store.crxpackage import CrxError
from kondor.extensions.chrome.store.storelinks import STORE_URL, extension_id_from, store_page_id
from kondor.extensions.chrome.storeinstall.replacements import replacement_for
from kondor.extensions.chrome.storeinstall.unpacking import Unpacked, local_path, remote_control_on
from kondor.extensions.extensionmanager import ExtensionManager

IDLE, DOWNLOADING, CONFIRMING, FAILED = "idle", "downloading", "confirming", "failed"
STORE, FILE = "store", "file"


class StoreInstall(QObject):
    changed = Signal()
    added = Signal(str, str, bool)
    _instance: ClassVar["StoreInstall | None"] = None

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._state, self._name, self._error, self._replaces = IDLE, "", "", ""
        self._progress = (0, -1)
        self._unpacked: Unpacked | None = None
        self._source = STORE
        self.download = CrxDownload(parent=self)
        self.download.progressed.connect(self.report_progress)
        self.download.finished.connect(self.unpack)
        self.download.failed.connect(self.fail)

    @classmethod
    def instance(cls) -> "StoreInstall":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    state = Property(str, lambda self: self._state, notify=changed)
    name = Property(str, lambda self: self._name, notify=changed)
    error = Property(str, lambda self: self._error, notify=changed)
    received = Property(int, lambda self: self._progress[0], notify=changed)
    total = Property(int, lambda self: self._progress[1], notify=changed)
    storeUrl = Property(str, lambda self: STORE_URL, constant=True)
    check = Property("QVariantMap", lambda self: self.check_values(), notify=changed)

    def check_values(self) -> dict[str, Any]:
        return self._unpacked.values() if self._unpacked is not None else {}

    def enter(self, state: str, error: str = "") -> None:
        self._state, self._error = state, error
        self.changed.emit()

    @Slot(str, str, result="QVariantMap")
    def replacementFor(self, kondor_id: str, kondor_name: str) -> dict[str, Any]:
        return replacement_for(kondor_id, kondor_name)

    @Slot(str, result=str)
    def storePageId(self, url: str) -> str:
        return store_page_id(url) or ""

    @Slot(str, str)
    def startFromStore(self, extension_id: str, name: str) -> None:
        self._name, self._source, self._replaces = name, STORE, ""
        self._unpacked, self._progress = None, (0, -1)
        self.enter(DOWNLOADING)
        self.download.start(extension_id)

    @Slot(str, result=bool)
    def startFromLink(self, text: str) -> bool:
        extension_id = extension_id_from(text)
        if extension_id is not None:
            self.startFromStore(extension_id, "")
        return extension_id is not None

    @Slot(str, str, str)
    def startReplacement(self, kondor_id: str, extension_id: str, name: str) -> None:
        self.startFromStore(extension_id, name)
        self._replaces = kondor_id

    @Slot(str)
    def startFromFile(self, location: str) -> None:
        self._name, self._source, self._replaces = "", FILE, ""
        try:
            self.unpack(local_path(location).read_bytes())
        except OSError as error:
            self.fail(error.strerror or str(error))

    def report_progress(self, received: int, total: int) -> None:
        self._progress = (received, total)
        self.changed.emit()

    def unpack(self, crx: bytes) -> None:
        try:
            self._unpacked = Unpacked(crx)
        except (CrxError, OSError) as error:
            self.fail(str(error))
            return
        self._name = self._unpacked.check.name or self._name
        self.enter(CONFIRMING)

    def fail(self, message: str) -> None:
        self._unpacked = None
        self.enter(FAILED, message)

    @Slot()
    def cancel(self) -> None:
        self.download.cancel()
        self._unpacked = None
        self.enter(IDLE)

    @Slot(bool)
    def confirm(self, turn_on_remote_control: bool) -> None:
        unpacked, self._unpacked = self._unpacked, None
        if unpacked is None:
            return
        restart = turn_on_remote_control and not remote_control_on()
        if restart:
            Settings.instance().setProperty("remoteControlEnabled", True)
        extension_id = ChromeExtensions.instance().install_folder(unpacked.folder, self._source)
        self.finish_replacement()
        self.enter(IDLE)
        self.added.emit(extension_id, self._name, restart)

    def finish_replacement(self) -> None:
        if self._replaces:
            ExtensionManager.instance().remove(self._replaces)
        self._replaces = ""
