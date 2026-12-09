from collections.abc import Iterator

import pytest
from PySide6.QtCore import QObject, QUrl

from kondor.browser.tabs.tab import Tab
from kondor.browser.tabs.tabmodel import TabModel
from kondor.extensions.chrome import chromeobjects
from kondor.extensions.chrome.chromeobjects import TAB_IDS, ChromeError
from kondor.extensions.chrome.frames import chromeframes
from kondor.extensions.chrome.frames.chromeframes import ChromeFrames
from kondor.extensions.chrome.frames.framecalls import FRAME_HANDLERS

pytestmark = pytest.mark.no_qt_log

INFO_LEVEL = 0


@pytest.fixture
def frames(monkeypatch: pytest.MonkeyPatch) -> ChromeFrames:
    registry = ChromeFrames()
    monkeypatch.setattr(ChromeFrames, "_instance", registry)
    return registry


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


def normal_tab(model: TabModel) -> Tab:
    return next(tab for tab in model.all_tabs() if not tab.isPrivate)


def private_tab(model: TabModel) -> Tab:
    return next(tab for tab in model.all_tabs() if tab.isPrivate)


def test_top_frame_marker_gives_the_tab_of_its_page(frames: ChromeFrames, model: TabModel) -> None:
    tab = normal_tab(model)
    frames.noteConsoleMessage(tab, INFO_LEVEL, "kondor-frame abc top")
    answer = FRAME_HANDLERS["kondor.frameTab"](["abc"])
    assert answer["frameId"] == 0
    assert answer["tab"]["id"] == TAB_IDS.id_of(tab)
    assert answer["tab"]["url"] == "https://a.example"


def test_sub_frames_get_their_own_ids(frames: ChromeFrames, model: TabModel) -> None:
    tab = normal_tab(model)
    for nonce in ("one", "two"):
        frames.noteConsoleMessage(tab, INFO_LEVEL, f"kondor-frame {nonce} sub")
    ids = [FRAME_HANDLERS["kondor.frameTab"]([nonce])["frameId"] for nonce in ("one", "two")]
    assert len(set(ids)) == len(ids)
    assert 0 not in ids


def test_first_page_to_announce_a_frame_keeps_it(frames: ChromeFrames, model: TabModel) -> None:
    tab = normal_tab(model)
    frames.noteConsoleMessage(tab, INFO_LEVEL, "kondor-frame abc top")
    frames.noteConsoleMessage(tab, INFO_LEVEL, "kondor-frame abc sub")
    assert FRAME_HANDLERS["kondor.frameTab"](["abc"])["frameId"] == 0


def test_private_tab_frames_are_never_remembered(frames: ChromeFrames, model: TabModel) -> None:
    frames.noteConsoleMessage(private_tab(model), INFO_LEVEL, "kondor-frame abc top")
    with pytest.raises(ChromeError):
        FRAME_HANDLERS["kondor.frameTab"](["abc"])


def test_unknown_frame_is_an_error(frames: ChromeFrames, model: TabModel) -> None:
    with pytest.raises(ChromeError):
        FRAME_HANDLERS["kondor.frameTab"](["never announced"])


def test_frames_of_a_tab_can_be_narrowed_to_one_frame(
    frames: ChromeFrames, model: TabModel
) -> None:
    tab = normal_tab(model)
    frames.noteConsoleMessage(tab, INFO_LEVEL, "kondor-frame top-one top")
    frames.noteConsoleMessage(tab, INFO_LEVEL, "kondor-frame sub-one sub")
    tab_id = TAB_IDS.id_of(tab)
    everything = FRAME_HANDLERS["kondor.framesOf"]([tab_id])
    assert [frame["nonce"] for frame in everything] == ["top-one", "sub-one"]
    assert FRAME_HANDLERS["kondor.framesOf"]([tab_id, {"frameId": 0}]) == [
        {"nonce": "top-one", "frameId": 0}
    ]


