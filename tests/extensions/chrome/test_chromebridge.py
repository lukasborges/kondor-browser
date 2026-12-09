import json
from collections.abc import Iterator

import pytest
from PySide6.QtCore import QUrl
from PySide6.QtNetwork import QNetworkRequest
from PySide6.QtWebSockets import QWebSocket
from pytestqt.qtbot import QtBot

from kondor.extensions.chrome.chromebridge import ChromeBridge

pytestmark = pytest.mark.no_qt_log

EXTENSION_ORIGIN = "chrome-extension://abcdefghijklmnop"
TIMEOUT = 5000


@pytest.fixture
def bridge(qapp: object) -> Iterator[ChromeBridge]:
    started = ChromeBridge()
    assert started.start()
    yield started
    started.deleteLater()


def open_client(client: QWebSocket, bridge: ChromeBridge, token: str) -> None:
    client.open(QNetworkRequest(QUrl(f"ws://127.0.0.1:{bridge.port()}/?token={token}")))


def connected_client(bridge: ChromeBridge, qtbot: QtBot) -> QWebSocket:
    client = QWebSocket(EXTENSION_ORIGIN)
    with qtbot.waitSignal(client.connected, timeout=TIMEOUT):
        open_client(client, bridge, bridge.new_token())
    return client


def test_extension_with_its_token_gets_replies(bridge: ChromeBridge, qtbot: QtBot) -> None:
    client = connected_client(bridge, qtbot)
    with qtbot.waitSignal(client.textMessageReceived, timeout=TIMEOUT) as received:
        client.sendTextMessage(json.dumps({"id": 1, "method": "nothing.here", "args": []}))
    assert json.loads(received.args[0])["id"] == 1


def test_wrong_token_is_disconnected(bridge: ChromeBridge, qtbot: QtBot) -> None:
    bridge.new_token()
    client = QWebSocket(EXTENSION_ORIGIN)
    with qtbot.waitSignal(client.disconnected, timeout=TIMEOUT):
        open_client(client, bridge, "guessed")


def test_web_page_origin_is_disconnected(bridge: ChromeBridge, qtbot: QtBot) -> None:
    client = QWebSocket("https://attacker.example")
    with qtbot.waitSignal(client.disconnected, timeout=TIMEOUT):
        open_client(client, bridge, bridge.new_token())


def test_events_reach_connected_extensions(bridge: ChromeBridge, qtbot: QtBot) -> None:
    client = connected_client(bridge, qtbot)
    qtbot.wait(100)
    with qtbot.waitSignal(client.textMessageReceived, timeout=TIMEOUT) as received:
        bridge.broadcast("tabs.onRemoved", [4, {"windowId": 1}])
    assert json.loads(received.args[0]) == {"event": "tabs.onRemoved", "args": [4, {"windowId": 1}]}
