from PySide6.QtCore import QObject, QTimer, QUrl
from PySide6.QtQml import QQmlComponent, QQmlEngine
from PySide6.QtWebEngineQuick import QQuickWebEngineProfile

WAKE_PAGE = "kondor-wake.html"
WAKE_SCRIPT = "kondor-wake.js"
WAKE_PAGE_SOURCE = f'<!doctype html><html><head><script src="{WAKE_SCRIPT}"></script></head></html>'
WAKE_SCRIPT_SOURCE = "chrome.runtime.sendMessage({ kondorWake: true }).catch(() => undefined);\n"
VIEW_LIFETIME_MILLISECONDS = 5000
HIDDEN_VIEW = b"""
import QtWebEngine
WebEngineView { visible: false; width: 1; height: 1 }
"""


def wake_url(extension_id: str) -> QUrl:
    return QUrl(f"chrome-extension://{extension_id}/{WAKE_PAGE}")


class ExtensionWaker(QObject):
    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._engine = QQmlEngine(self)
        self._component = QQmlComponent(self._engine)
        self._component.setData(HIDDEN_VIEW, QUrl("kondor-wake.qml"))

    def wake(self, profile: QQuickWebEngineProfile, extension_id: str) -> None:
        view = self._component.createWithInitialProperties({"profile": profile})
        if view is None:
            return
        view.setParent(self)
        view.setProperty("url", wake_url(extension_id))
        QTimer.singleShot(VIEW_LIFETIME_MILLISECONDS, view.deleteLater)
