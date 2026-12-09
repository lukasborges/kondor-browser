from pathlib import Path
from typing import Any

from PySide6.QtCore import QDir, QMessageLogger, QObject, Signal
from PySide6.QtWebEngineCore import QWebEngineExtensionInfo, QWebEngineExtensionManager
from PySide6.QtWebEngineQuick import QQuickWebEngineProfile

from kondor.extensions.chrome.action.chromeactions import ChromeActions
from kondor.extensions.chrome.bookmarks import bookmarkcalls
from kondor.extensions.chrome.chromebridge import ChromeBridge
from kondor.extensions.chrome.chromewrap import is_chrome_extension, is_wrapped, wrap_extension
from kondor.extensions.chrome.commands.chromecommands import ChromeCommands
from kondor.extensions.chrome.cookies import cookiecalls
from kondor.extensions.chrome.downloads import downloadcalls
from kondor.extensions.chrome.identity import identitycalls
from kondor.extensions.chrome.netrequest.chromenetrequest import ChromeNetRequest
from kondor.extensions.chrome.notifications.chromenotifications import ChromeNotifications
from kondor.extensions.chrome.offscreen.chromeoffscreen import ChromeOffscreen
from kondor.extensions.chrome.permissions.chromepermissions import ChromePermissions
from kondor.extensions.chrome.sidepanel.chromesidepanels import ChromeSidePanels
from kondor.extensions.chrome.startup.extensionwaker import ExtensionWaker

CATEGORY_NAME = "kondor.extensions"


def logger() -> QMessageLogger:
    return QMessageLogger("", 0, "", CATEGORY_NAME)


def log_info(message: str) -> None:
    logger().info(message)


def log_warning(message: str) -> None:
    logger().warning(message)


def manager_for(profile: QQuickWebEngineProfile | None) -> QWebEngineExtensionManager | None:
    if profile is None or profile.isOffTheRecord():
        log_warning("Extensions are never loaded into private profiles")
        return None
    manager = getattr(profile, "extensionManager", lambda: None)()
    if manager is None:
        log_warning("Extensions are not supported by this Qt WebEngine build")
    return manager


def clean_absolute(directory: str) -> str:
    return str(QDir.cleanPath(QDir(directory).absolutePath()))


def loadable_directory(directory: str) -> str:
    source = Path(clean_absolute(directory))
    bridge = ChromeBridge.instance()
    if not is_chrome_extension(source) or not bridge.start():
        return str(source)
    try:
        return str(wrap_extension(source, bridge.port(), bridge.new_token()))
    except OSError as error:
        log_warning(f"Cannot prepare {directory} for the chrome.* APIs: {error}")
        return str(source)


def requested_directories(directories: list[str]) -> dict[str, str]:
    return {clean_absolute(loadable_directory(directory)): directory for directory in directories}


def enable_loaded_extension(info: QWebEngineExtensionInfo, manager: Any) -> None:
    if not info.isEnabled():
        manager.setExtensionEnabled(info, True)


def log_loaded(info: QWebEngineExtensionInfo) -> None:
    popup = info.actionPopupUrl()
    shown = "none" if popup.isEmpty() else popup.toString()
    log_info(f"Extension loaded: {info.name()} ({info.id()}) popup: {shown}")


def log_failed(info: QWebEngineExtensionInfo, directory: str) -> None:
    log_info(f"Extension failed: {directory}: {info.error()}")


REGISTRATIONS = (
    cookiecalls.register,
    downloadcalls.register,
    bookmarkcalls.register,
    identitycalls.register,
)


def register_with_the_chrome_layer(info: QWebEngineExtensionInfo) -> None:
    folder = Path(info.path())
    ChromeActions.instance().register(info.id(), folder, info.name())
    ChromePermissions.instance().register(info.id(), folder)
    ChromeNotifications.instance().register(info.id(), folder)
    ChromeCommands.instance().register(info.id(), folder)
    ChromeSidePanels.instance().register(info.id(), folder, info.name())
    ChromeNetRequest.instance().register(info.id(), folder)
    for register in REGISTRATIONS:
        register(info.id(), folder)


class ExtensionLoader(QObject):
    loadFinished = Signal(str, bool)
    extensionFinished = Signal(str, object)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._profile: QQuickWebEngineProfile | None = None
        self._waker: ExtensionWaker | None = None
        self._requested: dict[str, str] = {}
        self._watched: list[QWebEngineExtensionManager] = []

    @staticmethod
    def is_supported() -> bool:
        return True

    def load(self, profile: QQuickWebEngineProfile | None, directories: list[str]) -> None:
        if directories:
            self.load_into(profile, directories)

    def handle_load_finished(self, info: QWebEngineExtensionInfo, manager: Any) -> None:
        directory = self._requested.pop(QDir.cleanPath(info.path()), info.path())
        if info.isLoaded():
            enable_loaded_extension(info, manager)
            log_loaded(info)
            self.wake_if_wrapped(info)
        else:
            log_failed(info, directory)
        self.loadFinished.emit(directory, info.isLoaded())
        self.extensionFinished.emit(directory, info)

    def wake_if_wrapped(self, info: QWebEngineExtensionInfo) -> None:
        if self._profile is None or not is_wrapped(info.path()):
            return
        register_with_the_chrome_layer(info)
        ChromeOffscreen.instance().use_profile(self._profile)
        self._waker = self._waker or ExtensionWaker(self)
        self._waker.wake(self._profile, info.id())

    def load_into(self, profile: QQuickWebEngineProfile | None, directories: list[str]) -> None:
        self._profile = profile
        manager = manager_for(profile)
        if manager is None:
            return
        requested = requested_directories(directories)
        self._requested.update(requested)
        self.watch(manager)
        for path in requested:
            manager.loadExtension(path)

    def watch(self, manager: QWebEngineExtensionManager) -> None:
        if any(watched is manager for watched in self._watched):
            return
        self._watched.append(manager)
        manager.loadFinished.connect(lambda info: self.handle_load_finished(info, manager))
