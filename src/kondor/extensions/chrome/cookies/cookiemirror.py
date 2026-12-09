from collections.abc import Callable
from typing import Any

from PySide6.QtCore import QDateTime
from PySide6.QtNetwork import QNetworkCookie

from kondor.extensions.chrome.cookies.cookieobjects import CookieKey, chrome_cookie, key_of

Change = dict[str, Any]


def change(cookie: QNetworkCookie, cause: str, removed: bool) -> Change:
    return {"removed": removed, "cookie": chrome_cookie(cookie), "cause": cause}


def removal_cause(cookie: QNetworkCookie) -> str:
    expired = cookie.expirationDate() <= QDateTime.currentDateTimeUtc()
    return "expired" if not cookie.isSessionCookie() and expired else "explicit"


class CookieMirror:
    def __init__(self, tell: Callable[[Change], None]) -> None:
        self.known: dict[CookieKey, QNetworkCookie] = {}
        self.removed: dict[CookieKey, QNetworkCookie] = {}
        self.written: dict[CookieKey, QNetworkCookie] = {}
        self.deleted: set[CookieKey] = set()
        self.quiet = True
        self._tell = tell

    def earlier(self, key: CookieKey) -> QNetworkCookie | None:
        return self.written.get(key) or self.known.get(key) or self.removed.get(key)

    def with_same_site_kept(self, cookie: QNetworkCookie) -> QNetworkCookie:
        earlier = self.earlier(key_of(cookie))
        kept = QNetworkCookie(cookie)
        unknown = cookie.sameSitePolicy() == QNetworkCookie.SameSite.Default
        if earlier is not None and unknown and earlier.value() == cookie.value():
            kept.setSameSitePolicy(earlier.sameSitePolicy())
        return kept

    def added(self, cookie: QNetworkCookie) -> None:
        cookie, key = self.with_same_site_kept(cookie), key_of(cookie)
        self.written.pop(key, None)
        before, self.known[key] = self.known.get(key), cookie
        if self.quiet or before == cookie:
            return
        replaced = self.removed.pop(key, None)
        if replaced is not None:
            self._tell(change(replaced, "overwrite", True))
        self._tell(change(cookie, "explicit", False))

    def removed_from_store(self, cookie: QNetworkCookie) -> None:
        key, kept = key_of(cookie), self.with_same_site_kept(cookie)
        self.deleted.discard(key)
        if self.removed.pop(key, None) is not None:
            self.known[key] = kept
            return
        self.known.pop(key, None)
        self.removed[key] = kept

    def report_removals(self) -> None:
        removed, self.removed = self.removed, {}
        for cookie in removed.values():
            self._tell(change(cookie, removal_cause(cookie), True))

    def forget_pending(self, key: CookieKey) -> None:
        self.written.pop(key, None)
        self.deleted.discard(key)

    def current(self) -> list[QNetworkCookie]:
        merged = self.known | self.written
        return [cookie for key, cookie in merged.items() if key not in self.deleted]
