from dataclasses import dataclass
from typing import Any

from PySide6.QtCore import QUrl

from kondor.extensions.chrome.chromeobjects import ChromeError

PAGE_NOT_LOADED = "Authorization page could not be loaded."
USER_CLOSED = "The user did not approve access."
INTERACTION_REQUIRED = "User interaction required."
DEFAULT_NON_INTERACTIVE_TIMEOUT_MS = 1000
WEB_SCHEMES = ("http", "https")


@dataclass(frozen=True)
class AuthFlowDetails:
    extension_id: str
    url: QUrl
    interactive: bool = False
    abort_on_load: bool = True
    timeout_ms: int = DEFAULT_NON_INTERACTIVE_TIMEOUT_MS

    def redirect_prefix(self) -> str:
        return f"https://{self.extension_id}.chromiumapp.org/"

    def is_redirect(self, url: str) -> bool:
        return url.lower().startswith(self.redirect_prefix())

    def waits_for_load(self) -> bool:
        return not self.interactive and self.abort_on_load


def page_url(details: dict[str, Any]) -> QUrl:
    url = QUrl(str(details.get("url", "")))
    if not url.isValid() or url.scheme() not in WEB_SCHEMES:
        raise ChromeError(PAGE_NOT_LOADED)
    return url


def timeout_of(details: dict[str, Any]) -> int:
    value = details.get("timeoutMsForNonInteractive")
    return DEFAULT_NON_INTERACTIVE_TIMEOUT_MS if value is None else max(0, int(value))


def details_of(extension_id: str, details: Any) -> AuthFlowDetails:
    given = details if isinstance(details, dict) else {}
    return AuthFlowDetails(
        extension_id,
        page_url(given),
        bool(given.get("interactive", False)),
        bool(given.get("abortOnLoadForNonInteractive", True)),
        timeout_of(given),
    )
