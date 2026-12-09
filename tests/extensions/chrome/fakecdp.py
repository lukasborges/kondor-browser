import json
from typing import Any

from PySide6.QtCore import QObject
from PySide6.QtNetwork import QHostAddress
from PySide6.QtWebSockets import QWebSocket, QWebSocketServer

from kondor.extensions.chrome.chromeclient import ChromeClient


class RecordingClient(ChromeClient):
    def __init__(self) -> None:
        super().__init__(QWebSocket())
        self.messages: list[dict[str, Any]] = []

    def send(self, message: dict[str, Any]) -> None:
        self.messages.append(message)

    def reply_of(self, call_id: Any) -> dict[str, Any] | None:
        return next((m for m in self.messages if m.get("id") == call_id), None)

    def events_named(self, name: str) -> list[list[Any]]:
        return [m["args"] for m in self.messages if m.get("event") == name]


class FakeCdpPage(QObject):
    def __init__(self) -> None:
        super().__init__()
        mode = QWebSocketServer.SslMode.NonSecureMode
        self.server = QWebSocketServer("fake-cdp", mode, self)
        self.server.newConnection.connect(self.accept)
        self.sockets: list[QWebSocket] = []
        self.server.listen(QHostAddress(QHostAddress.SpecialAddress.LocalHost), 0)

    def port(self) -> int:
        return int(self.server.serverPort())

    def accept(self) -> None:
        socket = self.server.nextPendingConnection()
        self.sockets.append(socket)
        socket.textMessageReceived.connect(lambda text: self.answer(socket, text))

    def answer(self, socket: QWebSocket, text: str) -> None:
        message = json.loads(text)
        session = {"sessionId": message["sessionId"]} if "sessionId" in message else {}
        if message["method"] == "Fail.please":
            reply = {"id": message["id"], "error": {"message": "It failed"}}
        else:
            reply = {"id": message["id"], "result": {"echo": message["method"]}} | session
        socket.sendTextMessage(json.dumps(reply))
        event = {"method": "Page.loadEventFired", "params": {"n": 1}} | session
        socket.sendTextMessage(json.dumps(event))

    def close_pages(self) -> None:
        for socket in self.sockets:
            socket.close()
