from pathlib import Path
from typing import Any

import pytest
from PySide6.QtCore import QObject, Signal

from kondor.extensions.chrome.notifications.chromenotifications import ChromeNotifications
from kondor.extensions.chrome.notifications.desktopnotifications import (
    Content,
    notify_arguments,
    shown_id,
)
from kondor.extensions.chrome.notifications.notificationcalls import NOTIFICATION_HANDLERS
from kondor.extensions.chrome.notifications.notificationcontent import content_of

EXTENSION = "abcdefghijklmnopabcdefghijklmnop"
OTHER_EXTENSION = "ponmlkjihgfedcbaponmlkjihgfedcba"
BASIC = {"type": "basic", "title": "Done", "message": "3 banners hidden"}
CLOSED_BY_PERSON = 2
CLOSED_BY_CALL = 3
DESKTOP_ID = 41


class FakeDesktop(QObject):
    shown = Signal(str, int)
    actionInvoked = Signal(int, str)
    closed = Signal(int, int)

    def __init__(self) -> None:
        super().__init__()
        self.sent: list[tuple[str, Content, int]] = []
        self.closing: list[int] = []

    def show(self, key: str, content: Content, replaces: int) -> None:
        self.sent.append((key, content, replaces))

    def close(self, desktop_id: int) -> None:
        self.closing.append(desktop_id)

    def answer(self, desktop_id: int) -> None:
        self.shown.emit(self.sent[-1][0], desktop_id)


class Heard:
    def __init__(self, notifications: ChromeNotifications) -> None:
        self.events: list[tuple[str, str, list[Any]]] = []
        notifications.happened.connect(lambda *event: self.events.append(event))


@pytest.fixture
def desktop(qapp: object) -> FakeDesktop:
    return FakeDesktop()


@pytest.fixture
def heard(desktop: FakeDesktop, monkeypatch: pytest.MonkeyPatch) -> Heard:
    notifications = ChromeNotifications(desktop)  # type: ignore[arg-type]
    monkeypatch.setattr(ChromeNotifications, "_instance", notifications)
    return Heard(notifications)


def call(method: str, *args: Any) -> Any:
    return NOTIFICATION_HANDLERS[f"notifications.{method}"]([EXTENSION, *args])


def test_created_notification_goes_to_the_desktop(desktop: FakeDesktop, heard: Heard) -> None:
    assert call("create", "done", BASIC) == "done"
    content = desktop.sent[0][1]
    assert (content.title, content.body) == ("Done", "3 banners hidden")
    assert call("getAll") == {"done": True}


def test_notification_without_an_id_gets_one(desktop: FakeDesktop, heard: Heard) -> None:
    first, second = call("create", "", BASIC), call("create", "", BASIC)
    assert first and second and first != second


def test_click_on_the_notification_reaches_its_extension(
    desktop: FakeDesktop, heard: Heard
) -> None:
    call("create", "done", BASIC)
    desktop.answer(41)
    desktop.actionInvoked.emit(41, "default")
    assert heard.events == [(EXTENSION, "onClicked", ["done"])]


def test_click_on_a_button_tells_which_one(desktop: FakeDesktop, heard: Heard) -> None:
    call("create", "ask", BASIC | {"buttons": [{"title": "Yes"}, {"title": "No"}]})
    desktop.answer(41)
    assert desktop.sent[0][1].actions == ["default", "", "button-0", "Yes", "button-1", "No"]
    desktop.actionInvoked.emit(41, "button-1")
    assert heard.events == [(EXTENSION, "onButtonClicked", ["ask", 1])]


@pytest.mark.parametrize("reason", [CLOSED_BY_PERSON, CLOSED_BY_CALL])
def test_closed_notification_is_reported_and_forgotten(
    desktop: FakeDesktop, heard: Heard, reason: int
) -> None:
    call("create", "done", BASIC)
    desktop.answer(41)
    desktop.closed.emit(41, reason)
    assert heard.events == [(EXTENSION, "onClosed", ["done", reason == CLOSED_BY_PERSON])]
    assert call("getAll") == {}


def test_clear_closes_it_on_the_desktop(desktop: FakeDesktop, heard: Heard) -> None:
    call("create", "done", BASIC)
    desktop.answer(41)
    assert call("clear", "done") is True
    assert desktop.closing == [41]
    assert call("clear", "never shown") is False


def test_notification_cleared_before_the_desktop_answered_is_closed_once_it_does(
    desktop: FakeDesktop, heard: Heard
) -> None:
    call("create", "done", BASIC)
    call("clear", "done")
    desktop.answer(41)
    assert desktop.closing == [41]


def test_update_replaces_the_shown_notification(desktop: FakeDesktop, heard: Heard) -> None:
    call("create", "done", BASIC)
    desktop.answer(41)
    assert call("update", "done", {"message": "4 banners hidden"}) is True
    _, content, replaces = desktop.sent[-1]
    assert (content.title, content.body, replaces) == ("Done", "4 banners hidden", 41)
    assert call("update", "never shown", BASIC) is False


def test_extensions_do_not_see_each_others_notifications(
    desktop: FakeDesktop, heard: Heard
) -> None:
    call("create", "done", BASIC)
    assert NOTIFICATION_HANDLERS["notifications.getAll"]([OTHER_EXTENSION]) == {}
    assert NOTIFICATION_HANDLERS["notifications.clear"]([OTHER_EXTENSION, "done"]) is False


def test_events_of_notifications_that_are_not_ours_are_ignored(
    desktop: FakeDesktop, heard: Heard
) -> None:
    desktop.actionInvoked.emit(7, "default")
    desktop.closed.emit(7, CLOSED_BY_PERSON)
    assert heard.events == []


def test_body_joins_message_context_and_list_items_as_plain_text() -> None:
    options = BASIC | {
        "contextMessage": "example.org",
        "items": [{"title": "<b>One</b>", "message": "first & only"}],
    }
    body = "3 banners hidden\nexample.org\n&lt;b&gt;One&lt;/b&gt;: first &amp; only"
    assert content_of(options, None).body == body


def test_icon_must_be_a_file_of_the_extension(tmp_path: Path) -> None:
    (tmp_path / "icon.png").write_bytes(b"png")
    assert content_of(BASIC | {"iconUrl": "/icon.png"}, tmp_path).icon.endswith("/icon.png")
    assert content_of(BASIC | {"iconUrl": "/../../etc/passwd"}, tmp_path).icon == ""


def test_notification_that_requires_interaction_never_expires() -> None:
    assert content_of(BASIC | {"requireInteraction": True}, None).timeout_ms == 0
    assert content_of(BASIC, None).timeout_ms == -1


def test_texts_reach_the_desktop_quoted_so_none_reads_as_an_option(qapp: object) -> None:
    content = Content("--help", 'say "hi"', "", ["default", ""], -1)
    arguments = notify_arguments(content, 41)
    assert arguments[-6:] == [
        '""',
        '"--help"',
        '"say \\"hi\\""',
        '["default", ""]',
        "{}",
        "int32 -1",
    ]
    assert arguments[-7] == "41"


def test_desktop_answer_carries_the_id_it_gave() -> None:
    assert shown_id(f"(uint32 {DESKTOP_ID},)\n") == DESKTOP_ID
    assert shown_id("Error: no such service") is None
