from collections.abc import Iterator

import pytest
from PySide6.QtQml import QQmlEngine
from pytestqt.qtbot import QtBot

from tests.extensions.chrome.tabextras.shimscene import CHROME_FOLDER, Scene, opened_scene

pytestmark = pytest.mark.no_qt_log
WORKER_PATH = CHROME_FOLDER / "pageresources/chromepageresources.js"
CONTENT_PATH = CHROME_FOLDER / "pageresources/chromecontentresources.js"
STUBS = """
window.chrome = { runtime: { id: "abc", getManifest: () => ({ web_accessible_resources: [
    { resources: ["data/general/*", "/page.js"], matches: ["<all_urls>"] }] }) } };
window.asked = [];
window.__kondorFrameAnswer = (port, message) => {
    asked.push(message.kondorResource);
    setTimeout(() => __kondorResourceAnswered(
        { kondorResourceFor: message.id, text: "body { color: red }" }), 0);
};
window.__kondorContent = { port: null, ready: Promise.resolve() };
"""


@pytest.fixture
def scene(kondor_engine: QQmlEngine, qtbot: QtBot) -> Iterator[Scene]:
    source = STUBS + WORKER_PATH.read_text() + CONTENT_PATH.read_text()
    yield from opened_scene(kondor_engine, qtbot, source)


@pytest.mark.parametrize(
    ("path", "shared"),
    [("data/general/dark_1.css", True), ("page.js", True), ("background.js", False)],
)
def test_only_web_accessible_files_are_shared(scene: Scene, path: str, shared: bool) -> None:
    assert scene.run(f"__kondorResourceShared('{path}')") is shared


def test_a_link_to_an_extension_style_gets_its_text(scene: Scene) -> None:
    scene.run("""const link = document.createElement('link'); link.rel = 'stylesheet';
        link.id = 'dark'; link.href = 'chrome-extension://abc/data/general/dark_1.css';
        document.head.appendChild(link); 0""")
    scene.qtbot.waitUntil(lambda: str(scene.run("dark.href")).startswith("blob:"))
    scene.qtbot.waitUntil(
        lambda: scene.run("getComputedStyle(document.body).color") == "rgb(255, 0, 0)"
    )
    assert scene.run("JSON.stringify(asked)") == '["data/general/dark_1.css"]'


def test_a_link_to_another_extension_is_left_alone(scene: Scene) -> None:
    scene.run("""const other = document.createElement('link'); other.id = 'other';
        other.href = 'chrome-extension://xyz/a.css'; document.head.appendChild(other); 0""")
    scene.qtbot.wait(200)
    assert scene.run("JSON.stringify(asked)") == "[]"


def test_a_link_inside_a_shadow_root_gets_its_text_too(scene: Scene) -> None:
    scene.run("""const host = document.createElement('div'); document.body.appendChild(host);
        window.shadow = host.attachShadow({ mode: 'open' });
        shadow.innerHTML = '<p id="styled">text</p>';
        const inner = document.createElement('link'); inner.rel = 'stylesheet';
        inner.href = 'chrome-extension://abc/data/general/shadow.css';
        shadow.appendChild(inner); window.inner = inner; 0""")
    scene.qtbot.waitUntil(lambda: str(scene.run("inner.href")).startswith("blob:"))
    assert scene.run("JSON.stringify(asked)") == '["data/general/shadow.css"]'
