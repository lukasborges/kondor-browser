import json
from typing import Any

import shiboken6
from PySide6.QtCore import QUrl
from PySide6.QtWebSockets import QWebSocket


class ChromeClient:
    def __init__(self, socket: QWebSocket) -> None:
        self.socket = socket

    def extension_id(self) -> str:
        return str(QUrl(self.socket.origin()).host())

    def send(self, message: dict[str, Any]) -> None:
        if shiboken6.isValid(self.socket) and self.socket.isValid():
            self.socket.sendTextMessage(json.dumps(message))

    def reply(self, call_id: Any, value: Any) -> None:
        self.send({"id": call_id, "ok": True, "value": value})

    def fail(self, call_id: Any, error: str) -> None:
        self.send({"id": call_id, "ok": False, "error": error})

    def event(self, name: str, args: list[Any]) -> None:
        self.send({"event": name, "args": args})
