import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any

from PySide6.QtCore import QDateTime

from kondor.extensions.chrome.cookies.savedcookies import MS_FROM_1601_TO_1970

COLUMNS = (
    "host_key, top_frame_site_key, name, value, path, expires_utc, "
    "is_secure, is_httponly, has_expires, samesite"
)
IN_AN_HOUR_MS = 3_600_000


def expiring(after_ms: int) -> int:
    return (QDateTime.currentMSecsSinceEpoch() + after_ms + MS_FROM_1601_TO_1970) * 1000


def saved(storage: Path, **changed: Any) -> None:
    row = {
        "host_key": ".site.test",
        "top_frame_site_key": "",
        "name": "session",
        "value": "abc",
        "path": "/",
        "expires_utc": expiring(IN_AN_HOUR_MS),
        "is_secure": 1,
        "is_httponly": 1,
        "has_expires": 1,
        "samesite": 1,
    } | changed
    with closing(sqlite3.connect(storage / "Cookies")) as database:
        database.execute(f"CREATE TABLE IF NOT EXISTS cookies ({COLUMNS})")
        database.execute(
            f"INSERT INTO cookies ({COLUMNS}) VALUES (?,?,?,?,?,?,?,?,?,?)", tuple(row.values())
        )
        database.commit()
