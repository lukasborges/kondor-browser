import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from PySide6.QtCore import QObject, QUrl

from kondor.browser.tabs.tab import Tab
from kondor.browser.tabs.tabmodel import TabModel
from kondor.extensions.chrome import chromeobjects
from kondor.extensions.chrome.action.chromeactions import ChromeActions
from kondor.extensions.chrome.chromecalls import HANDLERS
from kondor.extensions.chrome.chromeobjects import TAB_IDS, ChromeError

pytestmark = pytest.mark.no_qt_log

EXTENSION = "abcdefghijklmnop"
MANIFEST = {
    "name": "Test",
    "icons": {"16": "small.png", "128": "big.png"},
    "action": {"default_title": "Do it", "default_popup": "popup.html"},
}


@pytest.fixture
def actions(monkeypatch: pytest.MonkeyPatch) -> ChromeActions:
    registry = ChromeActions()
    monkeypatch.setattr(ChromeActions, "_instance", registry)
    return registry


@pytest.fixture
def tab(qapp: object, isolated_profile: object, monkeypatch: pytest.MonkeyPatch) -> Iterator[Tab]:
    fake_window = QObject()
    model = TabModel(fake_window)
    model.addTab(False, QUrl("https://a.example"))
    monkeypatch.setattr(chromeobjects, "normal_windows", lambda: [fake_window])
    yield model.all_tabs()[0]
    fake_window.deleteLater()


def extension_folder(folder: Path, manifest: dict[str, Any]) -> Path:
    folder.mkdir()
    (folder / "manifest.json").write_text(json.dumps(manifest))
    for name in ("small.png", "big.png", "other.png"):
        (folder / name).write_bytes(b"png")
    return folder


def registered(actions: ChromeActions, folder: Path) -> Path:
    actions.register(EXTENSION, extension_folder(folder, MANIFEST), "Test")
    return folder


def call(method: str, *args: Any) -> Any:
    return HANDLERS[f"action.{method}"]([EXTENSION, *args])


def test_manifest_gives_the_button_its_defaults(
    actions: ChromeActions, tab: Tab, tmp_path: Path
) -> None:
    folder = registered(actions, tmp_path / "ext")
    [button] = actions.actionsFor(tab)
    assert button["title"] == "Do it"
    assert button["iconSource"] == QUrl.fromLocalFile(str(folder / "big.png")).toString()
    assert button["popupUrl"] == f"chrome-extension://{EXTENSION}/popup.html"
    assert (button["badgeText"], button["enabled"]) == ("", True)


def test_extension_without_action_gets_no_button(
    actions: ChromeActions, tab: Tab, tmp_path: Path
) -> None:
    actions.register(EXTENSION, extension_folder(tmp_path / "ext", {"name": "Plain"}), "Plain")
    assert actions.actionsFor(tab) == []
    with pytest.raises(ChromeError):
        call("setTitle", {"title": "x"})


def test_tab_value_wins_over_the_global_one(
    actions: ChromeActions, tab: Tab, tmp_path: Path
) -> None:
    registered(actions, tmp_path / "ext")
    call("setBadgeText", {"text": "all"})
    call("setBadgeText", {"text": "7", "tabId": TAB_IDS.id_of(tab)})
    assert actions.actionsFor(tab)[0]["badgeText"] == "7"
    assert call("getBadgeText", {}) == "all"
    call("setBadgeText", {"text": None, "tabId": TAB_IDS.id_of(tab)})
    assert actions.actionsFor(tab)[0]["badgeText"] == "all"


def test_badge_colors_accept_names_and_arrays(
    actions: ChromeActions, tab: Tab, tmp_path: Path
) -> None:
    registered(actions, tmp_path / "ext")
    call("setBadgeBackgroundColor", {"color": "#ff0000"})
    call("setBadgeTextColor", {"color": [0, 0, 255, 255]})
    button = actions.actionsFor(tab)[0]
    assert (button["badgeColor"], button["badgeTextColor"]) == ("#ffff0000", "#ff0000ff")
    assert call("getBadgeBackgroundColor", {}) == [255, 0, 0, 255]


def test_empty_popup_turns_the_button_into_a_click(
    actions: ChromeActions, tab: Tab, tmp_path: Path
) -> None:
    registered(actions, tmp_path / "ext")
    call("setPopup", {"popup": ""})
    assert actions.actionsFor(tab)[0]["popupUrl"] == ""
    clicks: list[tuple[str, list[Any]]] = []
    actions.clicked.connect(lambda extension, args: clicks.append((extension, args)))
    actions.click(tab, EXTENSION)
    assert clicks[0][0] == EXTENSION
    assert clicks[0][1][0]["id"] == TAB_IDS.id_of(tab)


def test_icon_must_be_a_file_of_the_extension(
    actions: ChromeActions, tab: Tab, tmp_path: Path
) -> None:
    folder = registered(actions, tmp_path / "ext")
    call("setIcon", {"path": "/other.png"})
    other = QUrl.fromLocalFile(str(folder / "other.png")).toString()
    assert actions.actionsFor(tab)[0]["iconSource"] == other
    (tmp_path / "outside.png").write_bytes(b"png")
    call("setIcon", {"path": "/../outside.png"})
    assert actions.actionsFor(tab)[0]["iconSource"].endswith("big.png")


def test_drawn_icon_becomes_a_file_for_the_button(
    actions: ChromeActions, tab: Tab, tmp_path: Path
) -> None:
    registered(actions, tmp_path / "ext")
    call("setIcon", {"dataUrl": "data:image/png;base64,AAAA"})
    icon = QUrl(actions.actionsFor(tab)[0]["iconSource"])
    assert Path(icon.toLocalFile()).read_bytes() == b"\x00\x00\x00"


def test_icon_that_is_not_a_png_keeps_the_previous_one(
    actions: ChromeActions, tab: Tab, tmp_path: Path
) -> None:
    registered(actions, tmp_path / "ext")
    call("setIcon", {"dataUrl": "javascript:alert(1)"})
    assert actions.actionsFor(tab)[0]["iconSource"].endswith("big.png")


def test_disable_and_enable(actions: ChromeActions, tab: Tab, tmp_path: Path) -> None:
    registered(actions, tmp_path / "ext")
    call("disable")
    assert actions.actionsFor(tab)[0]["enabled"] is False
    assert call("isEnabled") is False
    call("enable", TAB_IDS.id_of(tab))
    assert actions.actionsFor(tab)[0]["enabled"] is True


def test_every_change_bumps_the_revision(actions: ChromeActions, tmp_path: Path) -> None:
    registered(actions, tmp_path / "ext")
    before = actions.property("revision")
    call("setTitle", {"title": "Renamed"})
    assert actions.property("revision") == before + 1
