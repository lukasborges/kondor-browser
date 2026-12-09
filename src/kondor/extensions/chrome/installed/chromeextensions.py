from pathlib import Path
from typing import Any, ClassVar

from PySide6.QtCore import Property, QObject, Signal, Slot
from PySide6.QtWebEngineCore import QWebEngineExtensionInfo
from PySide6.QtWebEngineQuick import QQuickWebEngineProfile

from kondor.extensions.chrome.installed import installstore
from kondor.extensions.chrome.installed.extensiondetails import describe
from kondor.extensions.chrome.installed.extensionid import id_of_folder, version_of
from kondor.extensions.chrome.installed.extensionreport import report_entry
from kondor.extensions.chrome.installed.installstore import extension_folder, read_records
from kondor.extensions.chrome.installed.loadedextensions import (
    NO_PROFILE,
    access_entry,
    loaded_info,
    manager_of,
    status_entry,
)
from kondor.extensions.chrome.startup.replacedworker import ReplacedWorkers
from kondor.extensions.install.extensionloader import ExtensionLoader

FOLDER_SOURCE = "folder"


class ChromeExtensions(QObject):
    revisionChanged = Signal()
    installed = Signal(str)
    installFailed = Signal(str, str)
    _instance: ClassVar["ChromeExtensions | None"] = None

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._revision = 0
        self._profile: QQuickWebEngineProfile | None = None
        self._loader = self.new_loader()
        self._requested_folders: set[str] = set()
        self._folders: dict[str, Path] = {}
        self._statuses: dict[str, tuple[str, str]] = {}
        self._installing: set[str] = set()
        self._reloading: set[str] = set()
        self._watched: list[Any] = []

    def new_loader(self) -> ExtensionLoader:
        loader = ExtensionLoader(self)
        loader.extensionFinished.connect(self.handle_load_finished)
        ReplacedWorkers.instance().reload_with(self.replace_loaded)
        return loader

    @classmethod
    def instance(cls) -> "ChromeExtensions":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def get_revision(self) -> int:
        return self._revision

    revision = Property(int, get_revision, notify=revisionChanged)

    def bump(self) -> None:
        self._revision += 1
        self.revisionChanged.emit()

    def manager(self) -> Any:
        manager = manager_of(self._profile)
        if manager is not None and not any(known is manager for known in self._watched):
            self._watched.append(manager)
            manager.unloadFinished.connect(self.handle_unload_finished)
        return manager

    def info_for(self, extension_id: str) -> QWebEngineExtensionInfo | None:
        return loaded_info(self.manager(), extension_id)

    def load_installed(self, profile: QQuickWebEngineProfile | None) -> None:
        self._profile = profile
        records = read_records().items()
        enabled = [str(extension_folder(key)) for key, record in records if record.enabled]
        self._loader.load(profile, enabled)
        self.bump()

    def load_folders(self, profile: QQuickWebEngineProfile | None, directories: list[str]) -> None:
        self._profile = profile
        self._requested_folders.update(directories)
        self._loader.load(profile, directories)

    def handle_load_finished(self, directory: str, info: QWebEngineExtensionInfo) -> None:
        installed_id = installstore.installed_id_of(directory)
        if not info.isLoaded():
            self.report_failure(installed_id, info.error())
            return
        if directory in self._requested_folders:
            self._folders[info.id()] = Path(directory)
        if installed_id in self._installing:
            self._installing.discard(installed_id)
            self.installed.emit(installed_id)
        self.bump()

    def report_failure(self, extension_id: str | None, message: str) -> None:
        if extension_id is not None:
            self._installing.discard(extension_id)
            self.installFailed.emit(extension_id, message)
        self.bump()

    def handle_unload_finished(self, info: QWebEngineExtensionInfo) -> None:
        if info.id() in self._reloading:
            self._reloading.discard(info.id())
            self.load_one(info.id())

    def load_one(self, extension_id: str) -> None:
        self._loader.load(self._profile, [str(extension_folder(extension_id))])

    def install_folder(self, unpacked: Path, source: str) -> str:
        try:
            extension_id = id_of_folder(unpacked)
            record = installstore.new_record(source, version_of(unpacked))
            installstore.place_folder(unpacked, extension_id)
        except (OSError, ValueError) as error:
            self.installFailed.emit("", str(error))
            return ""
        installstore.remember(extension_id, record)
        self.start_loading(extension_id)
        return extension_id

    def start_loading(self, extension_id: str) -> None:
        if self.manager() is None:
            self.report_failure(extension_id, NO_PROFILE)
            return
        self._installing.add(extension_id)
        self.replace_loaded(extension_id)
        self.bump()

    def replace_loaded(self, extension_id: str) -> None:
        info = self.info_for(extension_id)
        if info is None:
            self.load_one(extension_id)
            return
        self._reloading.add(extension_id)
        self.manager().unloadExtension(info)

    @Slot(str, bool)
    def setEnabled(self, extension_id: str, enabled: bool) -> None:
        installstore.remember_enabled(extension_id, enabled)
        info = self.info_for(extension_id)
        if info is not None:
            self.manager().setExtensionEnabled(info, enabled)
        elif enabled and self.isInstalled(extension_id):
            self.load_one(extension_id)
        self.bump()

    @Slot(str)
    def remove(self, extension_id: str) -> None:
        if not self.isInstalled(extension_id):
            return
        info = self.info_for(extension_id)
        if info is not None:
            self.manager().unloadExtension(info)
        installstore.discard_files(extension_id)
        installstore.forget(extension_id)
        self._statuses.pop(extension_id, None)
        self.bump()

    @Slot(str, result=bool)
    def isInstalled(self, extension_id: str) -> bool:
        return extension_id in read_records()

    def installed_version(self, extension_id: str) -> str:
        record = read_records().get(extension_id)
        return record.version if record is not None else ""

    def store_ids_and_versions(self) -> dict[str, str]:
        records = read_records().items()
        return {key: record.version for key, record in records if record.source == "store"}

    def set_status(self, extension_id: str, status: str, level: str) -> None:
        self._statuses[extension_id] = (status, level)
        self.bump()

    def entry(self, extension_id: str, folder: Path, source: str) -> dict[str, Any]:
        info = self.info_for(extension_id)
        record = read_records().get(extension_id)
        enabled = info.isEnabled() if info is not None else bool(record and record.enabled)
        described = describe(extension_id, folder, info)
        report = report_entry(folder, str(described.get("version", "")))
        override = self._statuses.get(extension_id)
        status = status_entry(override) if override else {}
        return described | access_entry(source, enabled) | report | status

    @Slot(result="QVariantList")
    def extensions(self) -> list[dict[str, Any]]:
        records = read_records()
        installed = [
            self.entry(key, extension_folder(key), rec.source) for key, rec in records.items()
        ]
        folders = [
            self.entry(key, path, FOLDER_SOURCE)
            for key, path in self._folders.items()
            if key not in records
        ]
        return installed + folders
