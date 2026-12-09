import json
from collections.abc import Iterator

import pytest
from PySide6.QtQml import QQmlEngine
from pytestqt.qtbot import QtBot

from tests.extensions.chrome.tabextras.shimscene import CHROME_FOLDER, Scene, opened_scene

pytestmark = pytest.mark.no_qt_log
SCRIPT_PATH = CHROME_FOLDER / "tabextras/chrometabscripts.js"
STUBS = """
window.calls = [];
window.chrome = { tabs: { query: () => Promise.resolve([{ id: 7 }]) } };
window.__kondorChromeWithCallback = (args, reply) => {
    const callback = typeof args[args.length - 1] === "function" ? args.pop() : null;
    const promise = reply(args);
    if (!callback) return promise;
    promise.then(callback);
};
window.__kondorExtensionFile = (path) => Promise.resolve("file " + path);
window.__kondorInTab = (target, payload) => {
    calls.push([target, payload]);
    const found = payload.kind === "code"
        ? [{ frameId: 0, result: "top" }, { frameId: 3, result: 1 }]
        : [{ frameId: 0, result: null }];
    return Promise.resolve(found);
};
"""
SETTLED = (
    "window.out = undefined; window.calls = []; Promise.resolve().then(() => {call})"
    ".then((value) => {{ window.out = JSON.stringify("
    "['ok', value === undefined ? 'none' : value]) }},"
    " (error) => {{ window.out = JSON.stringify(['error', error.message]) }}); 0"
)
CODE_PAYLOAD = {"kind": "code", "world": "ISOLATED", "codes": ["1 + 1"], "runAt": "document_idle"}


@pytest.fixture
def scene(kondor_engine: QQmlEngine, qtbot: QtBot) -> Iterator[Scene]:
    yield from opened_scene(kondor_engine, qtbot, STUBS + SCRIPT_PATH.read_text())


def settled(scene: Scene, call: str) -> tuple[object, object]:
    scene.run(SETTLED.format(call=call))
    scene.qtbot.waitUntil(lambda: scene.run("window.out !== undefined") is True, timeout=5000)
    outcome = json.loads(str(scene.run("window.out")))
    return outcome, json.loads(str(scene.run("JSON.stringify(window.calls)")))


def test_code_runs_in_the_named_tab_and_answers_each_frame(scene: Scene) -> None:
    outcome, calls = settled(scene, "chrome.tabs.executeScript(5, {code: '1 + 1'})")
    assert outcome == ["ok", ["top", 1]]
    assert calls == [[{"tabId": 5, "allFrames": False}, CODE_PAYLOAD]]


def test_code_without_a_tab_runs_in_the_active_tab(scene: Scene) -> None:
    _, calls = settled(scene, "chrome.tabs.executeScript({code: '1 + 1'})")
    assert calls == [[{"tabId": 7, "allFrames": False}, CODE_PAYLOAD]]


def test_frame_choice_and_run_time_are_passed_on(scene: Scene) -> None:
    call = "chrome.tabs.executeScript(5, {code: 'x', frameId: 2, runAt: 'document_start'})"
    _, calls = settled(scene, call)
    expected = CODE_PAYLOAD | {"codes": ["x"], "runAt": "document_start"}
    assert calls == [[{"tabId": 5, "allFrames": False, "frameIds": [2]}, expected]]


def test_file_is_read_from_the_extension(scene: Scene) -> None:
    _, calls = settled(scene, "chrome.tabs.executeScript(null, {file: 'a.js', allFrames: true})")
    assert calls == [[{"tabId": 7, "allFrames": True}, CODE_PAYLOAD | {"codes": ["file a.js"]}]]


def test_callback_gets_the_results(scene: Scene) -> None:
    call = "new Promise((done) => chrome.tabs.executeScript(5, {code: '1 + 1'}, done))"
    assert settled(scene, call)[0] == ["ok", ["top", 1]]


@pytest.mark.parametrize(
    ("details", "message"),
    [
        ("{code: '1', file: 'a.js'}", "Code and file should not be specified at the same time."),
        ("{}", "No source code or file specified."),
    ],
)
def test_bad_details_are_refused(scene: Scene, details: str, message: str) -> None:
    outcome, calls = settled(scene, f"chrome.tabs.executeScript(5, {details})")
    assert (outcome, calls) == (["error", message], [])


def test_styles_are_added_and_removed_without_an_answer(scene: Scene) -> None:
    added = settled(scene, "chrome.tabs.insertCSS(5, {code: 'a {}'})")
    removed = settled(scene, "chrome.tabs.removeCSS(5, {code: 'a {}'})")
    target = {"tabId": 5, "allFrames": False}
    assert added == (["ok", "none"], [[target, {"kind": "css", "css": "a {}"}]])
    assert removed[1][0][1] == {"kind": "uncss", "css": "a {}"}
