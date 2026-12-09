import json
from collections.abc import Iterator

import pytest
from PySide6.QtQml import QQmlEngine
from pytestqt.qtbot import QtBot

from tests.extensions.chrome.tabextras.shimscene import CHROME_FOLDER, Scene, opened_scene

pytestmark = pytest.mark.no_qt_log
SCRIPT_PATH = CHROME_FOLDER / "storageevents/chromestoragechanges.js"
STUBS = """
window.store = { kept: 1 };
const area = {
    get: (keys) => Promise.resolve(Object.assign({}, store)),
    set: (items) => { Object.assign(store, items); return Promise.resolve(); },
    remove: (key) => { delete store[key]; return Promise.resolve(); },
    clear: () => { store = {}; return Promise.resolve(); },
    onChanged: { addListener: () => {} }
};
window.chrome = { storage: { local: area, onChanged: { addListener: () => {} } } };
window.events = []; window.shared = [];
"""
INSTALL = """
__kondorStorageInstall((changes, area) => {
    shared.push(area); __kondorStorageDispatch(changes, area);
});
chrome.storage.onChanged.addListener((changes, area) => events.push(["all", area, changes]));
chrome.storage.local.onChanged.addListener((changes) => events.push(["local", changes]));
"""


@pytest.fixture
def scene(kondor_engine: QQmlEngine, qtbot: QtBot) -> Iterator[Scene]:
    yield from opened_scene(kondor_engine, qtbot, STUBS + SCRIPT_PATH.read_text() + INSTALL)


def events_after(scene: Scene, call: str) -> list[object]:
    scene.run(f"window.events = []; window.done = false; {call}.then(() => {{ done = true; }}); 0")
    scene.qtbot.waitUntil(lambda: scene.run("window.done") is True)
    return json.loads(str(scene.run("JSON.stringify(window.events)")))


def test_set_tells_both_events_what_changed(scene: Scene) -> None:
    change = {"state": {"newValue": "dark"}}
    events = events_after(scene, "chrome.storage.local.set({state: 'dark'})")
    assert events == [["all", "local", change], ["local", change]]


def test_remove_reports_the_old_value(scene: Scene) -> None:
    events = events_after(scene, "chrome.storage.local.remove('kept')")
    assert events[0] == ["all", "local", {"kept": {"oldValue": 1}}]


def test_writing_the_same_value_reports_nothing(scene: Scene) -> None:
    assert events_after(scene, "chrome.storage.local.set({kept: 1})") == []


def test_a_callback_is_still_called(scene: Scene) -> None:
    scene.run(
        "window.called = false; chrome.storage.local.set({a: 2}, () => { called = true; }); 0"
    )
    scene.qtbot.waitUntil(lambda: scene.run("window.called") == 1)
    assert scene.run("JSON.stringify(window.shared)") == '["local"]'
