from collections.abc import Iterator

import pytest
from PySide6.QtQml import QQmlEngine
from pytestqt.qtbot import QtBot

from tests.extensions.chrome.tabextras.shimscene import CHROME_FOLDER, Scene, opened_scene

pytestmark = pytest.mark.no_qt_log
SCRIPT_PATH = CHROME_FOLDER / "tabextras/chrometaburls.js"
STUBS = """
window.calls = [];
window.chrome = { runtime: { getURL: (path) => "chrome-extension://abc" + path },
    tabs: {}, windows: {} };
window.__kondorChromeWithCallback = (args, call) => call(args);
window.__kondorChromeCall = (name, args) => { calls.push([name, args]); return 1; };
"""


@pytest.fixture
def scene(kondor_engine: QQmlEngine, qtbot: QtBot) -> Iterator[Scene]:
    yield from opened_scene(kondor_engine, qtbot, STUBS + SCRIPT_PATH.read_text())


def test_relative_tab_url_opens_the_extension_page(scene: Scene) -> None:
    sent = scene.sent("chrome.tabs.create({url: 'options.html?install=true', active: true})")
    expected = {"url": "chrome-extension://abc/options.html?install=true", "active": True}
    assert sent == [["tabs.create", [expected]]]


def test_absolute_tab_url_is_kept(scene: Scene) -> None:
    sent = scene.sent("chrome.tabs.update(3, {url: 'https://example.com/a'})")
    assert sent == [["tabs.update", [3, {"url": "https://example.com/a"}]]]


def test_every_window_url_is_resolved(scene: Scene) -> None:
    sent = scene.sent("chrome.windows.create({url: ['/a.html', 'b.html']})")
    expected = ["chrome-extension://abc/a.html", "chrome-extension://abc/b.html"]
    assert sent == [["windows.create", [{"url": expected}]]]


def test_update_without_url_is_untouched(scene: Scene) -> None:
    sent = scene.sent("chrome.tabs.update({active: true})")
    assert sent == [["tabs.update", [{"active": True}]]]
