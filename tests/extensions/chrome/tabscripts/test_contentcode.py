import json
from collections.abc import Iterator

import pytest
from PySide6.QtQml import QQmlEngine
from pytestqt.qtbot import QtBot

from tests.extensions.chrome.tabextras.shimscene import CHROME_FOLDER, Scene, opened_scene

pytestmark = pytest.mark.no_qt_log
SCRIPT_PATH = CHROME_FOLDER / "contentshim/chromecontentcode.js"
RUN_PATH = CHROME_FOLDER / "contentshim/chromecontentrun.js"
STUBS = """
window.__kondorContent = { jobs: new Map() };
window.__kondorSettle = (id, run) => {
    __kondorContent.jobs.get(id).started = true;
    window.done = JSON.stringify({ result: run() });
};
window.__kondorFinishUnlessStarted = (id) => {
    if (!__kondorContent.jobs.get(id).started)
        window.done = JSON.stringify({ result: null });
};
"""
RUN = (
    "window.done = undefined; __kondorContent.jobs.set(1, {{started: false}});"
    " __kondorRunCode(1, {code}); 0"
)
RAN = 2


@pytest.fixture
def scene(kondor_engine: QQmlEngine, qtbot: QtBot) -> Iterator[Scene]:
    yield from opened_scene(
        kondor_engine, qtbot, STUBS + RUN_PATH.read_text() + SCRIPT_PATH.read_text()
    )


def answer(scene: Scene, code: str) -> object:
    scene.run(RUN.format(code=json.dumps(code)))
    scene.qtbot.waitUntil(lambda: scene.run("window.done !== undefined") is True, timeout=5000)
    return json.loads(str(scene.run("window.done")))["result"]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        ("document.title", "ready"),
        ("var a = 2; a * 21;", 42),
        ("var b = 3\nb + 1", 4),
        ("[1, {c: 2}]", [1, {"c": 2}]),
    ],
)
def test_last_expression_is_the_answer(scene: Scene, code: str, expected: object) -> None:
    assert answer(scene, code) == expected


@pytest.mark.parametrize(
    "code",
    [
        "window.ran = 1; if (window.ran) { window.ran = 2 }",
        "window.ran = [1].map(function (x) { x += 1; return x * 1 })[0]",
        "window.ran = 2; window.text = `a\nb`",
    ],
)
def test_code_ending_in_a_statement_still_runs_and_answers_null(scene: Scene, code: str) -> None:
    assert answer(scene, code) is None
    assert scene.run("window.ran") == RAN
