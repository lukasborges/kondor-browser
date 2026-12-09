import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pytest
from PySide6.QtCore import QObject, QUrl, Signal
from PySide6.QtNetwork import QNetworkCookie

from kondor.extensions.chrome.apievents.apievents import ChromeApiEvents
from kondor.extensions.chrome.cookies.cookiecalls import COOKIE_HANDLERS
from kondor.extensions.chrome.cookies.cookiestore import ChromeCookies
from kondor.extensions.chrome.permissions import permissionstore
from kondor.extensions.chrome.permissions.chromepermissions import ChromePermissions

EXTENSION = "abcdefghijklmnopabcdefghijklmnop"
ELSEWHERE = "ponmlkjihgfedcbaponmlkjihgfedcba"
WITHOUT_PERMISSION = "aaaabbbbccccddddaaaabbbbccccdddd"
MANIFESTS = {
    EXTENSION: {"permissions": ["cookies"], "host_permissions": ["*://*.site.test/*"]},
    ELSEWHERE: {"permissions": ["cookies"], "host_permissions": ["https://other.test/*"]},
    WITHOUT_PERMISSION: {"host_permissions": ["<all_urls>"]},
}


class FakeStore(QObject):
    cookieAdded = Signal(QNetworkCookie)
    cookieRemoved = Signal(QNetworkCookie)

    def __init__(self) -> None:
        super().__init__()
        self.loaded = False
        self.set_calls: list[tuple[QNetworkCookie, QUrl]] = []
        self.deleted: list[QNetworkCookie] = []

    def loadAllCookies(self) -> None:
        self.loaded = True

    def setCookie(self, cookie: QNetworkCookie, origin: QUrl) -> None:
        self.set_calls.append((cookie, origin))

    def deleteCookie(self, cookie: QNetworkCookie) -> None:
        self.deleted.append(cookie)


@dataclass
class Browser:
    store: FakeStore
    cookies: ChromeCookies
    events: list[tuple[str, str, list[Any]]] = field(default_factory=list)


def register_extensions(folder: Path, cookies: ChromeCookies) -> None:
    permissions = ChromePermissions()
    for extension_id, manifest in MANIFESTS.items():
        (folder / extension_id).mkdir()
        (folder / extension_id / "manifest.json").write_text(json.dumps(manifest))
        permissions.register(extension_id, folder / extension_id)
        cookies.register(extension_id)
    ChromePermissions._instance = permissions


@pytest.fixture
def browser(qapp: object, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Browser:
    monkeypatch.setattr(permissionstore, "store_path", lambda: tmp_path / "granted.json")
    monkeypatch.setattr(ChromePermissions, "_instance", None)
    found = Browser(FakeStore(), ChromeCookies())
    monkeypatch.setattr(ChromeCookies, "_instance", found.cookies)
    found.cookies.watch(found.store)  # type: ignore[arg-type]
    register_extensions(tmp_path, found.cookies)
    found.cookies.finish_loading()
    events = ChromeApiEvents()
    monkeypatch.setattr(ChromeApiEvents, "_instance", events)
    events.happened.connect(lambda *event: found.events.append(event))
    return found


PAGE = "https://www.site.test/account/settings"


def call(method: str, details: dict[str, Any], extension_id: str = EXTENSION) -> Any:
    return COOKIE_HANDLERS[f"cookies.{method}"]([extension_id, details])


def page_cookie(name: str, domain: str, path: str = "/") -> QNetworkCookie:
    cookie = QNetworkCookie(name.encode(), b"v-" + name.encode())
    cookie.setDomain(domain)
    cookie.setPath(path)
    return cookie


def add(browser: Browser, *cookies: QNetworkCookie) -> None:
    for cookie in cookies:
        browser.store.cookieAdded.emit(cookie)
