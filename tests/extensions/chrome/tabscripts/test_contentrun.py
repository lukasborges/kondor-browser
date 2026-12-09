import json
from collections.abc import Iterator

import pytest
from PySide6.QtQml import QQmlEngine
from pytestqt.qtbot import QtBot

from tests.extensions.chrome.tabextras.shimscene import CHROME_FOLDER, Scene, opened_scene

pytestmark = pytest.mark.no_qt_log
RUN_PATH = CHROME_FOLDER / "contentshim/chromecontentrun.js"
CODE_PATH = CHROME_FOLDER / "contentshim/chromecontentcode.js"
STUBS = """
window.__kondorContent = { nonce: "abc", jobs: new Map() };
window.asked = [];
console.debug = (message) => asked.push(message);
function refuseEval() {
    window.Function = function () { throw new EvalError("refused by the page"); };
}
"""


@pytest.fixture
def scene(kondor_engine: QQmlEngine, qtbot: QtBot) -> Iterator[Scene]:
    source = STUBS + RUN_PATH.read_text() + CODE_PATH.read_text()
    yield from opened_scene(kondor_engine, qtbot, source)


def asked(scene: Scene) -> object:
    return json.loads(str(scene.run("JSON.stringify(asked)")))


def test_code_runs_here_while_the_page_allows_eval(scene: Scene) -> None:
    scene.run("__kondorRunText('window.ran = 1 + 1'); 0")
    scene.qtbot.waitUntil(lambda: scene.run("window.ran") is not None)
    assert asked(scene) == []


def test_code_goes_to_the_browser_when_the_page_refuses_eval(scene: Scene) -> None:
    scene.run("refuseEval(); __kondorRunText('window.ran = 2'); 0")
    assert asked(scene) == ["kondor-own abc window.ran = 2"]


def test_a_page_that_refused_once_is_not_tried_again(scene: Scene) -> None:
    scene.run("refuseEval(); __kondorRunText('1'); window.Function = undefined; 0")
    scene.run("__kondorRunText('2'); 0")
    assert asked(scene) == ["kondor-own abc 1", "kondor-own abc 2"]


def test_refused_code_keeps_its_order_with_what_follows_it(scene: Scene) -> None:
    scene.run("refuseEval(); __kondorContent.jobs.set(7, { started: false });")
    scene.run("__kondorRunCode(7, 'const a = 1; a + 1'); 0")
    first, second = asked(scene)  # type: ignore[misc]
    assert first.startswith("kondor-own abc const a = 1;\n__kondorSettle(7, () => (\na + 1")
    assert second == "kondor-own abc __kondorRetryAsStatements(7)"
