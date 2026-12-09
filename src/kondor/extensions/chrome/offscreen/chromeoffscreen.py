from PySide6.QtCore import QObject, QUrl
from PySide6.QtQml import QQmlComponent, QQmlEngine
from PySide6.QtWebEngineQuick import QQuickWebEngineProfile

from kondor.extensions.chrome.apievents.apievents import ChromeApiEvents
from kondor.extensions.chrome.chromeobjects import ChromeError
from kondor.extensions.chrome.startup.extensionwaker import HIDDEN_VIEW

SINGLE_DOCUMENT = "Only a single offscreen document may be created."
NO_DOCUMENT = "No current offscreen document."
FOREIGN_DOCUMENT = "The offscreen document must be a page of the extension."
NO_PROFILE = "Offscreen documents are not available yet."
LOADED_EVENT = "offscreen.kondorLoaded"
FULLY_LOADED = 100


def extension_origin(extension_id: str) -> str:
    return f"chrome-extension://{extension_id}/"


def report_when_loaded(view: QObject, extension_id: str) -> None:
    if view.property("loadProgress") == FULLY_LOADED and not view.property("loading"):
        ChromeApiEvents.instance().happened.emit(extension_id, LOADED_EVENT, [])


class ChromeOffscreen(QObject):
    _instance: "ChromeOffscreen | None" = None

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._engine = QQmlEngine(self)
        self._component = QQmlComponent(self._engine)
        self._component.setData(HIDDEN_VIEW, QUrl("kondor-offscreen.qml"))
        self._profile: QQuickWebEngineProfile | None = None
        self._documents: dict[str, tuple[str, QObject]] = {}

    @classmethod
    def instance(cls) -> "ChromeOffscreen":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def use_profile(self, profile: QQuickWebEngineProfile) -> None:
        self._profile = profile

    def checked_url(self, extension_id: str, url: str) -> str:
        if extension_id in self._documents:
            raise ChromeError(SINGLE_DOCUMENT)
        if not url.startswith(extension_origin(extension_id)):
            raise ChromeError(FOREIGN_DOCUMENT)
        return url

    def new_view(self) -> QObject:
        view = None
        if self._profile is not None:
            view = self._component.createWithInitialProperties({"profile": self._profile})
        if view is None:
            raise ChromeError(NO_PROFILE)
        view.setParent(self)
        return view

    def create(self, extension_id: str, url: str) -> None:
        url = self.checked_url(extension_id, url)
        view = self.new_view()
        view.loadingChanged.connect(lambda _: report_when_loaded(view, extension_id))
        view.setProperty("url", QUrl(url))
        self._documents[extension_id] = (url, view)

    def close(self, extension_id: str) -> None:
        document = self._documents.pop(extension_id, None)
        if document is None:
            raise ChromeError(NO_DOCUMENT)
        document[1].deleteLater()

    def document_url(self, extension_id: str) -> str:
        document = self._documents.get(extension_id)
        return "" if document is None else document[0]
