from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any

import pytest
from PySide6.QtCore import QObject, QUrl
from pytestqt.qtbot import QtBot

from kondor.browser.tabs.tab import Tab
from kondor.browser.tabs.tabmodel import TabModel
from kondor.extensions.chrome import chromeobjects
from kondor.extensions.chrome.chromeobjects import TAB_IDS
from kondor.extensions.chrome.frames.chromeframes import ChromeFrames
from kondor.extensions.chrome.frames.framecalls import FRAME_HANDLERS
from kondor.extensions.chrome.navigation.chromenavigation import ChromeNavigation
from kondor.extensions.chrome.navigation.navigationcalls import NAVIGATION_HANDLERS

pytestmark = pytest.mark.no_qt_log

INFO_LEVEL = 0
LOAD_STOPPED = 1
LOAD_SUCCEEDED = 2
LOAD_FAILED = 3
PAGE = QUrl("https://a.example/page")
OTHER = QUrl("https://a.example/other")


class Heard:
    def __init__(self, navigation: ChromeNavigation) -> None:
        self.events: list[tuple[str, dict[str, Any]]] = []
        navigation.happened.connect(lambda name, details: self.events.append((name, details)))

    def names(self) -> list[str]:
        return [name for name, _ in self.events]


@dataclass
class Browsing:
    navigation: ChromeNavigation
    heard: Heard
    tab: Tab
    private_tab: Tab

    def load(self, url: QUrl, status: int = LOAD_SUCCEEDED) -> None:
        self.navigation.loadStarted(self.tab, url)
        self.navigation.loadEnded(self.tab, status, "")

    def announce(self, nonce: str, place: str = "top") -> None:
        frames = ChromeFrames.instance()
        frames.noteConsoleMessage(self.tab, INFO_LEVEL, f"kondor-frame {nonce} {place}")

    def known_frames(self) -> list[str]:
        known = FRAME_HANDLERS["kondor.framesOf"]([TAB_IDS.id_of(self.tab)])
        return [frame["nonce"] for frame in known]


@pytest.fixture
def model(
    qapp: object, isolated_profile: object, monkeypatch: pytest.MonkeyPatch
) -> Iterator[TabModel]:
    fake_window = QObject()
    tab_model = TabModel(fake_window)
    tab_model.addTab(False, QUrl("https://a.example"))
    tab_model.addTab(True, QUrl("https://private.example"))
    monkeypatch.setattr(chromeobjects, "normal_windows", lambda: [fake_window])
    yield tab_model
    fake_window.deleteLater()


@pytest.fixture
def browsing(model: TabModel, monkeypatch: pytest.MonkeyPatch) -> Browsing:
    navigation = ChromeNavigation()
    monkeypatch.setattr(ChromeNavigation, "_instance", navigation)
    monkeypatch.setattr(ChromeFrames, "_instance", ChromeFrames())
    tabs = model.all_tabs()
    normal = next(tab for tab in tabs if not tab.isPrivate)
    return Browsing(navigation, Heard(navigation), normal, next(t for t in tabs if t.isPrivate))


def test_a_load_that_succeeds_goes_through_every_stage_in_order(browsing: Browsing) -> None:
    browsing.load(PAGE)
    stages = ["onBeforeNavigate", "onCommitted", "onDOMContentLoaded", "onCompleted"]
    assert browsing.heard.names() == stages
    details = browsing.heard.events[0][1]
    assert details["tabId"] == TAB_IDS.id_of(browsing.tab)
    assert (details["frameId"], details["parentFrameId"]) == (0, -1)
    assert details["url"] == PAGE.toString()


def test_page_announcing_its_top_frame_commits_before_the_load_ends(browsing: Browsing) -> None:
    browsing.navigation.loadStarted(browsing.tab, PAGE)
    browsing.announce("new")
    assert browsing.heard.names() == ["onBeforeNavigate", "onCommitted"]
    assert browsing.heard.events[1][1]["transitionType"] == "link"


