from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from PySide6.QtCore import QObject
from PySide6.QtWebEngineQuick import QQuickWebEngineProfile

from kondor.extensions.chrome.action.chromeactions import ChromeActions
from kondor.extensions.chrome.installed.chromeextensions import ChromeExtensions
from kondor.extensions.chrome.installed.extensionid import id_from_key
from tests.extensions.chrome.installed.extensionfolders import KEY, NAME, write_extension

pytestmark = pytest.mark.no_qt_log
EXTENSION = id_from_key(KEY)
LOAD_TIMEOUT = 20000


@pytest.fixture(autouse=True)
def own_action_buttons(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ChromeActions, "_instance", ChromeActions())


@pytest.fixture
def loaded(qapp: object, store: Path) -> Iterator[ChromeExtensions]:
    owner = QObject()
    extensions = ChromeExtensions(owner)
    extensions.load_installed(QQuickWebEngineProfile("kondor-installed-test", owner))
    yield extensions
    owner.deleteLater()


def install(qtbot: Any, extensions: ChromeExtensions, folder: Path) -> None:
    with qtbot.waitSignal(extensions.installed, timeout=LOAD_TIMEOUT) as blocker:
        extensions.install_folder(folder, "file")
    assert blocker.args == [EXTENSION]


def test_installed_extension_loads_with_the_id_from_its_key(
    qtbot: Any, loaded: ChromeExtensions, tmp_path: Path
) -> None:
    install(qtbot, loaded, write_extension(tmp_path / "v1"))
    info = loaded.info_for(EXTENSION)
    assert info is not None and info.isEnabled()
    assert info.name() == NAME


def test_update_turn_off_and_remove_in_a_live_profile(
    qtbot: Any, loaded: ChromeExtensions, tmp_path: Path
) -> None:
    install(qtbot, loaded, write_extension(tmp_path / "v1"))
    install(qtbot, loaded, write_extension(tmp_path / "v2", "2.0"))
    assert loaded.extensions()[0]["version"] == "2.0"
    loaded.setEnabled(EXTENSION, False)
    qtbot.waitUntil(lambda: not loaded.extensions()[0]["enabled"], timeout=LOAD_TIMEOUT)
    loaded.remove(EXTENSION)
    qtbot.waitUntil(lambda: loaded.info_for(EXTENSION) is None, timeout=LOAD_TIMEOUT)
    assert loaded.extensions() == []
