from typing import Any

import pytest
from PySide6.QtCore import QDateTime
from PySide6.QtNetwork import QNetworkCookie

from kondor.extensions.chrome.cookies.cookiestore import REPORT_DELAY_MS
from tests.extensions.chrome.cookies.conftest import (
    EXTENSION,
    PAGE,
    Browser,
    add,
    call,
    page_cookie,
)

pytestmark = pytest.mark.no_qt_log


def test_an_added_cookie_is_told_to_extensions_that_reach_it(browser: Browser) -> None:
    add(browser, page_cookie("sid", "www.site.test"))
    [(extension_id, event, [details])] = browser.events
    assert (extension_id, event) == (EXTENSION, "cookies.onChanged")
    assert (details["removed"], details["cause"]) == (False, "explicit")
    assert details["cookie"]["name"] == "sid"


def test_cookies_loaded_at_start_are_not_told(browser: Browser) -> None:
    browser.cookies._mirror.quiet = True
    add(browser, page_cookie("sid", "www.site.test"))
    assert browser.events == []
    assert len(call("getAll", {})) == 1


def test_a_cookie_seen_again_unchanged_is_not_told(browser: Browser) -> None:
    add(browser, page_cookie("sid", "www.site.test"), page_cookie("sid", "www.site.test"))
    assert len(browser.events) == 1


def causes_told(browser: Browser) -> list[tuple[bool, str]]:
    return [(event[2][0]["removed"], event[2][0]["cause"]) for event in browser.events]


def test_an_overwritten_cookie_is_told_as_overwrite(browser: Browser) -> None:
    add(browser, page_cookie("sid", "www.site.test"))
    browser.store.cookieRemoved.emit(page_cookie("sid", "www.site.test"))
    add(browser, changed_value(page_cookie("sid", "www.site.test")))
    assert causes_told(browser)[1:] == [(True, "overwrite"), (False, "explicit")]


def changed_value(cookie: QNetworkCookie) -> QNetworkCookie:
    cookie.setValue(b"new")
    return cookie


def test_a_cookie_set_again_with_the_same_value_stays(browser: Browser, qtbot: Any) -> None:
    kept = page_cookie("sid", "www.site.test")
    add(browser, kept)
    browser.store.cookieRemoved.emit(kept)
    browser.store.cookieRemoved.emit(kept)
    qtbot.wait(REPORT_DELAY_MS * 2)
    assert causes_told(browser) == [(False, "explicit")]
    assert len(call("getAll", {})) == 1


def test_a_removed_cookie_is_told_with_its_cause(browser: Browser, qtbot: Any) -> None:
    expired = page_cookie("old", "www.site.test")
    expired.setExpirationDate(QDateTime.currentDateTimeUtc().addSecs(-60))
    browser.store.cookieRemoved.emit(page_cookie("sid", "www.site.test"))
    browser.store.cookieRemoved.emit(expired)
    expected = [(True, "explicit"), (True, "expired")]
    qtbot.waitUntil(lambda: causes_told(browser) == expected)


def test_a_cookie_set_by_an_extension_keeps_its_same_site(browser: Browser) -> None:
    call("set", {"url": PAGE, "name": "theme", "value": "dark", "sameSite": "strict"})
    stored = browser.store.set_calls[0][0]
    stored.setSameSitePolicy(QNetworkCookie.SameSite.Default)
    stored.setDomain("www.site.test")
    add(browser, stored)
    assert call("get", {"url": PAGE, "name": "theme"})["sameSite"] == "strict"
    assert browser.events[0][2][0]["cookie"]["sameSite"] == "strict"
