from pathlib import Path
from typing import Any, ClassVar

from PySide6.QtCore import QObject, QTimer, QUrl
from PySide6.QtNetwork import QNetworkCookie
from PySide6.QtWebEngineCore import QWebEngineCookieStore

from kondor.browser.profile.profilemanager import ProfileManager
from kondor.extensions.chrome.apievents.apievents import ChromeApiEvents
from kondor.extensions.chrome.chromeobjects import ChromeError
from kondor.extensions.chrome.cookies.cookieaccess import reaches_cookie
from kondor.extensions.chrome.cookies.cookiemirror import Change, CookieMirror
from kondor.extensions.chrome.cookies.cookieobjects import (
    CookieKey,
    chrome_cookie,
    key_of,
    sent_to,
)
from kondor.extensions.chrome.cookies.cookiewriting import Written
from kondor.extensions.chrome.cookies.savedcookies import saved_cookies

CHANGED_EVENT = "cookies.onChanged"
LOAD_WAIT_MS = 1000
REPORT_DELAY_MS = 100
PENDING_MS = 3000
NO_STORE = "The cookie store is not available yet."


class ChromeCookies(QObject):
    _instance: ClassVar["ChromeCookies | None"] = None

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._store: QWebEngineCookieStore | None = None
        self._mirror = CookieMirror(self.tell)
        self._extensions: set[str] = set()
        self._reporting = False

    @classmethod
    def instance(cls) -> "ChromeCookies":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def register(self, extension_id: str) -> None:
        self._extensions.add(extension_id)
        if self._store is None:
            profile = ProfileManager.instance().defaultProfile()
            self.remember(saved_cookies(Path(profile.persistentStoragePath())))
            self.watch(profile.cookieStore())

    def remember(self, cookies: list[QNetworkCookie]) -> None:
        for cookie in cookies:
            self._mirror.added(cookie)

    def watch(self, store: QWebEngineCookieStore | None) -> None:
        if store is None:
            return
        self._store = store
        store.cookieAdded.connect(self._mirror.added)
        store.cookieRemoved.connect(self.note_removed)
        QTimer.singleShot(LOAD_WAIT_MS, self.finish_loading)
        store.loadAllCookies()

    def finish_loading(self) -> None:
        self._mirror.quiet = False

    def note_removed(self, cookie: QNetworkCookie) -> None:
        self._mirror.removed_from_store(cookie)
        if not self._reporting:
            self._reporting = True
            QTimer.singleShot(REPORT_DELAY_MS, self.report_removals)

    def report_removals(self) -> None:
        self._reporting = False
        self._mirror.report_removals()

    def tell(self, details: Change) -> None:
        for extension_id in sorted(self._extensions):
            if reaches_cookie(extension_id, details["cookie"]):
                ChromeApiEvents.instance().happened.emit(extension_id, CHANGED_EVENT, [details])

    def cookies(self) -> list[dict[str, Any]]:
        return [chrome_cookie(cookie) for cookie in self._mirror.current()]

    def store(self) -> QWebEngineCookieStore:
        if self._store is None:
            raise ChromeError(NO_STORE)
        return self._store

    def write(self, written: Written, url: str) -> None:
        self.store().setCookie(written.stored, QUrl(url))
        key = key_of(written.mirrored)
        self._mirror.written[key] = written.mirrored
        self.forget_later(key)

    def delete(self, url: str, name: str) -> None:
        store = self.store()
        for cookie in self._mirror.current():
            if key_of(cookie)[0] == name and sent_to(chrome_cookie(cookie), url):
                store.deleteCookie(cookie)
                self._mirror.deleted.add(key_of(cookie))
                self.forget_later(key_of(cookie))

    def forget_later(self, key: CookieKey) -> None:
        QTimer.singleShot(PENDING_MS, lambda: self._mirror.forget_pending(key))
