import json
from collections.abc import Iterator

import pytest
from PySide6.QtQml import QQmlEngine
from pytestqt.qtbot import QtBot

from tests.extensions.chrome.tabextras.shimscene import CHROME_FOLDER, Scene, opened_scene

pytestmark = pytest.mark.no_qt_log
SCRIPT_PATH = CHROME_FOLDER / "pageports/chromeanswers.js"
STUBS = """
window.answers = [];
function __kondorListenerResult(listener, args) { return listener(...args); }
function deliver(listeners) {
    window.answers = [];
    return __kondorDeliverMessage(listeners, ["hello", {}, (value) => answers.push(value)]);
}
"""


@pytest.fixture
def scene(kondor_engine: QQmlEngine, qtbot: QtBot) -> Iterator[Scene]:
    yield from opened_scene(kondor_engine, qtbot, STUBS + SCRIPT_PATH.read_text() + "0")


def answers(scene: Scene) -> object:
    return json.loads(str(scene.run("JSON.stringify(window.answers)")))


def test_a_listener_returning_a_promise_answers_with_its_value(scene: Scene) -> None:
    assert scene.run("deliver([() => undefined, (said) => Promise.resolve(said + ' back')])")
    assert answers(scene) == ["hello back"]


@pytest.mark.parametrize(
    ("listeners", "kept_open"),
    [("[() => true]", True), ("[() => undefined, () => false]", False), ("[]", False)],
)
def test_the_answer_stays_open_only_when_a_listener_asks(
    scene: Scene, listeners: str, kept_open: bool
) -> None:
    assert scene.run(f"deliver({listeners})") is kept_open
    assert answers(scene) == []


def test_a_rejected_promise_sends_no_answer(scene: Scene) -> None:
    assert scene.run("deliver([() => Promise.reject(new Error('no'))])")
    assert answers(scene) == []


def test_an_answer_the_browser_refuses_does_not_break_the_listener(scene: Scene) -> None:
    scene.run("""__kondorDeliverMessage([() => Promise.resolve(1)],
        ["hello", {}, () => { throw new Error("channel closed"); }]); 0""")
    assert scene.run("document.title") == "ready"
