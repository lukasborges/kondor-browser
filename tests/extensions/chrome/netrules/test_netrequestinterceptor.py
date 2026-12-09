from dataclasses import dataclass, field

from PySide6.QtCore import QUrl

from kondor.extensions.chrome.netrules.netrequestinterceptor import apply_outcome
from kondor.extensions.chrome.netrules.ruleoutcome import Outcome


@dataclass
class FakeInfo:
    blocked: bool = False
    redirected: str = ""
    headers: dict[bytes, bytes] = field(default_factory=dict)

    def block(self, should_block: bool) -> None:
        self.blocked = should_block

    def redirect(self, url: QUrl) -> None:
        self.redirected = url.toString()

    def httpHeaders(self) -> dict[bytes, bytes]:
        return self.headers

    def setHttpHeader(self, name: bytes, value: bytes) -> None:
        self.headers[name] = value


def test_a_blocking_outcome_blocks_and_changes_nothing_else() -> None:
    info = FakeInfo()
    apply_outcome(info, Outcome(blocks=True, redirect="https://b.example/"))  # type: ignore[arg-type]
    assert info.blocked and not info.redirected


def test_redirects_and_header_changes_are_applied() -> None:
    info = FakeInfo(headers={b"X-Tag": b"one"})
    headers = [
        {"header": "x-tag", "operation": "append", "value": "two"},
        {"header": "DNT", "operation": "set", "value": "1"},
        {"header": "Cookie", "operation": "remove"},
    ]
    apply_outcome(info, Outcome(redirect="https://b.example/", headers=headers))  # type: ignore[arg-type]
    assert info.redirected == "https://b.example/"
    assert info.headers == {b"X-Tag": b"one", b"x-tag": b"one, two", b"DNT": b"1"}
