from collections.abc import Iterator
from pathlib import Path

import pytest

from kondor.extensions.chrome.installed import installstore
from kondor.extensions.chrome.installed.chromeextensions import ChromeExtensions
from kondor.extensions.install import extensionloader
from tests.extensions.chrome.installed.extensionfolders import FakeProfile


@pytest.fixture
def store(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    root = tmp_path / "data" / "chrome-extensions"
    monkeypatch.setattr(installstore, "store_root", lambda: root)
    return root


@pytest.fixture
def unwrapped(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(extensionloader, "loadable_directory", lambda directory: directory)


@pytest.fixture
def extensions(qapp: object, store: Path) -> Iterator[ChromeExtensions]:
    instance = ChromeExtensions()
    yield instance
    instance.deleteLater()


@pytest.fixture
def profile() -> FakeProfile:
    return FakeProfile()
