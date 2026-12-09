import json
from collections.abc import Iterator

import pytest
from PySide6.QtQml import QQmlEngine
from pytestqt.qtbot import QtBot

from tests.extensions.chrome.tabextras.shimscene import CHROME_FOLDER, Scene, opened_scene

pytestmark = pytest.mark.no_qt_log
KEPT = (CHROME_FOLDER / "kept/chromekept.js").read_text()
PRIVACY = (CHROME_FOLDER / "privacy/chromeprivacy.js").read_text()
STUBS = """
window.chrome = { tabs: { native: true }, runtime: {} };
function __kondorLocalEvent(listeners) {
    return { addListener: (listener) => listeners.push(listener) };
}
function __kondorChromeWithCallback(args, reply) {
    const callback = typeof args[args.length - 1] === "function" ? args.pop() : null;
    const promise = reply(args);
    return callback ? void promise.then(callback) : promise;
}
"""
DEFINE = "__kondorChromeDefine(chrome, 'tabs', { query: () => 'kondor' });"
BROWSER_REDEFINES = """
chrome.tabs = { native: true };
try {
    Object.defineProperty(chrome, 'tabs', { value: { native: true }, configurable: true });
} catch (error) { window.refused = true; }
"""


@pytest.fixture
def scene(kondor_engine: QQmlEngine, qtbot: QtBot) -> Iterator[Scene]:
    yield from opened_scene(kondor_engine, qtbot, STUBS + KEPT + DEFINE + PRIVACY + "0")


def test_what_kondor_defines_survives_the_browser_defining_it_again(scene: Scene) -> None:
    scene.run(BROWSER_REDEFINES + "0")
    assert scene.run("[chrome.tabs.query(), window.refused, chrome.tabs.native].join()") == (
        "kondor,true,"
    )


def test_kondor_can_define_the_same_name_again(scene: Scene) -> None:
    scene.run("__kondorChromeDefine(chrome, 'tabs', { query: () => 'newer' }); 0")
    assert scene.run("chrome.tabs.query()") == "newer"
    assert scene.run("Object.keys(chrome).includes('tabs')") is True


def test_privacy_settings_answer_that_kondor_does_not_control_them(scene: Scene) -> None:
    scene.run(
        "window.read = null; chrome.privacy.services.passwordSavingEnabled.get({})"
        ".then((details) => { read = JSON.stringify(details); }); 0"
    )
    scene.qtbot.waitUntil(lambda: scene.run("window.read") is not None)
    assert json.loads(str(scene.run("window.read"))) == {
        "value": False,
        "levelOfControl": "not_controllable",
    }


def test_setting_a_privacy_setting_answers_the_callback(scene: Scene) -> None:
    scene.run(
        "window.told = 0; const setting = chrome.privacy.services.autofillAddressEnabled;"
        "setting.onChange.addListener(() => 0);"
        "setting.set({ value: false }, () => { told += 1; }); 0"
    )
    scene.qtbot.waitUntil(lambda: scene.run("window.told") == 1)
