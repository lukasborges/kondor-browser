import json
from collections.abc import Iterator

import pytest
from PySide6.QtQml import QQmlEngine
from pytestqt.qtbot import QtBot

from tests.extensions.chrome.tabextras.shimscene import CHROME_FOLDER, Scene, opened_scene

pytestmark = pytest.mark.no_qt_log
TAKEOVER = (CHROME_FOLDER / "kept/chrometakeover.js").read_text()
WORKER = """
window.calls = [];
function __kondorChromeCall(method, args) { calls.push(method); return Promise.resolve(true); }
function worker(active) {
    return { handlers: {}, skipped: 0, registration: { active: active },
        addEventListener(name, handler) { this.handlers[name] = handler; },
        skipWaiting() { this.skipped += 1; } };
}
function started(active) {
    const scope = worker(active);
    __kondorTakeOverFrom(scope);
    scope.handlers.install();
    scope.handlers.activate();
    return scope.skipped;
}
"""


@pytest.fixture
def scene(kondor_engine: QQmlEngine, qtbot: QtBot) -> Iterator[Scene]:
    yield from opened_scene(kondor_engine, qtbot, WORKER + TAKEOVER + "0")


def calls(scene: Scene) -> object:
    return json.loads(str(scene.run("JSON.stringify(calls)")))


def test_a_new_worker_does_not_wait_behind_the_one_it_replaces(scene: Scene) -> None:
    assert scene.run("started({ scriptURL: 'old.js' })") == 1
    assert calls(scene) == ["kondor.workerReplaced"]


def test_a_first_worker_replaces_nothing(scene: Scene) -> None:
    assert scene.run("started(null)") == 1
    assert calls(scene) == []


def test_an_extension_page_takes_nothing_over(scene: Scene) -> None:
    assert scene.run("typeof ServiceWorkerGlobalScope") == "undefined"
    assert calls(scene) == []
