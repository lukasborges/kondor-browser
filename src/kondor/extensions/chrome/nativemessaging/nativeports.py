from typing import Any, ClassVar

from PySide6.QtCore import QObject

from kondor.extensions.chrome.apievents.apievents import ChromeApiEvents
from kondor.extensions.chrome.chromeobjects import ChromeError
from kondor.extensions.chrome.nativemessaging.nativehosts import host_for
from kondor.extensions.chrome.nativemessaging.nativeport import TOO_LARGE, NativePort

MESSAGE_EVENT = "nativeMessaging.onMessage"
DISCONNECT_EVENT = "nativeMessaging.onDisconnect"
NO_PORT = "Attempting to use a disconnected port object"


class NativePorts(QObject):
    _instance: ClassVar["NativePorts | None"] = None

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._ports: dict[int, tuple[str, NativePort]] = {}
        self._next = 1

    @classmethod
    def instance(cls) -> "NativePorts":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def open(self, extension_id: str, name: str) -> int:
        port = NativePort(host_for(name, extension_id), f"chrome-extension://{extension_id}/", self)
        port_id, self._next = self._next, self._next + 1
        self._ports[port_id] = (extension_id, port)
        port.received.connect(self.heard)
        port.closed.connect(self.ended)
        port.start()
        return port_id

    def port_of(self, extension_id: str, port_id: int) -> NativePort:
        owner, port = self._ports.get(port_id, ("", None))
        if port is None or owner != extension_id:
            raise ChromeError(NO_PORT)
        return port

    def post(self, extension_id: str, port_id: int, message: Any) -> None:
        if not self.port_of(extension_id, port_id).post(message):
            raise ChromeError(TOO_LARGE)

    def close(self, extension_id: str, port_id: int) -> None:
        self.port_of(extension_id, port_id).close()

    def sending_port(self) -> tuple[int, str]:
        sender = self.sender()
        found = [(key, owner) for key, (owner, port) in self._ports.items() if port is sender]
        return found[0]

    def heard(self, message: Any) -> None:
        port_id, extension_id = self.sending_port()
        ChromeApiEvents.instance().happened.emit(extension_id, MESSAGE_EVENT, [port_id, message])

    def ended(self, reason: str) -> None:
        port_id, extension_id = self.sending_port()
        del self._ports[port_id]
        ChromeApiEvents.instance().happened.emit(extension_id, DISCONNECT_EVENT, [port_id, reason])

    def keep_only(self, extension_ids: list[str]) -> None:
        gone = [port for owner, port in self._ports.values() if owner not in extension_ids]
        for port in gone:
            port.close()
