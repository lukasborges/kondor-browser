from typing import Any, Protocol

from PySide6.QtCore import QObject, QUrl
from PySide6.QtWebEngineCore import QWebEngineUrlRequestInfo, QWebEngineUrlRequestInterceptor

from kondor.extensions.chrome.netrules.rulecondition import Request
from kondor.extensions.chrome.netrules.ruleoutcome import Outcome

ResourceType = QWebEngineUrlRequestInfo.ResourceType
WEB_SCHEMES = {"http", "https", "ws", "wss"}
EXTENSION_SCHEME = "chrome-extension"
RESOURCE_TYPES = {
    ResourceType.ResourceTypeMainFrame: "main_frame",
    ResourceType.ResourceTypeNavigationPreloadMainFrame: "main_frame",
    ResourceType.ResourceTypeSubFrame: "sub_frame",
    ResourceType.ResourceTypeNavigationPreloadSubFrame: "sub_frame",
    ResourceType.ResourceTypeStylesheet: "stylesheet",
    ResourceType.ResourceTypeScript: "script",
    ResourceType.ResourceTypeImage: "image",
    ResourceType.ResourceTypeFavicon: "image",
    ResourceType.ResourceTypeFontResource: "font",
    ResourceType.ResourceTypeObject: "object",
    ResourceType.ResourceTypePluginResource: "object",
    ResourceType.ResourceTypeMedia: "media",
    ResourceType.ResourceTypeXhr: "xmlhttprequest",
    ResourceType.ResourceTypePing: "ping",
    ResourceType.ResourceTypeCspReport: "csp_report",
    ResourceType.ResourceTypeWebSocket: "websocket",
}
SETTING_OPERATIONS = ("set", "append")


class RuleSource(Protocol):
    def has_rules(self) -> bool: ...
    def outcome_for(self, request: Request) -> Outcome: ...


SOURCES: list[RuleSource] = []


def use(source: RuleSource) -> None:
    SOURCES[:] = [source]


def resource_type_of(info: QWebEngineUrlRequestInfo) -> str:
    return RESOURCE_TYPES.get(info.resourceType(), "other")


def is_web_request(info: QWebEngineUrlRequestInfo) -> bool:
    is_web = info.requestUrl().scheme() in WEB_SCHEMES
    return is_web and info.initiator().scheme() != EXTENSION_SCHEME


def request_of(info: QWebEngineUrlRequestInfo) -> Request:
    return Request(
        info.requestUrl().toString(),
        info.requestUrl().host().lower(),
        info.initiator().host().lower(),
        resource_type_of(info),
        bytes(info.requestMethod().data()).decode().lower(),
        info.firstPartyUrl().toString(),
    )


def header_value(info: QWebEngineUrlRequestInfo, change: dict[str, Any]) -> bytes:
    value = str(change.get("value", "")).encode()
    if change.get("operation") != "append":
        return value
    headers = {bytes(name).lower(): bytes(text) for name, text in info.httpHeaders().items()}
    current = headers.get(str(change["header"]).lower().encode())
    return value if not current else current + b", " + value


def apply_headers(info: QWebEngineUrlRequestInfo, changes: list[dict[str, Any]]) -> None:
    for change in changes:
        if change.get("operation") in SETTING_OPERATIONS and change.get("header"):
            info.setHttpHeader(str(change["header"]).encode(), header_value(info, change))


def apply_outcome(info: QWebEngineUrlRequestInfo, outcome: Outcome) -> None:
    if outcome.blocks:
        info.block(True)
        return
    if outcome.redirect:
        info.redirect(QUrl(outcome.redirect))
    apply_headers(info, outcome.headers)


class NetRequestInterceptor(QWebEngineUrlRequestInterceptor):
    def __init__(self, inner: QWebEngineUrlRequestInterceptor, parent: QObject | None) -> None:
        super().__init__(parent)
        self._inner = inner

    def interceptRequest(self, info: QWebEngineUrlRequestInfo) -> None:
        self._inner.interceptRequest(info)
        for source in SOURCES:
            if source.has_rules() and is_web_request(info):
                apply_outcome(info, source.outcome_for(request_of(info)))
