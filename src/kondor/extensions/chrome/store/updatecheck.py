from xml.etree import ElementTree

from PySide6.QtCore import QT_TRANSLATE_NOOP, QObject, QUrl, Signal
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply

from kondor.extensions.chrome.store.updateservice import (
    UPDATE_SERVICE,
    redirected_request,
    service_url,
    translated,
)

BAD_RESPONSE = QT_TRANSLATE_NOOP("ChromeWebStore", "The update service sent an invalid response")


def local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def children_named(element: ElementTree.Element, name: str) -> list[ElementTree.Element]:
    return [child for child in element if local_name(child.tag) == name]


def offered_version(app: ElementTree.Element) -> str | None:
    for check in children_named(app, "updatecheck"):
        if check.get("status") == "ok" and check.get("version"):
            return check.get("version")
    return None


def available_versions(xml: bytes) -> dict[str, str]:
    try:
        root = ElementTree.fromstring(xml)
    except ElementTree.ParseError as error:
        raise ValueError("invalid update response") from error
    offers = {app.get("appid", ""): offered_version(app) for app in children_named(root, "app")}
    return {app: version for app, version in offers.items() if app and version}


def version_numbers(version: str) -> list[int]:
    return [int(part) if part.isdigit() else 0 for part in version.strip().split(".")]


def is_newer(candidate: str, current: str) -> bool:
    new, old = version_numbers(candidate), version_numbers(current)
    width = max(len(new), len(old))
    return new + [0] * (width - len(new)) > old + [0] * (width - len(old))


def check_url(versions: dict[str, str], service: str = UPDATE_SERVICE) -> QUrl:
    apps = [f"id%3D{app}%26v%3D{version}%26uc" for app, version in versions.items()]
    return service_url(service, "updatecheck", apps)


class UpdateCheck(QObject):
    checked = Signal(dict)
    failed = Signal(str)

    def __init__(
        self, network: QNetworkAccessManager | None = None, parent: QObject | None = None
    ) -> None:
        super().__init__(parent)
        self.given_network = network
        self.service = UPDATE_SERVICE

    def network(self) -> QNetworkAccessManager:
        if self.given_network is None:
            self.given_network = QNetworkAccessManager(self)
        return self.given_network

    def check(self, versions: dict[str, str]) -> None:
        reply = self.network().get(redirected_request(check_url(versions, self.service)))
        reply.finished.connect(lambda: self.complete(reply))

    def complete(self, reply: QNetworkReply) -> None:
        reply.deleteLater()
        if reply.error() != QNetworkReply.NetworkError.NoError:
            self.failed.emit(str(reply.errorString()))
            return
        try:
            self.checked.emit(available_versions(bytes(reply.readAll().data())))
        except ValueError:
            self.failed.emit(translated(BAD_RESPONSE))
