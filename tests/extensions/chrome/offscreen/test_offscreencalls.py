from collections.abc import Iterator

import pytest
from PySide6.QtCore import QObject, Signal

from kondor.extensions.chrome.chromeobjects import ChromeError
from kondor.extensions.chrome.offscreen import offscreencalls
from kondor.extensions.chrome.offscreen.chromeoffscreen import (
    FOREIGN_DOCUMENT,
    NO_DOCUMENT,
    NO_PROFILE,
    SINGLE_DOCUMENT,
    ChromeOffscreen,
)

EXTENSION = "abcdefghijklmnopabcdefghijklmnop"
PAGE = f"chrome-extension://{EXTENSION}/offscreen.html"


class FakeView(QObject):
    loadingChanged = Signal(object)


@pytest.fixture
def offscreen(monkeypatch: pytest.MonkeyPatch) -> Iterator[ChromeOffscreen]:
    fresh = ChromeOffscreen()
    monkeypatch.setattr(ChromeOffscreen, "_instance", fresh)
    yield fresh
    fresh.deleteLater()


def opened(offscreen: ChromeOffscreen, monkeypatch: pytest.MonkeyPatch) -> ChromeOffscreen:
    monkeypatch.setattr(offscreen, "new_view", FakeView)
    offscreencalls.create_document([EXTENSION, {"url": PAGE, "reasons": ["DOM_PARSER"]}])
    return offscreen


def test_without_a_profile_no_document_is_created(offscreen: ChromeOffscreen) -> None:
    with pytest.raises(ChromeError, match=NO_PROFILE):
        offscreencalls.create_document([EXTENSION, {"url": PAGE}])
    assert offscreencalls.has_document([EXTENSION]) is False


def test_a_page_of_another_extension_is_refused(offscreen: ChromeOffscreen) -> None:
    with pytest.raises(ChromeError, match=FOREIGN_DOCUMENT):
        offscreencalls.create_document([EXTENSION, {"url": "https://example.org/"}])


def test_created_document_is_reported_with_its_url(
    offscreen: ChromeOffscreen, monkeypatch: pytest.MonkeyPatch
) -> None:
    opened(offscreen, monkeypatch)
    assert offscreencalls.has_document([EXTENSION]) is True
    assert offscreencalls.document_url([EXTENSION]) == PAGE


def test_only_one_document_per_extension(
    offscreen: ChromeOffscreen, monkeypatch: pytest.MonkeyPatch
) -> None:
    opened(offscreen, monkeypatch)
    with pytest.raises(ChromeError, match=SINGLE_DOCUMENT):
        offscreencalls.create_document([EXTENSION, {"url": PAGE}])


def test_closing_forgets_the_document(
    offscreen: ChromeOffscreen, monkeypatch: pytest.MonkeyPatch
) -> None:
    opened(offscreen, monkeypatch)
    offscreencalls.close_document([EXTENSION])
    assert offscreencalls.document_url([EXTENSION]) == ""
    with pytest.raises(ChromeError, match=NO_DOCUMENT):
        offscreencalls.close_document([EXTENSION])
