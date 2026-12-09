from collections.abc import Iterator
from typing import Any

import pytest
from pytestqt.qtbot import QtBot

from kondor.app.remotecontrol.remotecontrol import RemoteControl
from kondor.extensions.chrome.chromecalls import ChromeCall
from kondor.extensions.chrome.debugger import chromedebugger
from kondor.extensions.chrome.debugger.chromedebugger import REMOTE_CONTROL_NEEDED, ChromeDebugger
from kondor.extensions.chrome.debugger.debuggersession import DebugTarget
from tests.extensions.chrome.fakecdp import FakeCdpPage, RecordingClient

pytestmark = pytest.mark.no_qt_log

TAB_ID = 7
TIMEOUT = 5000


@pytest.fixture
def page(qapp: object, monkeypatch: pytest.MonkeyPatch) -> Iterator[FakeCdpPage]:
    fake = FakeCdpPage()
    target = DebugTarget(TAB_ID, "TARGET", fake.port())
    monkeypatch.setattr(chromedebugger, "debug_target", lambda tab_id: target)
    yield fake
    fake.deleteLater()


@pytest.fixture
def shown(page: FakeCdpPage, monkeypatch: pytest.MonkeyPatch) -> list[tuple[int, bool]]:
    calls: list[tuple[int, bool]] = []
    monkeypatch.setattr(chromedebugger, "show_to_debugger", lambda *args: calls.append(args))
    return calls


@pytest.fixture
def debugger(qapp: object) -> Iterator[ChromeDebugger]:
    created = ChromeDebugger()
    yield created
    created.deleteLater()


def call(debugger: ChromeDebugger, client: RecordingClient, call_info: ChromeCall) -> None:
    debugger.call(client, call_info)


def attached(debugger: ChromeDebugger, qtbot: QtBot) -> RecordingClient:
    client = RecordingClient()
    call(debugger, client, ChromeCall(1, "debugger.attach", [{"tabId": TAB_ID}, "1.3"]))
    qtbot.waitUntil(lambda: client.reply_of(1) is not None, timeout=TIMEOUT)
    return client


def command(debugger: ChromeDebugger, client: RecordingClient, args: list[Any]) -> None:
    call(debugger, client, ChromeCall(2, "debugger.sendCommand", args))


def test_attach_needs_remote_control(debugger: ChromeDebugger) -> None:
    RemoteControl.instance().set_port(None)
    client = RecordingClient()
    call(debugger, client, ChromeCall(1, "debugger.attach", [{"tabId": TAB_ID}, "1.3"]))
    assert client.reply_of(1) == {"id": 1, "ok": False, "error": REMOTE_CONTROL_NEEDED}


def test_target_without_tab_id_is_refused(debugger: ChromeDebugger) -> None:
    client = RecordingClient()
    call(debugger, client, ChromeCall(1, "debugger.attach", [{"extensionId": "x"}]))
    reply = client.reply_of(1)
    assert reply is not None
    assert reply["error"] == "Kondor only supports debugger targets with a tabId."


def test_attach_replies_once_connected(
    page: FakeCdpPage, debugger: ChromeDebugger, qtbot: QtBot
) -> None:
    assert attached(debugger, qtbot).reply_of(1) == {"id": 1, "ok": True, "value": None}


def test_second_attach_is_refused(
    page: FakeCdpPage, debugger: ChromeDebugger, qtbot: QtBot
) -> None:
    other = RecordingClient()
    attached(debugger, qtbot)
    call(debugger, other, ChromeCall(5, "debugger.attach", [{"tabId": TAB_ID}, "1.3"]))
    reply = other.reply_of(5)
    assert reply is not None
    assert reply["error"] == f"Another debugger is already attached to the tab with id: {TAB_ID}."


