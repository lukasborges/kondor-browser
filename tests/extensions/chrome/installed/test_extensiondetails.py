import json
from pathlib import Path

from PySide6.QtCore import QUrl

from kondor.extensions.chrome.installed.extensiondetails import describe
from tests.extensions.chrome.installed.extensionfolders import NAME, write_extension

EXTENSION = "abcdefghijklmnopabcdefghijklmnop"


def test_details_come_from_the_manifest_when_not_loaded(tmp_path: Path) -> None:
    folder = write_extension(tmp_path / "e", "1.4", description="Does things")
    details = describe(EXTENSION, folder, None)
    assert details["id"] == EXTENSION
    assert (details["name"], details["version"]) == (NAME, "1.4")
    assert details["description"] == "Does things"
    assert (details["iconSource"], details["optionsUrl"]) == ("", "")


def test_largest_icon_is_offered_as_a_file_url(tmp_path: Path) -> None:
    icons = {"16": "small.png", "128": "/big.png", "48": "mid.png"}
    folder = write_extension(tmp_path / "e", icons=icons)
    (folder / "big.png").write_bytes(b"png")
    expected = QUrl.fromLocalFile(str(folder / "big.png")).toString()
    assert describe(EXTENSION, folder, None)["iconSource"] == expected


def test_options_page_becomes_an_extension_url(tmp_path: Path) -> None:
    folder = write_extension(tmp_path / "e", options_ui={"page": "options.html"})
    url = describe(EXTENSION, folder, None)["optionsUrl"]
    assert url == f"chrome-extension://{EXTENSION}/options.html"


def test_localized_names_are_resolved(tmp_path: Path) -> None:
    folder = write_extension(tmp_path / "e", name="__MSG_appName__", default_locale="en")
    messages = folder / "_locales" / "en" / "messages.json"
    messages.parent.mkdir(parents=True)
    messages.write_text(json.dumps({"appName": {"message": "Localized"}}))
    assert describe(EXTENSION, folder, None)["name"] == "Localized"
