from PySide6.QtCore import QT_TRANSLATE_NOOP, QObject, QUrl, Signal
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply

from kondor.extensions.chrome.store.updateservice import (
    UPDATE_SERVICE,
    redirected_request,
    service_url,
    translated,
)

CRX_MAGIC = b"Cr24"
MAX_CRX_BYTES = 512 * 1024 * 1024
NOT_AVAILABLE = QT_TRANSLATE_NOOP("ChromeWebStore", "The extension is not available for download")
TOO_LARGE = QT_TRANSLATE_NOOP("ChromeWebStore", "The extension is too large to download")


def download_url(extension_id: str, service: str = UPDATE_SERVICE) -> QUrl:
    return service_url(service, "redirect", [f"id%3D{extension_id}%26uc"])


class CrxDownload(QObject):
    progressed = Signal(int, int)
    finished = Signal(bytes)
    failed = Signal(str)

    def __init__(
        self, network: QNetworkAccessManager | None = None, parent: QObject | None = None
    ) -> None:
        super().__init__(parent)
        self.given_network = network
        self.service = UPDATE_SERVICE
        self.reply: QNetworkReply | None = None
        self.failure = ""

    def network(self) -> QNetworkAccessManager:
        if self.given_network is None:
            self.given_network = QNetworkAccessManager(self)
        return self.given_network

    def start(self, extension_id: str) -> None:
        self.cancel()
        self.failure = ""
        self.reply = self.network().get(
            redirected_request(download_url(extension_id, self.service))
        )
        self.reply.downloadProgress.connect(self.report_progress)
        self.reply.finished.connect(self.complete)

    def cancel(self) -> None:
        reply, self.reply = self.reply, None
        if reply is None:
            return
        reply.finished.disconnect(self.complete)
        reply.abort()
        reply.deleteLater()

    def report_progress(self, received: int, total: int) -> None:
        if received > MAX_CRX_BYTES and self.reply is not None:
            self.failure = translated(TOO_LARGE)
            self.reply.abort()
            return
        self.progressed.emit(received, total)

    def complete(self) -> None:
        reply, self.reply = self.reply, None
        assert reply is not None
        reply.deleteLater()
        if self.failure or reply.error() != QNetworkReply.NetworkError.NoError:
            self.failed.emit(self.failure or str(reply.errorString()))
            return
        self.deliver(bytes(reply.readAll().data()))

    def deliver(self, crx: bytes) -> None:
        if crx[:4] != CRX_MAGIC:
            self.failed.emit(translated(NOT_AVAILABLE))
            return
        self.finished.emit(crx)
