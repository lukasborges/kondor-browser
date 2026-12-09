import json
from collections.abc import Iterator

import pytest
from PySide6.QtQml import QQmlEngine
from pytestqt.qtbot import QtBot

from tests.extensions.chrome.tabextras.shimscene import CHROME_FOLDER, Scene, opened_scene

pytestmark = pytest.mark.no_qt_log
SCRIPT_PATH = CHROME_FOLDER / "shim/chromescripting.js"
ROOT = "chrome-extension://own/"
STUBS = """
window.fetched = []; window.outcome = null;
window.chrome = { runtime: { getURL: (path) => "chrome-extension://own/" + path } };
window.fetch = (address) => {
    fetched.push(address);
    return Promise.resolve({ text: () => "code of " + address });
};
function __kondorChromeNamespace() { return {}; }
function __kondorChromeDefine(owner, name, value) { owner[name] = value; }
function read(path) {
    window.outcome = null;
    __kondorExtensionFile(path).then(
        (text) => { window.outcome = text; },
        (error) => { window.outcome = "refused: " + error.message; });
}
"""


@pytest.fixture
def scene(kondor_engine: QQmlEngine, qtbot: QtBot) -> Iterator[Scene]:
    yield from opened_scene(kondor_engine, qtbot, STUBS + SCRIPT_PATH.read_text() + "0")


def read(scene: Scene, path: str) -> tuple[object, object]:
    scene.run(f"window.fetched = []; read({json.dumps(path)}); 0")
    return scene.run("window.outcome"), json.loads(str(scene.run("JSON.stringify(window.fetched)")))


@pytest.mark.parametrize("path", ["js/chunk.js", "/js/chunk.js", ROOT + "js/chunk.js"])
def test_a_file_is_read_by_its_path_or_by_its_address_in_the_extension(
    scene: Scene, path: str
) -> None:
    address = ROOT + "js/chunk.js"
    assert read(scene, path) == ("code of " + address, [address])


@pytest.mark.parametrize(
    "path", ["https://elsewhere.test/chunk.js", "chrome-extension://another/js/chunk.js"]
)
def test_a_file_outside_the_extension_is_refused(scene: Scene, path: str) -> None:
    assert read(scene, path) == (f"refused: Could not load file: '{path}'.", [])
