from collections.abc import Iterator

import pytest
from PySide6.QtQml import QQmlEngine
from pytestqt.qtbot import QtBot

from tests.extensions.chrome.tabextras.shimscene import CHROME_FOLDER, Scene, opened_scene

pytestmark = pytest.mark.no_qt_log
SCRIPT_PATH = CHROME_FOLDER / "trueversion/chrometrueversion.js"
STUBS = """
const __kondorTrueVersion = "0.5.9";
window.chrome = { runtime: { getManifest: () => ({ name: "Sample", version: "0.5.9.58439" }) } };
"""


@pytest.fixture
def scene(kondor_engine: QQmlEngine, qtbot: QtBot) -> Iterator[Scene]:
    yield from opened_scene(kondor_engine, qtbot, STUBS + SCRIPT_PATH.read_text())


def test_the_extension_reads_its_own_version(scene: Scene) -> None:
    assert scene.run("chrome.runtime.getManifest().version") == "0.5.9"
    assert scene.run("chrome.runtime.getManifest().name") == "Sample"
