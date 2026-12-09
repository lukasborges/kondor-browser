from pathlib import Path

from PySide6.QtCore import QDateTime
from PySide6.QtNetwork import QNetworkCookie

from kondor.extensions.chrome.cookies.cookieobjects import chrome_cookie
from kondor.extensions.chrome.cookies.savedcookies import saved_cookies
from tests.extensions.chrome.cookies.savedfile import IN_AN_HOUR_MS, expiring, saved

CLOCK_SLACK_SECONDS = 5


def names(storage: Path) -> list[str]:
    return [bytes(cookie.name().data()).decode() for cookie in saved_cookies(storage)]


def test_a_cookie_saved_by_an_earlier_session_is_read(tmp_path: Path) -> None:
    saved(tmp_path)
    cookie = chrome_cookie(saved_cookies(tmp_path)[0])
    described = {key: cookie[key] for key in ("name", "value", "domain", "path", "hostOnly")}
    flags = {key: cookie[key] for key in ("secure", "httpOnly", "sameSite", "session")}
    expected = {"name": "session", "value": "abc", "domain": ".site.test", "path": "/"}
    assert described == expected | {"hostOnly": False}
    assert flags == {"secure": True, "httpOnly": True, "sameSite": "lax", "session": False}


def test_the_saved_expiry_is_kept_to_the_second(tmp_path: Path) -> None:
    saved(tmp_path)
    expected = (QDateTime.currentMSecsSinceEpoch() + IN_AN_HOUR_MS) / 1000
    assert (
        abs(chrome_cookie(saved_cookies(tmp_path)[0])["expirationDate"] - expected)
        < CLOCK_SLACK_SECONDS
    )


def test_a_saved_cookie_without_a_same_site_rule_is_unspecified(tmp_path: Path) -> None:
    saved(tmp_path, samesite=-1)
    assert saved_cookies(tmp_path)[0].sameSitePolicy() == QNetworkCookie.SameSite.Default


def test_cookies_the_browser_drops_when_it_starts_are_left_out(tmp_path: Path) -> None:
    saved(tmp_path, name="kept")
    saved(tmp_path, name="expired", expires_utc=expiring(-IN_AN_HOUR_MS))
    saved(tmp_path, name="of the last session only", has_expires=0, expires_utc=0)
    saved(tmp_path, name="partitioned", top_frame_site_key="https://top.test")
    assert names(tmp_path) == ["kept"]


def test_a_profile_without_saved_cookies_has_none(tmp_path: Path) -> None:
    assert saved_cookies(tmp_path) == []


def test_an_unreadable_cookie_file_is_ignored(tmp_path: Path) -> None:
    (tmp_path / "Cookies").write_text("not a database")
    assert saved_cookies(tmp_path) == []
