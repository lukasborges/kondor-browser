from typing import Any

import pytest
from pytestqt.qtbot import QtBot

from kondor.extensions.chrome.apievents.apievents import ChromeApiEvents
from kondor.extensions.chrome.chromecalls import result_of
from kondor.extensions.chrome.nativemessaging.nativecalls import NO_PERMISSION
from kondor.extensions.chrome.nativemessaging.nativehosts import NOT_FOUND
from kondor.extensions.chrome.nativemessaging.nativeport import EXITED
from kondor.extensions.chrome.nativemessaging.nativeports import NO_PORT
from tests.extensions.chrome.nativemessaging.conftest import EXTENSION_ID, HOST_NAME, AddHost

pytestmark = pytest.mark.usefixtures("with_permission")
ORIGIN = f"chrome-extension://{EXTENSION_ID}/"
NUMBERS = list(range(20))


def call(method: str, *args: Any) -> dict[str, Any]:
    return result_of(f"nativeMessaging.{method}", [EXTENSION_ID, *args])


def next_event(qtbot: QtBot, send: Any) -> list[Any]:
    with qtbot.waitSignal(ChromeApiEvents.instance().happened, timeout=5000) as heard:
        send()
    return list(heard.args)


def test_the_host_answers_what_the_extension_posts(add_host: AddHost, qtbot: QtBot) -> None:
    add_host()
    port = call("connect", HOST_NAME)["value"]
    event = next_event(qtbot, lambda: call("post", port, {"text": "olá"}))
    answer = {"echo": {"text": "olá"}, "origin": ORIGIN}
    assert event == [EXTENSION_ID, "nativeMessaging.onMessage", [port, answer]]


def test_messages_arrive_in_order(add_host: AddHost, qtbot: QtBot) -> None:
    add_host()
    port, heard = call("connect", HOST_NAME)["value"], []
    events = ChromeApiEvents.instance().happened
    listening = events.connect(lambda *event: heard.append(event[2][1]))
    for number in NUMBERS:
        call("post", port, number)
    qtbot.waitUntil(lambda: len(heard) == len(NUMBERS))
    events.disconnect(listening)
    assert [message["echo"] for message in heard] == NUMBERS


def test_the_extension_hears_when_the_host_exits(add_host: AddHost, qtbot: QtBot) -> None:
    add_host()
    port = call("connect", HOST_NAME)["value"]
    event = next_event(qtbot, lambda: call("post", port, "quit"))
    assert event == [EXTENSION_ID, "nativeMessaging.onDisconnect", [port, EXITED]]
    assert call("post", port, 1) == {"ok": False, "error": NO_PORT}


def test_disconnecting_ends_the_port(add_host: AddHost, qtbot: QtBot) -> None:
    add_host()
    port = call("connect", HOST_NAME)["value"]
    event = next_event(qtbot, lambda: call("disconnect", port))
    assert event == [EXTENSION_ID, "nativeMessaging.onDisconnect", [port, ""]]


def test_a_port_belongs_to_the_extension_that_opened_it(add_host: AddHost) -> None:
    add_host()
    port = call("connect", HOST_NAME)["value"]
    other = result_of("nativeMessaging.post", ["b" * 32, port, 1])
    assert other == {"ok": False, "error": NO_PORT}


def test_an_unknown_host_is_an_error(add_host: AddHost) -> None:
    assert call("connect", "org.kondor.missing") == {"ok": False, "error": NOT_FOUND}


def test_connecting_needs_the_permission(add_host: AddHost) -> None:
    add_host()
    refused = result_of("nativeMessaging.connect", ["b" * 32, HOST_NAME])
    assert refused == {"ok": False, "error": NO_PERMISSION}
