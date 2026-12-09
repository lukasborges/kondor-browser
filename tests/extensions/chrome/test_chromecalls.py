import json
from typing import Any

import pytest

from kondor.extensions.chrome import chromecalls
from kondor.extensions.chrome.chromecalls import reply_to
from kondor.extensions.chrome.chromeobjects import ChromeError
from kondor.extensions.chrome.chrometabs import matches, url_matches

pytestmark = pytest.mark.no_qt_log

TAB = {"id": 3, "windowId": 1, "active": True, "pinned": False, "url": "https://kde.org/news"}


def reply(message: Any) -> dict[str, Any]:
    return dict(json.loads(reply_to(json.dumps(message))))


def test_unknown_method_is_an_error_reply() -> None:
    answer = reply({"id": 7, "method": "debugger.attach", "args": []})
    assert answer == {
        "id": 7,
        "ok": False,
        "error": "chrome.debugger.attach is not supported by Kondor.",
    }


def test_unreadable_message_is_an_error_reply() -> None:
    answer = json.loads(reply_to("not json"))
    assert answer["ok"] is False
    assert answer["id"] is None


def test_handler_value_is_returned(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(chromecalls.HANDLERS, "tabs.get", lambda args: {"id": args[0]})
    assert reply({"id": 1, "method": "tabs.get", "args": [5]}) == {
        "id": 1,
        "ok": True,
        "value": {"id": 5},
    }


def test_chrome_error_message_reaches_the_extension(monkeypatch: pytest.MonkeyPatch) -> None:
    def missing(args: list[Any]) -> None:
        raise ChromeError("No tab with id: 9.")

    monkeypatch.setitem(chromecalls.HANDLERS, "tabs.get", missing)
    assert reply({"id": 2, "method": "tabs.get", "args": [9]})["error"] == "No tab with id: 9."


def test_bad_arguments_do_not_raise(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(chromecalls.HANDLERS, "tabs.get", lambda args: int(args[0]))
    answer = reply({"id": 3, "method": "tabs.get", "args": []})
    assert answer == {"id": 3, "ok": False, "error": "Invalid arguments for chrome.tabs.get."}


@pytest.mark.parametrize(
    ("criteria", "window_id", "expected"),
    [
        ({}, None, True),
        ({"active": True}, None, True),
        ({"pinned": True}, None, False),
        ({}, 1, True),
        ({}, 2, False),
        ({"url": "https://*.kde.org/*"}, None, True),
        ({"url": ["https://example.com/*"]}, None, False),
    ],
)
def test_query_criteria(criteria: dict[str, Any], window_id: int | None, expected: bool) -> None:
    assert matches(TAB, criteria, window_id) is expected


def test_all_urls_matches_any_page() -> None:
    assert url_matches("https://kde.org/", "<all_urls>")
