from pathlib import Path
from typing import Any

import pytest

from kondor.browser.profile.profilemanager import ProfileManager
from kondor.extensions.chrome.chromeobjects import ChromeError
from kondor.extensions.chrome.cookies.cookiecalls import COOKIE_HANDLERS
from kondor.extensions.chrome.cookies.cookiestore import ChromeCookies
from tests.extensions.chrome.cookies.conftest import (
    ELSEWHERE,
    EXTENSION,
    PAGE,
    WITHOUT_PERMISSION,
    Browser,
    FakeStore,
    add,
    call,
    page_cookie,
)
from tests.extensions.chrome.cookies.savedfile import saved

pytestmark = pytest.mark.no_qt_log


def test_watching_loads_every_cookie(browser: Browser) -> None:
    assert browser.store.loaded


def test_get_all_lists_cookies_as_chrome_does(browser: Browser) -> None:
    add(browser, page_cookie("sid", "www.site.test"))
    assert call("getAll", {}) == [
        {
            "name": "sid",
            "value": "v-sid",
            "domain": "www.site.test",
            "hostOnly": True,
            "path": "/",
            "secure": False,
            "httpOnly": False,
            "sameSite": "unspecified",
            "session": True,
            "storeId": "0",
        }
    ]


def test_get_all_hides_cookies_outside_host_permissions(browser: Browser) -> None:
    add(browser, page_cookie("sid", "www.site.test"), page_cookie("x", "other.test"))
    assert [cookie["name"] for cookie in call("getAll", {})] == ["sid"]
    assert call("getAll", {}, ELSEWHERE) == []


def test_get_all_filters_by_url_domain_and_name(browser: Browser) -> None:
    add(browser, page_cookie("a", ".site.test"), page_cookie("b", "www.site.test", "/account"))
    add(browser, page_cookie("c", "shop.site.test"))
    assert [c["name"] for c in call("getAll", {"url": PAGE})] == ["b", "a"]
    assert [c["name"] for c in call("getAll", {"domain": "shop.site.test"})] == ["c"]
    assert [c["name"] for c in call("getAll", {"name": "a", "session": True})] == ["a"]


def test_get_all_without_the_cookies_permission_is_rejected(browser: Browser) -> None:
    with pytest.raises(ChromeError, match="cookies"):
        call("getAll", {}, WITHOUT_PERMISSION)


def test_an_unknown_store_is_rejected(browser: Browser) -> None:
    with pytest.raises(ChromeError, match="Invalid cookie store id"):
        call("getAll", {"storeId": "1"})


def test_get_returns_the_cookie_with_the_longest_path(browser: Browser) -> None:
    add(browser, page_cookie("a", ".site.test"), page_cookie("a", "www.site.test", "/account"))
    assert call("get", {"url": PAGE, "name": "a"})["path"] == "/account"
    assert call("get", {"url": PAGE, "name": "missing"}) is None


def test_get_without_host_permission_is_rejected(browser: Browser) -> None:
    with pytest.raises(ChromeError, match="No host permissions"):
        call("get", {"url": "https://other.test/", "name": "a"})


def test_set_writes_a_host_only_cookie_and_returns_it(browser: Browser) -> None:
    cookie = call("set", {"url": PAGE, "name": "theme", "value": "dark", "sameSite": "lax"})
    stored, origin = browser.store.set_calls[0]
    assert (stored.domain(), stored.path(), origin.toString()) == ("", "/account", PAGE)
    assert cookie["domain"] == "www.site.test" and cookie["hostOnly"]
    assert cookie["sameSite"] == "lax"
    assert call("get", {"url": PAGE, "name": "theme"})["value"] == "dark"


def test_set_with_a_domain_writes_a_domain_cookie(browser: Browser) -> None:
    expires = 2000000000
    details = {"url": PAGE, "name": "t", "domain": "site.test", "expirationDate": expires}
    cookie = call("set", details)
    assert (cookie["domain"], cookie["hostOnly"]) == (".site.test", False)
    assert (cookie["session"], cookie["expirationDate"]) == (False, expires)


def test_set_rejects_cookies_chrome_rejects(browser: Browser) -> None:
    for details in (
        {"url": "http://www.site.test/", "name": "s", "secure": True},
        {"url": PAGE, "name": "s", "sameSite": "no_restriction"},
        {"url": PAGE, "name": "s", "domain": "elsewhere.test"},
    ):
        with pytest.raises(ChromeError, match="Failed to parse or set cookie"):
            call("set", details)


def test_remove_deletes_the_matching_cookies(browser: Browser) -> None:
    add(browser, page_cookie("a", ".site.test"), page_cookie("b", ".site.test"))
    assert call("remove", {"url": PAGE, "name": "a"}) == {
        "url": PAGE,
        "name": "a",
        "storeId": "0",
    }
    assert [bytes(cookie.name().data()) for cookie in browser.store.deleted] == [b"a"]
    assert [cookie["name"] for cookie in call("getAll", {})] == ["b"]


def test_cookie_stores_list_the_single_store(browser: Browser) -> None:
    assert COOKIE_HANDLERS["cookies.getAllCookieStores"]([EXTENSION]) == [{"id": "0", "tabIds": []}]


class DefaultProfile:
    def __init__(self, store: FakeStore, storage: Path) -> None:
        self.store = store
        self.storage = storage

    def persistentStoragePath(self) -> str:
        return str(self.storage)

    def defaultProfile(self) -> "DefaultProfile":
        return self

    def cookieStore(self) -> FakeStore:
        return self.store


def test_only_the_normal_profile_store_is_watched(
    qapp: Any, monkeypatch: Any, tmp_path: Path
) -> None:
    store, cookies = FakeStore(), ChromeCookies()
    monkeypatch.setattr(ProfileManager, "instance", lambda: DefaultProfile(store, tmp_path))
    cookies.register(EXTENSION)
    assert cookies.store() is store and store.loaded


def test_cookies_saved_before_this_session_are_known_from_the_start(
    qapp: Any, monkeypatch: Any, tmp_path: Path
) -> None:
    saved(tmp_path, name="from an earlier session")
    cookies = ChromeCookies()
    monkeypatch.setattr(ProfileManager, "instance", lambda: DefaultProfile(FakeStore(), tmp_path))
    cookies.register(EXTENSION)
    assert [cookie["name"] for cookie in cookies.cookies()] == ["from an earlier session"]
