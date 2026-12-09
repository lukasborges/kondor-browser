import json
from pathlib import Path

import pytest

from kondor.extensions.chrome.installed import installstore
from kondor.extensions.chrome.installed.installstore import InstallRecord
from tests.extensions.chrome.installed.extensionfolders import write_extension

EXTENSION = "abcdefghijklmnopabcdefghijklmnop"


@pytest.fixture(autouse=True)
def store(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    root = tmp_path / "data" / "chrome-extensions"
    monkeypatch.setattr(installstore, "store_root", lambda: root)
    monkeypatch.setattr(installstore, "wrapped_path_for", lambda _folder: tmp_path / "wrapped")
    return root


def test_records_survive_a_round_trip_through_the_file(store: Path) -> None:
    record = installstore.new_record("store", "1.2")
    installstore.remember(EXTENSION, record)
    assert installstore.read_records() == {EXTENSION: record}
    saved = json.loads((store / "installs.json").read_text(encoding="utf-8"))
    assert saved[EXTENSION]["source"] == "store"
    assert saved[EXTENSION]["enabled"] is True


def test_new_record_knows_its_version_and_install_time() -> None:
    record = installstore.new_record("file", "3.0")
    assert (record.source, record.enabled, record.version) == ("file", True, "3.0")
    assert record.installed_at.startswith("20")


def test_unknown_sources_are_refused() -> None:
    with pytest.raises(ValueError):
        installstore.new_record("folder", "1.0")


def test_enabled_state_is_remembered() -> None:
    installstore.remember(EXTENSION, installstore.new_record("store", "1.0"))
    installstore.remember_enabled(EXTENSION, False)
    assert installstore.read_records()[EXTENSION].enabled is False


def test_forgotten_records_are_gone() -> None:
    installstore.remember(EXTENSION, installstore.new_record("store", "1.0"))
    installstore.forget(EXTENSION)
    assert installstore.read_records() == {}


def test_damaged_records_are_skipped(store: Path) -> None:
    store.mkdir(parents=True)
    good = {"source": "file", "enabled": False, "version": "1", "installed_at": "x"}
    (store / "installs.json").write_text(json.dumps({"a": {"source": "x"}, "b": good}))
    assert installstore.read_records() == {"b": InstallRecord(**good)}


def test_placing_a_folder_replaces_the_older_copy(store: Path, tmp_path: Path) -> None:
    installstore.place_folder(write_extension(tmp_path / "v1", "1.0", extra="old"), EXTENSION)
    (store / EXTENSION / "leftover.js").write_text("old")
    placed = installstore.place_folder(write_extension(tmp_path / "v2", "2.0"), EXTENSION)
    assert placed == store / EXTENSION
    assert json.loads((placed / "manifest.json").read_text())["version"] == "2.0"
    assert not (placed / "leftover.js").exists()


def test_discarding_removes_the_folder_and_its_wrapped_copy(store: Path, tmp_path: Path) -> None:
    installstore.place_folder(write_extension(tmp_path / "v1"), EXTENSION)
    (tmp_path / "wrapped").mkdir()
    installstore.discard_files(EXTENSION)
    assert not (store / EXTENSION).exists()
    assert not (tmp_path / "wrapped").exists()


def test_only_folders_in_the_store_are_installed_ones(store: Path, tmp_path: Path) -> None:
    assert installstore.installed_id_of(str(store / EXTENSION)) == EXTENSION
    assert installstore.installed_id_of(str(tmp_path / EXTENSION)) is None
