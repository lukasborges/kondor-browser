from dataclasses import dataclass
from pathlib import Path

import shiboken6
from PySide6.QtCore import Q_ARG, Q_RETURN_ARG, QMetaObject, QObject, Qt, QTimer, QUrl
from PySide6.QtQml import QQmlComponent, QQmlEngine
from PySide6.QtWebEngineCore import QWebEngineDownloadRequest
from PySide6.QtWebEngineQuick import QQuickWebEngineProfile

from kondor.browser.profile.profilemanager import ProfileManager
from kondor.core.settings.settings import Settings
from kondor.extensions.chrome.downloads.downloadtarget import Requested, planned_path

HIDDEN_VIEW = b"""
import QtWebEngine
WebEngineView {
    id: view
    property string savePath
    visible: false; width: 1; height: 1
    audioMuted: true
    function started(download) { return download.view === view }
    onLoadingChanged: (loading) => {
        if (loading.status === WebEngineLoadingInfo.LoadSucceededStatus)
            view.save(view.savePath, WebEngineDownloadRequest.SingleHtmlSaveFormat)
    }
}
"""
STARTED_METHOD = "started"
UNCLAIMED_VIEW_LIFETIME_MS = 120000
CLAIMED_VIEW_LIFETIME_MS = 60000
FALLBACK_NAME = "download"


@dataclass(frozen=True)
class Pending:
    view: QObject
    chrome_id: int
    requested: Requested


def save_path(requested: Requested) -> str:
    folder = Path(str(Settings.instance().property("downloadDirectory")))
    return str(planned_path(folder, requested, QUrl(requested.url).fileName() or FALLBACK_NAME))


def started_by(view: QObject, download: QWebEngineDownloadRequest) -> bool:
    direct = Qt.ConnectionType.DirectConnection
    answer = Q_RETURN_ARG("QVariant")
    return bool(
        QMetaObject.invokeMethod(view, STARTED_METHOD, direct, answer, Q_ARG("QVariant", download))
    )


def default_profile() -> QQuickWebEngineProfile:
    return ProfileManager.instance().defaultProfile()


class DownloadStarter(QObject):
    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._engine: QQmlEngine | None = None
        self._component: QQmlComponent | None = None
        self._pending: list[Pending] = []

    def component(self) -> QQmlComponent:
        if self._component is None:
            self._engine = QQmlEngine(self)
            self._component = QQmlComponent(self._engine)
            self._component.setData(HIDDEN_VIEW, QUrl("kondor-download.qml"))
        return self._component

    def start(self, chrome_id: int, requested: Requested) -> None:
        properties = {"profile": default_profile(), "savePath": save_path(requested)}
        view = self.component().createWithInitialProperties(properties)
        if view is None:
            return
        view.setParent(self)
        self._pending.append(Pending(view, chrome_id, requested))
        QTimer.singleShot(UNCLAIMED_VIEW_LIFETIME_MS, lambda: self.forget(view))
        view.setProperty("url", QUrl(requested.url))

    def claim(self, download: QWebEngineDownloadRequest) -> Pending | None:
        found = [pending for pending in self._pending if started_by(pending.view, download)]
        if not found:
            return None
        self._pending.remove(found[0])
        QTimer.singleShot(CLAIMED_VIEW_LIFETIME_MS, lambda: self.forget(found[0].view))
        return found[0]

    def forget(self, view: QObject) -> None:
        self._pending = [pending for pending in self._pending if pending.view is not view]
        if shiboken6.isValid(view):
            view.deleteLater()
