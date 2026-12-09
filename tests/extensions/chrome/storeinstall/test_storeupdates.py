import json
from pathlib import Path

import pytest

from kondor.extensions.chrome.store.crxpackage import package_id
from kondor.extensions.chrome.storeinstall import storeupdates
from kondor.extensions.chrome.storeinstall.storeupdates import StoreUpdates, newer_ids
from tests.extensions.chrome.store.crxbuilder import crx3, zip_of

KEY = b"update test key bytes"


def crx_with(manifest: dict[str, object]) -> bytes:
    return crx3([KEY], zip_of({"manifest.json": json.dumps(manifest).encode()}))


class FakeExtensions:
    def __init__(self, versions: dict[str, str]) -> None:
        self.versions = versions
        self.installed: list[str] = []

    def store_ids_and_versions(self) -> dict[str, str]:
        return self.versions

    def install_folder(self, unpacked: Path, source: str) -> str:
        self.installed.append(json.loads((unpacked / "manifest.json").read_text())["version"])
        return "id"


@pytest.fixture
def updates(qapp: object, monkeypatch: pytest.MonkeyPatch) -> StoreUpdates:
    instance = StoreUpdates()
    monkeypatch.setattr(instance.download, "start", lambda extension_id: None)
    return instance


def use(monkeypatch: pytest.MonkeyPatch, fake: FakeExtensions) -> FakeExtensions:
    monkeypatch.setattr(storeupdates.ChromeExtensions, "instance", lambda: fake)
    return fake


def test_only_newer_versions_are_updated() -> None:
    offers = {"a": "2.0", "b": "1.0", "c": "1.0.1"}
    assert newer_ids(offers, {"a": "1.9", "b": "1.0", "c": "1.0"}) == ["a", "c"]


def test_a_newer_store_version_is_installed(
    updates: StoreUpdates, monkeypatch: pytest.MonkeyPatch
) -> None:
    crx = crx_with({"manifest_version": 3, "name": "U", "version": "2"})
    fake = use(monkeypatch, FakeExtensions({package_id(crx): "1"}))
    updates.queue({package_id(crx): "2"})
    updates.install(crx)
    assert fake.installed == ["2"]
    assert updates.pending == []


def test_a_package_with_another_id_is_not_installed(
    updates: StoreUpdates, monkeypatch: pytest.MonkeyPatch
) -> None:
    crx = crx_with({"manifest_version": 3, "name": "U", "version": "2"})
    fake = use(monkeypatch, FakeExtensions({"someone-else": "1"}))
    updates.queue({"someone-else": "2"})
    updates.install(crx)
    assert fake.installed == []
