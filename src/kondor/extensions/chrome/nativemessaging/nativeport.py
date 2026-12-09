import json
import struct
from typing import Any

from PySide6.QtCore import QObject, QProcess, QTimer, Signal

from kondor.extensions.chrome.nativemessaging.nativehosts import NativeHost

LENGTH = struct.Struct("@I")
LARGEST_FROM_HOST = 1024 * 1024
LARGEST_TO_HOST = 64 * 1024 * 1024
EXITED = "Native host has exited."
BROKEN = "Error when communicating with the native messaging host."
NOT_STARTED = "Failed to start native messaging host."
TOO_LARGE = "Message is too large for the native messaging host."
KILL_AFTER_MILLISECONDS = 2000


class NativePort(QObject):
    received = Signal(object)
    closed = Signal(str)

    def __init__(self, host: NativeHost, origin: str, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._buffer = b""
        self._open = True
        self._process = QProcess(self)
        self._process.setProgram(host.path)
        self._process.setArguments([origin])
        self._process.setProcessChannelMode(QProcess.ProcessChannelMode.ForwardedErrorChannel)
        self._process.readyReadStandardOutput.connect(self.read)
        self._process.finished.connect(self.exited)
        self._process.errorOccurred.connect(self.failed)

    def start(self) -> None:
        self._process.start()

    def exited(self) -> None:
        self.end(EXITED)

    def failed(self, error: QProcess.ProcessError) -> None:
        if error == QProcess.ProcessError.FailedToStart:
            self.end(NOT_STARTED)

    def post(self, message: Any) -> bool:
        data = json.dumps(message, separators=(",", ":")).encode()
        if not self._open or len(data) > LARGEST_TO_HOST:
            return False
        self._process.write(LENGTH.pack(len(data)) + data)
        return True

    def read(self) -> None:
        self._buffer += bytes(self._process.readAllStandardOutput().data())
        while self._open and len(self._buffer) >= LENGTH.size:
            (size,) = LENGTH.unpack_from(self._buffer)
            if size > LARGEST_FROM_HOST:
                return self.end(BROKEN)
            if len(self._buffer) < LENGTH.size + size:
                return None
            self.deliver(self.take(size))

    def take(self, size: int) -> bytes:
        end = LENGTH.size + size
        data, self._buffer = self._buffer[LENGTH.size : end], self._buffer[end:]
        return data

    def deliver(self, data: bytes) -> None:
        try:
            self.received.emit(json.loads(data.decode()))
        except ValueError:
            self.end(BROKEN)

    def end(self, reason: str) -> None:
        if not self._open:
            return
        self.read_what_is_left()
        self._open = False
        self.stop_the_host()
        self.closed.emit(reason)

    def read_what_is_left(self) -> None:
        if self._process.bytesAvailable() > 0:
            self.read()

    def stop_listening(self) -> None:
        self._process.finished.disconnect(self.exited)
        self._process.errorOccurred.disconnect(self.failed)
        self._process.readyReadStandardOutput.disconnect(self.read)

    def stop_the_host(self) -> None:
        self.stop_listening()
        self._process.closeWriteChannel()
        if self._process.state() == QProcess.ProcessState.NotRunning:
            self.deleteLater()
        else:
            self._process.finished.connect(self.deleteLater)
            QTimer.singleShot(KILL_AFTER_MILLISECONDS, self._process, self._process.kill)

    def close(self) -> None:
        self.end("")
