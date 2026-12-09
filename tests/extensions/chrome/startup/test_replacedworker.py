from typing import Any

import pytest
from pytestqt.qtbot import QtBot

from kondor.extensions.chrome.chromebridge import CALLS_NAMING_THE_CALLER
from kondor.extensions.chrome.chromecalls import HANDLERS
from kondor.extensions.chrome.startup.replacedworker import REPLACED_METHOD, ReplacedWorkers

pytestmark = pytest.mark.no_qt_log


@pytest.fixture
def workers(qapp: Any, monkeypatch: pytest.MonkeyPatch) -> ReplacedWorkers:
    fresh = ReplacedWorkers()
    monkeypatch.setattr(ReplacedWorkers, "_instance", fresh)
    return fresh


def test_an_extension_whose_worker_was_replaced_is_reloaded(
    workers: ReplacedWorkers, qtbot: QtBot
) -> None:
    reloaded: list[str] = []
    workers.reload_with(reloaded.append)
    assert HANDLERS[REPLACED_METHOD](["abc"]) is True
    qtbot.waitUntil(lambda: reloaded == ["abc"])


def test_the_same_extension_is_reloaded_only_once(workers: ReplacedWorkers, qtbot: QtBot) -> None:
    reloaded: list[str] = []
    workers.reload_with(reloaded.append)
    HANDLERS[REPLACED_METHOD](["abc"])
    assert HANDLERS[REPLACED_METHOD](["abc"]) is False
    HANDLERS[REPLACED_METHOD](["xyz"])
    qtbot.waitUntil(lambda: reloaded == ["abc", "xyz"])


def test_the_call_names_the_extension_that_made_it() -> None:
    assert REPLACED_METHOD.startswith(CALLS_NAMING_THE_CALLER)
