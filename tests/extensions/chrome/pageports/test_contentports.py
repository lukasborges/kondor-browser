import json
from collections.abc import Iterator

import pytest
from PySide6.QtQml import QQmlEngine
from pytestqt.qtbot import QtBot

from tests.extensions.chrome.tabextras.shimscene import CHROME_FOLDER, Scene, opened_scene

pytestmark = pytest.mark.no_qt_log
SCRIPT_PATH = CHROME_FOLDER / "pageports/chromecontentports.js"
STUBS = """
window.opened = [];
window.chrome = { runtime: { id: "own", connect: (...args) => {
    opened.push(args);
    return { name: (args[args.length - 1] || {}).name };
} } };
function __kondorFrameDefine(name, value) { chrome.runtime[name] = value; }
globalThis.__kondorContent = { nonce: "abc" };
"""


@pytest.fixture
def scene(kondor_engine: QQmlEngine, qtbot: QtBot) -> Iterator[Scene]:
    yield from opened_scene(kondor_engine, qtbot, STUBS + SCRIPT_PATH.read_text() + "0")


def connected(scene: Scene, arguments: str) -> tuple[object, object]:
    scene.run(f"window.opened = []; window.port = chrome.runtime.connect({arguments}); 0")
    return json.loads(str(scene.run("JSON.stringify(window.opened[0])"))), scene.run("port.name")


@pytest.mark.parametrize(
    ("arguments", "opened_and_name"),
    [
        ('{ name: "chat" }', ([{"name": "kondor-port:abc:chat"}], "chat")),
        ("", ([{"name": "kondor-port:abc:"}], "")),
        ('"own", { name: "a:b" }', (["own", {"name": "kondor-port:abc:a:b"}], "a:b")),
    ],
)
def test_a_port_to_the_own_extension_carries_its_frame_and_keeps_its_name(
    scene: Scene, arguments: str, opened_and_name: tuple[object, object]
) -> None:
    assert connected(scene, arguments) == opened_and_name


@pytest.mark.parametrize(
    ("arguments", "opened"),
    [
        ('"another", { name: "chat" }', ["another", {"name": "chat"}]),
        ('{ name: "kondor-frame:abc" }', [{"name": "kondor-frame:abc"}]),
    ],
)
def test_a_port_to_another_extension_or_of_kondor_itself_is_left_alone(
    scene: Scene, arguments: str, opened: list[object]
) -> None:
    assert connected(scene, arguments)[0] == opened


def test_loading_the_script_twice_carries_the_frame_once(scene: Scene) -> None:
    scene.run(SCRIPT_PATH.read_text().replace("const ", "var ") + "0")
    assert connected(scene, '{ name: "chat" }')[0] == [{"name": "kondor-port:abc:chat"}]
