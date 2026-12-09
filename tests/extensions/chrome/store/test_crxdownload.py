from typing import Any

from PySide6.QtNetwork import QNetworkAccessManager
from pytestqt.qtbot import QtBot

from kondor.extensions.chrome.store.crxdownload import CrxDownload, download_url
from tests.extensions.chrome.store.crxbuilder import EXTENSION_KEY, crx3, zip_of
from tests.extensions.pageserver import PageServer

ID = "cjpalhdlnbpafiamejdnhcphjbkeiagm"
WAIT_MILLISECONDS = 10000


def download_from(qtbot: QtBot, server: PageServer, outcome: str) -> Any:
    task = CrxDownload(QNetworkAccessManager())
    task.service = server.url("/crx").toString()
    with qtbot.waitSignal(getattr(task, outcome), timeout=WAIT_MILLISECONDS) as blocker:
        task.start(ID)
    return blocker.args[0]


def test_url_asks_the_update_service_for_a_redirect() -> None:
    url = download_url(ID).toString()
    assert url.startswith("https://clients2.google.com/service/update2/crx?response=redirect")
    assert "acceptformat=crx2,crx3" in url
    assert url.endswith(f"&x=id%3D{ID}%26uc")
    assert "prodversion=1" in url


def test_delivers_a_crx(qtbot: QtBot) -> None:
    crx = crx3([EXTENSION_KEY], zip_of({"manifest.json": b"{}"}))
    server = PageServer({}, default_body=crx)
    assert download_from(qtbot, server, "finished") == crx
    assert server.requests[0].startswith("/crx?response=redirect")


def test_a_reply_that_is_not_a_crx_fails(qtbot: QtBot) -> None:
    server = PageServer({}, default_body=b"<html>gone</html>")
    assert "not available" in download_from(qtbot, server, "failed")


def test_a_missing_extension_fails(qtbot: QtBot) -> None:
    assert download_from(qtbot, PageServer({}), "failed")