def test_command_result_reaches_the_extension(
    page: FakeCdpPage, debugger: ChromeDebugger, qtbot: QtBot
) -> None:
    client = attached(debugger, qtbot)
    command(debugger, client, [{"tabId": TAB_ID}, "Runtime.evaluate", {"expression": "1"}])
    qtbot.waitUntil(lambda: client.reply_of(2) is not None, timeout=TIMEOUT)
    assert client.reply_of(2) == {"id": 2, "ok": True, "value": {"echo": "Runtime.evaluate"}}


def test_command_error_reaches_the_extension(
    page: FakeCdpPage, debugger: ChromeDebugger, qtbot: QtBot
) -> None:
    client = attached(debugger, qtbot)
    command(debugger, client, [{"tabId": TAB_ID}, "Fail.please"])
    qtbot.waitUntil(lambda: client.reply_of(2) is not None, timeout=TIMEOUT)
    assert client.reply_of(2) == {"id": 2, "ok": False, "error": "It failed"}


def test_events_carry_the_child_session(
    page: FakeCdpPage, debugger: ChromeDebugger, qtbot: QtBot
) -> None:
    client = attached(debugger, qtbot)
    command(debugger, client, [{"tabId": TAB_ID, "sessionId": "CHILD"}, "Page.enable"])
    qtbot.waitUntil(lambda: bool(client.events_named("debugger.onEvent")), timeout=TIMEOUT)
    source, method, params = client.events_named("debugger.onEvent")[0]
    assert source == {"tabId": TAB_ID, "sessionId": "CHILD"}
    assert (method, params) == ("Page.loadEventFired", {"n": 1})


def test_closed_page_sends_on_detach(
    page: FakeCdpPage, debugger: ChromeDebugger, qtbot: QtBot
) -> None:
    client = attached(debugger, qtbot)
    page.close_pages()
    qtbot.waitUntil(lambda: bool(client.events_named("debugger.onDetach")), timeout=TIMEOUT)
    assert client.events_named("debugger.onDetach") == [[{"tabId": TAB_ID}, "target_closed"]]


def test_detach_sends_no_on_detach(
    page: FakeCdpPage, debugger: ChromeDebugger, qtbot: QtBot
) -> None:
    client = attached(debugger, qtbot)
    call(debugger, client, ChromeCall(3, "debugger.detach", [{"tabId": TAB_ID}]))
    qtbot.wait(200)
    assert client.reply_of(3) == {"id": 3, "ok": True, "value": None}
    assert client.events_named("debugger.onDetach") == []


def test_other_extension_cannot_use_the_session(
    page: FakeCdpPage, debugger: ChromeDebugger, qtbot: QtBot
) -> None:
    attached(debugger, qtbot)
    other = RecordingClient()
    command(debugger, other, [{"tabId": TAB_ID}, "Runtime.evaluate"])
    reply = other.reply_of(2)
    assert reply is not None
    assert reply["error"] == f"Debugger is not attached to the tab with id: {TAB_ID}."


def test_disconnected_extension_frees_the_tab(
    page: FakeCdpPage, debugger: ChromeDebugger, qtbot: QtBot
) -> None:
    debugger.forget_client(attached(debugger, qtbot))
    assert attached(debugger, qtbot).reply_of(1) == {"id": 1, "ok": True, "value": None}


def test_attached_tab_stays_rendered_until_detach(
    debugger: ChromeDebugger, shown: list[tuple[int, bool]], qtbot: QtBot
) -> None:
    client = attached(debugger, qtbot)
    assert shown == [(TAB_ID, True)]
    call(debugger, client, ChromeCall(3, "debugger.detach", [{"tabId": TAB_ID}]))
    assert shown == [(TAB_ID, True), (TAB_ID, False)]


def test_closed_extension_stops_rendering_for_the_debugger(
    debugger: ChromeDebugger, shown: list[tuple[int, bool]], qtbot: QtBot
) -> None:
    debugger.forget_client(attached(debugger, qtbot))
    assert shown == [(TAB_ID, True), (TAB_ID, False)]
