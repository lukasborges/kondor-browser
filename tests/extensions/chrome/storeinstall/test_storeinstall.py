import json
from collections.abc import Iterator
from pathlib import Path

import pytest

from kondor.core.settings.settings import Settings
from kondor.extensions.chrome.storeinstall import storeinstall
from kondor.extensions.chrome.storeinstall.storeinstall import StoreInstall
from tests.extensions.chrome.store.crxbuilder import crx3, zip_of

KEY = b"0\x82\x01\x22 not a real key but stable bytes"
REMOTE_CONTROL = "remoteControlEnabled"


def crx_with(manifest: dict[str, object]) -> bytes:
    return crx3([KEY], zip_of({"manifest.json": json.dumps(manifest).encode()}))


class FakeExtensions:
    def __init__(self) -> None:
        self.installed: list[tuple[Path, str]] = []

    def install_folder(self, unpacked: Path, source: str) -> str:
        assert (unpacked / "manifest.json").is_file()
        self.installed.append((unpacked, source))
        return "installed-id"


@pytest.fixture
def fake_extensions(monkeypatch: pytest.MonkeyPatch) -> FakeExtensions:
    fake = FakeExtensions()
    monkeypatch.setattr(storeinstall.ChromeExtensions, "instance", lambda: fake)
    return fake


@pytest.fixture
def flow(qapp: object, fake_extensions: FakeExtensions) -> Iterator[StoreInstall]:
    saved = Settings.instance().property(REMOTE_CONTROL)
    Settings.instance().setProperty(REMOTE_CONTROL, False)
    instance = StoreInstall()
    yield instance
    Settings.instance().setProperty(REMOTE_CONTROL, saved)
    instance.deleteLater()


def file_with(tmp_path: Path, manifest: dict[str, object]) -> str:
    path = tmp_path / "sample.crx"
    path.write_bytes(crx_with(manifest))
    return str(path)


def test_a_crx_file_is_checked_before_it_is_added(flow: StoreInstall, tmp_path: Path) -> None:
    manifest = {"manifest_version": 3, "name": "Sample", "version": "2.1"}
    flow.startFromFile(file_with(tmp_path, manifest))
    assert flow.state == "confirming"
    assert flow.name == "Sample"
    assert flow.check["version"] == "2.1"


def test_confirming_installs_the_unpacked_folder(
    flow: StoreInstall, tmp_path: Path, fake_extensions: FakeExtensions
) -> None:
    flow.startFromFile(file_with(tmp_path, {"manifest_version": 3, "name": "S", "version": "1"}))
    flow.confirm(False)
    assert [source for _, source in fake_extensions.installed] == ["file"]
    assert flow.state == "idle"


def test_choosing_remote_control_turns_it_on_and_asks_for_a_restart(
    flow: StoreInstall, tmp_path: Path
) -> None:
    manifest = {"manifest_version": 3, "name": "D", "version": "1", "permissions": ["debugger"]}
    flow.startFromFile(file_with(tmp_path, manifest))
    assert flow.check["verdict"] == "partial"
    added: list[tuple[str, str, bool]] = []
    flow.added.connect(lambda *values: added.append(values))
    flow.confirm(True)
    assert added == [("installed-id", "D", True)]
    assert Settings.instance().property(REMOTE_CONTROL) is True


def test_a_broken_file_fails_with_a_message(flow: StoreInstall, tmp_path: Path) -> None:
    path = tmp_path / "broken.crx"
    path.write_bytes(b"not a crx")
    flow.startFromFile(str(path))
    assert flow.state == "failed"
    assert flow.error != ""


def test_cancel_goes_back_to_idle(flow: StoreInstall, tmp_path: Path) -> None:
    flow.startFromFile(file_with(tmp_path, {"manifest_version": 3, "name": "S", "version": "1"}))
    flow.cancel()
    assert flow.state == "idle"
    assert flow.check == {}


def test_a_link_that_is_not_an_extension_is_refused(flow: StoreInstall) -> None:
    assert not flow.startFromLink("https://example.com/")
    assert flow.state == "idle"
