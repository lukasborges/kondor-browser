from pathlib import Path

import pytest

from kondor.extensions.chrome.chromeobjects import ChromeError
from kondor.extensions.chrome.downloads.downloadcalls import DOWNLOAD_HANDLERS
from tests.downloads.fakedownload import State
from tests.extensions.chrome.downloads.conftest import (
    EXTENSION,
    FILE_URL,
    OPENER,
    WITHOUT_PERMISSION,
    Browser,
    Reason,
)

pytestmark = pytest.mark.no_qt_log
OWN_URL = "https://example.org/kondor.zip"


def test_extension_download_gets_an_id_and_appears_as_created(browser: Browser) -> None:
    chrome_id = browser.call("download", {"url": FILE_URL})
    browser.arrive()
    created = browser.heard("onCreated")[0]
    assert (created["id"], created["state"], created["danger"]) == (
        chrome_id,
        "in_progress",
        "safe",
    )
    assert (created["byExtensionId"], created["byExtensionName"]) == (EXTENSION, "Saver")
    assert created["filename"] == str(browser.folder / "report.txt")


def test_filename_with_folders_lands_in_a_subfolder(browser: Browser) -> None:
    browser.call("download", {"url": FILE_URL, "filename": "notes/today.txt"})
    browser.arrive()
    assert browser.heard("onCreated")[0]["filename"] == str(browser.folder / "notes" / "today.txt")


def test_existing_file_gets_a_unique_name_unless_overwritten(browser: Browser) -> None:
    (browser.folder / "report.txt").write_text("old")
    browser.call("download", {"url": FILE_URL})
    browser.arrive()
    browser.call("download", {"url": FILE_URL, "conflictAction": "overwrite"})
    browser.arrive()
    names = [Path(item["filename"]).name for item in browser.heard("onCreated")]
    assert names == ["report (1).txt", "report.txt"]


@pytest.mark.parametrize(
    "options",
    [
        {"url": FILE_URL, "filename": "../escape.txt"},
        {"url": FILE_URL, "filename": "/etc/passwd"},
        {"url": FILE_URL, "method": "POST", "body": "a=1"},
        {"url": "javascript:alert(1)"},
        {"url": FILE_URL, "conflictAction": "ask"},
    ],
)
def test_bad_download_requests_are_rejected(browser: Browser, options: dict[str, str]) -> None:
    with pytest.raises(ChromeError):
        browser.call("download", options)


def test_kondor_downloads_are_visible_but_private_ones_are_not(browser: Browser) -> None:
    browser.arrive(OWN_URL)
    browser.arrive("https://example.org/secret.zip", True)
    found = browser.call("search", {})
    assert [item["url"] for item in found] == [OWN_URL]
    assert "byExtensionId" not in found[0]
    assert len(browser.heard("onCreated")) == 1


def test_completion_is_reported_as_a_delta(browser: Browser) -> None:
    download = browser.arrive(OWN_URL)
    download.set_state(State.DownloadInProgress)
    download.set_bytes(10, 100)
    (browser.folder / "kondor.zip").write_bytes(b"x" * 100)
    download.set_state(State.DownloadCompleted)
    changes = browser.heard("onChanged")
    assert changes[-1]["state"] == {"previous": "in_progress", "current": "complete"}
    assert "current" in changes[-1]["endTime"] and "bytesReceived" not in changes[-1]
    assert changes[0] == {
        "id": 1,
        "totalBytes": {"previous": 0, "current": 100},
        "fileSize": {"previous": 0, "current": 100},
    }


def test_pause_resume_and_cancel_drive_the_download(browser: Browser) -> None:
    download = browser.arrive(OWN_URL)
    download.set_state(State.DownloadInProgress)
    browser.call("pause", 1)
    assert browser.call("search", {"id": 1})[0]["canResume"] is True
    browser.call("resume", 1)
    browser.call("cancel", 1)
    item = browser.call("search", {"id": 1})[0]
    assert (item["state"], item["error"], item["paused"]) == ("interrupted", "USER_CANCELED", False)
    with pytest.raises(ChromeError):
        browser.call("pause", 1)


def test_interrupt_reason_becomes_chrome_error_name(browser: Browser) -> None:
    download = browser.arrive(OWN_URL)
    download.reason = Reason.ServerBadContent
    download.set_state(State.DownloadInterrupted)
    assert browser.call("search", {})[0]["error"] == "SERVER_BAD_CONTENT"


def test_erase_removes_from_kondor_and_reports_the_ids(browser: Browser) -> None:
    browser.arrive(OWN_URL)
    browser.arrive(FILE_URL)
    assert browser.call("erase", {"url": FILE_URL}) == [2]
    assert browser.model.rowCount() == 1
    assert browser.heard("onErased") == [2]


def test_remove_file_deletes_a_completed_file(browser: Browser) -> None:
    download = browser.arrive(FILE_URL)
    with pytest.raises(ChromeError, match="complete"):
        browser.call("removeFile", 1)
    (browser.folder / "report.txt").write_text("done")
    download.set_state(State.DownloadCompleted)
    browser.call("removeFile", 1)
    assert not (browser.folder / "report.txt").exists()
    assert browser.heard("onChanged")[-1]["exists"] == {"previous": True, "current": False}


def test_unknown_id_is_rejected(browser: Browser) -> None:
    with pytest.raises(ChromeError, match="Invalid download id"):
        browser.call("pause", 99)


def test_extension_without_permission_neither_calls_nor_hears(browser: Browser) -> None:
    browser.arrive(OWN_URL)
    with pytest.raises(ChromeError, match="downloads"):
        DOWNLOAD_HANDLERS["downloads.search"]([WITHOUT_PERMISSION, {}])
    assert browser.heard("onCreated", WITHOUT_PERMISSION) == []
    assert len(browser.heard("onCreated", OPENER)) == 1


def test_open_needs_the_open_permission(browser: Browser) -> None:
    browser.arrive(OWN_URL)
    with pytest.raises(ChromeError, match="downloads.open"):
        browser.call("open", 1)
    with pytest.raises(ChromeError, match="complete"):
        DOWNLOAD_HANDLERS["downloads.open"]([OPENER, 1])


def test_ui_options_are_accepted(browser: Browser) -> None:
    assert browser.call("setUiOptions", {"enabled": False}) is None
    assert browser.call("setShelfEnabled", False) is None