def test_two_extensions_announcing_one_page_commit_it_once(browsing: Browsing) -> None:
    browsing.navigation.loadStarted(browsing.tab, PAGE)
    browsing.announce("first")
    browsing.announce("second")
    browsing.navigation.loadEnded(browsing.tab, LOAD_SUCCEEDED, "")
    assert browsing.heard.names().count("onCommitted") == 1
    assert browsing.known_frames() == ["first", "second"]


def test_frames_of_the_page_left_behind_are_forgotten_when_the_next_one_announces(
    browsing: Browsing,
) -> None:
    browsing.announce("old")
    browsing.announce("oldchild", "sub")
    browsing.navigation.loadStarted(browsing.tab, OTHER)
    browsing.announce("new")
    assert browsing.known_frames() == ["new"]


def test_redirected_load_commits_with_the_address_it_landed_on(browsing: Browsing) -> None:
    browsing.navigation.loadStarted(browsing.tab, PAGE)
    browsing.navigation.urlChanged(browsing.tab, OTHER)
    browsing.navigation.loadEnded(browsing.tab, LOAD_SUCCEEDED, "")
    assert browsing.heard.events[1][1]["url"] == OTHER.toString()


def test_failed_load_reports_its_error_and_never_completes(browsing: Browsing) -> None:
    browsing.navigation.loadStarted(browsing.tab, PAGE)
    browsing.navigation.loadEnded(browsing.tab, LOAD_FAILED, "net::ERR_NAME_NOT_RESOLVED")
    assert browsing.heard.names() == ["onBeforeNavigate", "onErrorOccurred"]
    assert browsing.heard.events[1][1]["error"] == "net::ERR_NAME_NOT_RESOLVED"


def test_stopped_load_reports_that_it_was_aborted(browsing: Browsing) -> None:
    browsing.load(PAGE, LOAD_STOPPED)
    assert browsing.heard.names() == ["onBeforeNavigate", "onErrorOccurred"]
    assert browsing.heard.events[1][1]["error"] == "net::ERR_ABORTED"


@pytest.mark.parametrize(
    "move",
    [
        ("https://a.example/page#part", "onReferenceFragmentUpdated"),
        ("https://a.example/pushed", "onHistoryStateUpdated"),
    ],
)
def test_address_changing_without_a_load_is_a_move_inside_the_document(
    browsing: Browsing, qtbot: QtBot, move: tuple[str, str]
) -> None:
    after, event = move
    browsing.load(PAGE)
    browsing.navigation.urlChanged(browsing.tab, QUrl(after))
    qtbot.waitUntil(lambda: browsing.heard.names()[-1] == event)
    assert browsing.heard.events[-1][1]["url"] == after


def test_address_set_just_before_its_load_starts_is_not_a_move_inside_the_document(
    browsing: Browsing, qtbot: QtBot
) -> None:
    browsing.load(PAGE)
    browsing.navigation.urlChanged(browsing.tab, OTHER)
    browsing.navigation.loadStarted(browsing.tab, OTHER)
    qtbot.wait(300)
    assert "onHistoryStateUpdated" not in browsing.heard.names()


def test_private_tabs_report_nothing(browsing: Browsing) -> None:
    browsing.navigation.loadStarted(browsing.private_tab, PAGE)
    browsing.navigation.urlChanged(browsing.private_tab, OTHER)
    browsing.navigation.loadEnded(browsing.private_tab, LOAD_SUCCEEDED, "")
    assert browsing.heard.events == []


def test_all_frames_of_a_tab_start_with_its_top_frame(browsing: Browsing) -> None:
    details = {"tabId": TAB_IDS.id_of(browsing.tab)}
    frames = NAVIGATION_HANDLERS["webNavigation.getAllFrames"]([details])
    assert [(frame["frameId"], frame["url"]) for frame in frames] == [(0, "https://a.example")]
    assert NAVIGATION_HANDLERS["webNavigation.getFrame"]([details | {"frameId": 0}]) == frames[0]
    assert NAVIGATION_HANDLERS["webNavigation.getFrame"]([details | {"frameId": 7}]) is None
