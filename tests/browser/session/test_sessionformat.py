import pytest
from PySide6.QtCore import QUrl

from kondor.browser.session.sessionformat import from_json, to_json
from kondor.browser.session.sessionwindow import SessionGroup, SessionTab, SessionWindow
from tests.qmlsupport import captured_messages

COMPACT_VERSION_TWO = (
    b'{"version":2,"windows":[{"currentIndex":1,"tabs":['
    b'{"title":"A","url":"https://a.example/"},{"title":"","url":"about:newtab"}]}]}'
)
COMPACT_VERSION_THREE = (
    b'{"version":3,"windows":[{"currentIndex":1,"groups":[],"tabs":['
    b'{"title":"A","url":"https://a.example/"},{"title":"","url":"about:newtab"}]}]}'
)
VERSION_ONE = (
    b'{"version":1,"currentIndex":1,"tabs":['
    b'{"url":"https://a.example/","title":"A"},{"url":"https://b.example/","title":"B"}]}'
)


def sample_window() -> SessionWindow:
    return SessionWindow([SessionTab(QUrl("https://a.example/"), "A"), SessionTab(QUrl(), "")], 1)


def test_writes_the_compact_version_three_bytes() -> None:
    assert to_json([sample_window()]) == COMPACT_VERSION_THREE


def test_reads_the_version_two_format_without_groups() -> None:
    assert from_json(COMPACT_VERSION_TWO) == [sample_window()]


def test_round_trips_groups() -> None:
    tabs = [SessionTab(QUrl("https://a.example/"), "A", group=0), SessionTab(QUrl(), "")]
    window = SessionWindow(tabs, 0, [SessionGroup("Work", "green", True)])
    assert from_json(to_json([window])) == [window]


def test_drops_a_group_index_without_a_group() -> None:
    json = b'{"version":3,"windows":[{"tabs":[{"url":"https://a.example/","group":4}]}]}'
    assert from_json(json)[0].tabs[0].group == -1


def test_round_trips() -> None:
    windows = [sample_window(), SessionWindow([SessionTab(QUrl("https://b.example/"), "B")], 0)]
    assert from_json(to_json(windows)) == windows


def test_reads_the_version_one_format() -> None:
    first, second = QUrl("https://a.example/"), QUrl("https://b.example/")
    tabs = [SessionTab(first, "A"), SessionTab(second, "B")]
    assert from_json(VERSION_ONE) == [SessionWindow(tabs, 1)]


@pytest.mark.parametrize(
    ("json", "warning"),
    [
        (b"not json", "Kondor: ignoring invalid session file: "),
        (b'{"version":4,"windows":[]}', "Kondor: ignoring unsupported session file version"),
        (b'{"version":2,"windows":[{"currentIndex":0,"tabs":[]}]}', None),
    ],
    ids=["not json", "future version", "window without tabs"],
)
def test_ignores_invalid_and_future_files(json: bytes, warning: str | None) -> None:
    with captured_messages() as messages:
        assert from_json(json) == []
    if warning is not None:
        assert any(message.startswith(warning) for message in messages)


def test_reads_about_newtab_as_an_empty_url() -> None:
    json = b'{"version":2,"windows":[{"currentIndex":0,"tabs":[{"url":"about:newtab"}]}]}'
    assert from_json(json)[0].tabs[0].url.isEmpty()


def test_ignores_the_agent_keys_of_an_older_session() -> None:
    saved = (
        b'{"version":2,"windows":[{"currentIndex":0,"tabs":[{"url":"https://a.example/",'
        b'"title":"A","agentAccess":true,"agentName":"Claude Code"}]}]}'
    )

    loaded = from_json(saved)[0].tabs[0]

    assert (loaded.url.toString(), loaded.title) == ("https://a.example/", "A")
    assert b"agent" not in to_json(from_json(saved))