def test_ordinary_console_messages_are_logged_again(
    frames: ChromeFrames, model: TabModel, monkeypatch: pytest.MonkeyPatch
) -> None:
    logged: list[tuple[int, str]] = []
    monkeypatch.setattr(chromeframes, "log_page_message", lambda *entry: logged.append(entry))
    frames.noteConsoleMessage(normal_tab(model), INFO_LEVEL, "kondor-frame is a nice name")
    assert logged == [(INFO_LEVEL, "kondor-frame is a nice name")]
    assert FRAME_HANDLERS["kondor.framesOf"]([TAB_IDS.id_of(normal_tab(model))]) == []


def test_oldest_frames_are_forgotten_past_the_limit(
    frames: ChromeFrames, model: TabModel, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(chromeframes, "REMEMBERED_FRAMES", 2)
    for nonce in ("one", "two", "three"):
        frames.noteConsoleMessage(normal_tab(model), INFO_LEVEL, f"kondor-frame {nonce} sub")
    assert frames.frame("one") is None
    assert frames.frame("three") is not None


def test_known_frame_gets_its_page_code_run_in_its_own_tab(
    frames: ChromeFrames, model: TabModel
) -> None:
    tab = normal_tab(model)
    frames.noteConsoleMessage(tab, INFO_LEVEL, "kondor-frame abc top")
    assert frames.pageCodeAsked(tab, "kondor-page abc let a = 1; a + 1") == "let a = 1; a + 1"


def test_page_code_is_refused_from_another_tab_or_an_unknown_frame(
    frames: ChromeFrames, model: TabModel
) -> None:
    frames.noteConsoleMessage(normal_tab(model), INFO_LEVEL, "kondor-frame abc top")
    assert frames.pageCodeAsked(private_tab(model), "kondor-page abc alert(1)") == ""
    assert frames.pageCodeAsked(normal_tab(model), "kondor-page other alert(1)") == ""


def test_ordinary_messages_ask_for_no_page_code(frames: ChromeFrames, model: TabModel) -> None:
    assert frames.pageCodeAsked(normal_tab(model), "hello from the page") == ""


def test_known_frame_gets_its_code_run_in_a_user_script_world(
    frames: ChromeFrames, model: TabModel
) -> None:
    tab = normal_tab(model)
    frames.noteConsoleMessage(tab, INFO_LEVEL, "kondor-frame abc top")
    asked = frames.worldCodeAsked(tab, "kondor-world abc 130 let a = 1;")
    assert asked == {"code": "let a = 1;", "world": 130}


def test_world_code_is_refused_outside_the_user_script_worlds(
    frames: ChromeFrames, model: TabModel
) -> None:
    tab = normal_tab(model)
    frames.noteConsoleMessage(tab, INFO_LEVEL, "kondor-frame abc top")
    for world in ("0", "1", "127", "256", "x"):
        assert frames.worldCodeAsked(tab, f"kondor-world abc {world} alert(1)") == {}
    assert frames.worldCodeAsked(private_tab(model), "kondor-world abc 130 alert(1)") == {}
    assert frames.worldCodeAsked(tab, "kondor-page abc alert(1)") == {}


def test_known_frame_gets_its_code_run_in_the_world_that_asked(
    frames: ChromeFrames, model: TabModel
) -> None:
    tab = normal_tab(model)
    frames.noteConsoleMessage(tab, INFO_LEVEL, "kondor-frame abc top")
    asked = frames.ownCodeAsked(tab, "kondor-own abc let a = 1; a + 1")
    assert asked["code"] == "let a = 1; a + 1"
    assert asked["probe"].endswith('__kondorContent.nonce === "abc"')


def test_own_code_is_refused_from_another_tab_or_an_unknown_frame(
    frames: ChromeFrames, model: TabModel
) -> None:
    frames.noteConsoleMessage(normal_tab(model), INFO_LEVEL, "kondor-frame abc top")
    assert frames.ownCodeAsked(private_tab(model), "kondor-own abc alert(1)") == {}
    assert frames.ownCodeAsked(normal_tab(model), "kondor-own other alert(1)") == {}
    assert frames.ownCodeAsked(normal_tab(model), "hello from the page") == {}
