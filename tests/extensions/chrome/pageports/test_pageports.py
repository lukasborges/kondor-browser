import json
from collections.abc import Iterator

import pytest
from PySide6.QtQml import QQmlEngine
from pytestqt.qtbot import QtBot

from tests.extensions.chrome.tabextras.shimscene import CHROME_FOLDER, Scene, opened_scene

pytestmark = pytest.mark.no_qt_log
SCRIPT_PATH = CHROME_FOLDER / "pageports/chromepageports.js"
STUBS = """
window.asked = []; window.delivered = []; window.lookup = null;
window.__kondorMessaging = { frames: new Map(), onConnect: [(port) => delivered.push(
    { name: port.name, sender: port.sender })] };
function __kondorDeliver(listeners, args) { listeners.forEach((listener) => listener(...args)); }
function __kondorFrameTab(nonce) {
    asked.push(nonce);
    return new Promise((resolve, reject) => { window.lookup = { resolve, reject }; });
}
function connect(name) {
    __kondorPagePortConnected({ name: name, sender: { id: "own", url: "https://site.test/" } });
}
"""
FRAME = '{ tab: { id: 7, url: "https://site.test/" }, frameId: 3 }'
FROM_THE_FRAME = {
    "id": "own",
    "url": "https://site.test/",
    "tab": {"id": 7, "url": "https://site.test/"},
    "frameId": 3,
}


@pytest.fixture
def scene(kondor_engine: QQmlEngine, qtbot: QtBot) -> Iterator[Scene]:
    yield from opened_scene(kondor_engine, qtbot, STUBS + SCRIPT_PATH.read_text() + "0")


def delivered(scene: Scene, source: str) -> object:
    scene.run(f"{source}; 0")
    return json.loads(str(scene.run("JSON.stringify(window.delivered)")))


def test_only_a_port_carrying_a_frame_is_a_page_port(scene: Scene) -> None:
    names = '["kondor-port:abc:chat", "kondor-frame:abc", "chat"]'
    found = scene.run(f"JSON.stringify({names}.map((name) => __kondorIsPagePort({{ name }})))")
    assert json.loads(str(found)) == [True, False, False]


def test_a_port_from_a_known_frame_arrives_at_once_with_its_tab(scene: Scene) -> None:
    source = f'__kondorMessaging.frames.set("abc", {FRAME}); connect("kondor-port:abc:a:b")'
    assert delivered(scene, source) == [{"name": "a:b", "sender": FROM_THE_FRAME}]
    assert scene.run("window.asked.length") == 0


def test_a_port_from_a_frame_not_known_yet_waits_for_its_tab(scene: Scene) -> None:
    assert delivered(scene, 'connect("kondor-port:abc:chat")') == []
    assert scene.run("JSON.stringify(window.asked)") == '["abc"]'
    assert delivered(scene, f"lookup.resolve({FRAME})") == [
        {"name": "chat", "sender": FROM_THE_FRAME}
    ]


def test_a_port_whose_frame_is_never_found_still_arrives(scene: Scene) -> None:
    scene.run('connect("kondor-port:abc:chat"); 0')
    sender = {"id": "own", "url": "https://site.test/"}
    assert delivered(scene, "lookup.reject(new Error('No tab'))") == [
        {"name": "chat", "sender": sender}
    ]
