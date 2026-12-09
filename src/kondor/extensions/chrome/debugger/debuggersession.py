import json
from dataclasses import dataclass
from typing import Any

from PySide6.QtCore import QObject, QUrl, Signal
from PySide6.QtWebSockets import QWebSocket

from kondor.extensions.chrome.chromeclient import ChromeClient

TARGET_CLOSED = "target_closed"


@dataclass(frozen=True)
class DebugTarget:
    tab_id: int
    target_id: str
    port: int

    def origin(self) -> str:
        return f"http://127.0.0.1:{self.port}"

    def page_url(self) -> QUrl:
        return QUrl(f"ws://127.0.0.1:{self.port}/devtools/page/{self.target_id}")


@dataclass(frozen=True)
class CdpCommand:
    method: str
    params: dict[str, Any]
    session_id: str | None


def cdp_message(command_id: int, command: CdpCommand) -> dict[str, Any]:
    message = {"id": command_id, "method": command.method, "params": command.params}
    if command.session_id:
        message["sessionId"] = command.session_id
    return message


def parsed(text: str) -> dict[str, Any]:
    try:
        message = json.loads(text)
    except ValueError:
        return {}
    return message if isinstance(message, dict) else {}


class DebuggerSession(QObject):
    closed = Signal(int)

    def __init__(self, client: ChromeClient, target: DebugTarget, parent: QObject) -> None:
        super().__init__(parent)
        self.client = client
        self._target = target
        self._socket = QWebSocket(target.origin(), parent=self)
        self._pending: dict[int, Any] = {}
        self._next_id = 0
        self._attach_call: Any = None
        self._attached = self._detaching = False
        self.connect_socket()

    def connect_socket(self) -> None:
        self._socket.connected.connect(self.on_connected)
        self._socket.disconnected.connect(self.on_disconnected)
        self._socket.textMessageReceived.connect(self.receive)

    def open(self, call_id: Any) -> None:
        self._attach_call = call_id
        self._socket.open(self._target.page_url())

    def on_connected(self) -> None:
        self._attached = True
        self.client.reply(self._attach_call, None)

    def on_disconnected(self) -> None:
        tab_id = self._target.tab_id
        if not self._attached:
            self.client.fail(self._attach_call, f"Cannot attach to the tab with id: {tab_id}.")
        self.fail_pending()
        if self._attached and not self._detaching:
            self.client.event("debugger.onDetach", [{"tabId": tab_id}, TARGET_CLOSED])
        self.closed.emit(tab_id)

    def fail_pending(self) -> None:
        for call_id in self._pending.values():
            self.client.fail(call_id, "Detached while handling command.")
        self._pending.clear()

    def send_command(self, call_id: Any, command: CdpCommand) -> None:
        self._next_id += 1
        self._pending[self._next_id] = call_id
        self._socket.sendTextMessage(json.dumps(cdp_message(self._next_id, command)))

    def receive(self, text: str) -> None:
        message = parsed(text)
        if "id" in message:
            self.answer(message)
        elif "method" in message:
            self.forward_event(message)

    def answer(self, message: dict[str, Any]) -> None:
        if message["id"] not in self._pending:
            return
        call_id = self._pending.pop(message["id"])
        error = message.get("error")
        if isinstance(error, dict):
            self.client.fail(call_id, str(error.get("message", "Unknown error.")))
        else:
            self.client.reply(call_id, message.get("result", {}))

    def forward_event(self, message: dict[str, Any]) -> None:
        source: dict[str, Any] = {"tabId": self._target.tab_id}
        if message.get("sessionId"):
            source["sessionId"] = message["sessionId"]
        params = message.get("params") or {}
        self.client.event("debugger.onEvent", [source, message["method"], params])

    def detach(self) -> None:
        self._detaching = True
        self._socket.close()
