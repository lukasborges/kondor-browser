from dataclasses import dataclass, field

import pytest
from PySide6.QtCore import QUrl
from PySide6.QtWebEngineCore import QWebEngineUrlRequestInfo

from kondor.adblock.adblockinterceptor import AdBlockInterceptor
from kondor.adblock.filters.filterengine import FilterEngine

ResourceType = QWebEngineUrlRequestInfo.ResourceType
LISTED = "https://ads.example/list.json"


@dataclass
class FakeRequest:
    initiator_url: str
    request_url: str = LISTED
    blocked: list[bool] = field(default_factory=list)

    def requestUrl(self) -> QUrl:
        return QUrl(self.request_url)

    def initiator(self) -> QUrl:
        return QUrl(self.initiator_url)

    def firstPartyUrl(self) -> QUrl:
        return QUrl(self.initiator_url)

    def resourceType(self) -> QWebEngineUrlRequestInfo.ResourceType:
        return ResourceType.ResourceTypeXhr

    def block(self, should_block: bool) -> None:
        self.blocked.append(should_block)


class EverythingListed(FilterEngine):
    def __init__(self) -> None:
        pass

    def should_block(self, url: QUrl, first_party_host: str, kind: object) -> bool:
        return True


@pytest.mark.parametrize(
    ("initiator", "blocked"),
    [("chrome-extension://abcdefghijklmnopabcdefghijklmnop", []), ("https://site.example", [True])],
)
def test_requests_an_extension_makes_itself_are_never_filtered(
    initiator: str, blocked: list[bool]
) -> None:
    interceptor = AdBlockInterceptor()
    interceptor.set_engine(EverythingListed())
    request = FakeRequest(initiator)
    interceptor.interceptRequest(request)  # type: ignore[arg-type]
    assert request.blocked == blocked
