from pathlib import Path

import pytest

from kondor.extensions.chrome.chromecalls import HANDLERS
from kondor.extensions.chrome.menus import menustore
from kondor.extensions.chrome.startup import installrecord

EXTENSION = "abcdefghijklmnop"


@pytest.fixture(autouse=True)
def record(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    path = tmp_path / "profile" / "versions.json"
    monkeypatch.setattr(installrecord, "record_path", lambda: path)
    monkeypatch.setattr(menustore, "store_path", lambda: tmp_path / "profile" / "menus.json")
    return path


def details(extension_id: str, version: str) -> object:
    return HANDLERS["kondor.installDetails"]([extension_id, version])


def test_first_start_of_an_extension_is_an_install() -> None:
    assert details(EXTENSION, "1.0") == {"reason": "install"}


def test_same_version_again_reports_nothing() -> None:
    details(EXTENSION, "1.0")
    assert details(EXTENSION, "1.0") is None


def test_new_version_is_an_update_from_the_previous_one() -> None:
    details(EXTENSION, "1.0")
    assert details(EXTENSION, "1.1") == {"reason": "update", "previousVersion": "1.0"}
    assert details(EXTENSION, "1.1") is None


def test_each_extension_has_its_own_record() -> None:
    details(EXTENSION, "1.0")
    assert details("another extension", "1.0") == {"reason": "install"}
    assert details(EXTENSION, "1.0") is None


def test_unreadable_record_counts_as_empty(record: Path) -> None:
    record.parent.mkdir(parents=True)
    record.write_text("not json")
    assert details(EXTENSION, "1.0") == {"reason": "install"}
