import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any

from PySide6.QtCore import QDateTime, QTimeZone
from PySide6.QtNetwork import QNetworkCookie

DATABASE_NAME = "Cookies"
MS_FROM_1601_TO_1970 = 11_644_473_600_000
SAME_SITE_BY_NUMBER = {
    0: QNetworkCookie.SameSite.None_,
    1: QNetworkCookie.SameSite.Lax,
    2: QNetworkCookie.SameSite.Strict,
}
UNEXPIRED_UNPARTITIONED = (
    "SELECT host_key, name, value, path, expires_utc, is_secure, is_httponly, samesite "
    "FROM cookies WHERE top_frame_site_key = '' AND has_expires = 1 AND expires_utc > ?"
)

Row = tuple[Any, ...]


def microseconds_since_1601() -> int:
    return (int(QDateTime.currentMSecsSinceEpoch()) + MS_FROM_1601_TO_1970) * 1000


def expiry_of(microseconds: int) -> QDateTime:
    since_1970 = microseconds // 1000 - MS_FROM_1601_TO_1970
    return QDateTime.fromMSecsSinceEpoch(since_1970, QTimeZone.utc())


def read_without_locking(database: Path) -> list[Row]:
    address = f"{database.as_uri()}?mode=ro&immutable=1"
    with closing(sqlite3.connect(address, uri=True)) as connection:
        return connection.execute(UNEXPIRED_UNPARTITIONED, (microseconds_since_1601(),)).fetchall()


def rows_of(database: Path) -> list[Row]:
    if not database.is_file():
        return []
    try:
        return read_without_locking(database)
    except sqlite3.Error:
        return []


def cookie_of(row: Row) -> QNetworkCookie:
    host, name, value, path, expires, secure, http_only, same_site = row
    cookie = QNetworkCookie(str(name).encode(), str(value).encode())
    cookie.setDomain(str(host))
    cookie.setPath(str(path))
    cookie.setExpirationDate(expiry_of(int(expires)))
    cookie.setSecure(bool(secure))
    cookie.setHttpOnly(bool(http_only))
    cookie.setSameSitePolicy(SAME_SITE_BY_NUMBER.get(same_site, QNetworkCookie.SameSite.Default))
    return cookie


def saved_cookies(storage: Path) -> list[QNetworkCookie]:
    return [cookie_of(row) for row in rows_of(storage / DATABASE_NAME)]
