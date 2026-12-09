from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from PySide6.QtCore import QObject, QUrl

from kondor.browser.tabs.tab import Tab
from kondor.browser.tabs.tabmodel import TabModel
from kondor.extensions.chrome import chromeobjects
from kondor.extensions.chrome.chromecalls import HANDLERS
from kondor.extensions.chrome.chromeobjects import TAB_IDS, ChromeError
from kondor.extensions.chrome.menus import menustore
from kondor.extensions.chrome.menus.chromemenus import ChromeMenus
from kondor.extensions.chrome.startup import installrecord

pytestmark = pytest.mark.no_qt_log

EXTENSION = "abcdefghijklmnop"
PAGE = {"pageUrl": "https://a.example/"}
SELECTION = PAGE | {"selectionText": "kondor"}
LINK = PAGE | {"linkUrl": "https://kde.org/"}


@pytest.fixture
def menus(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> ChromeMenus:
    monkeypatch.setattr(menustore, "store_path", lambda: tmp_path / "profile" / "menus.json")
    monkeypatch.setattr(installrecord, "record_path", lambda: tmp_path / "versions.json")
    registry = ChromeMenus()
    monkeypatch.setattr(ChromeMenus, "_instance", registry)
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


def create(item: dict[str, Any]) -> None:
    HANDLERS["contextMenus.create"]([EXTENSION, item, "Test Extension"])


def texts(entries: list[dict[str, Any]]) -> list[str]:
    return [str(entry.get("text", "-")) for entry in entries]


def test_item_appears_only_in_its_contexts(menus: ChromeMenus, model: TabModel) -> None:
    create({"id": "copy", "title": "Copy value", "contexts": ["selection"]})
    tab = normal_tab(model)
    assert menus.entriesFor(tab, PAGE) == []
    assert texts(menus.entriesFor(tab, SELECTION)) == ["Copy value"]


def test_item_without_contexts_is_a_page_item(menus: ChromeMenus, model: TabModel) -> None:
    create({"id": "page", "title": "On the page"})
    tab = normal_tab(model)
    assert texts(menus.entriesFor(tab, PAGE)) == ["On the page"]
    assert menus.entriesFor(tab, LINK) == []


def test_several_items_go_under_the_extension_name(menus: ChromeMenus, model: TabModel) -> None:
    create({"id": "one", "title": "One", "contexts": ["all"]})
    create({"id": "line", "type": "separator", "contexts": ["all"]})
    create({"id": "two", "title": "Two", "contexts": ["all"]})
    [group] = menus.entriesFor(normal_tab(model), PAGE)
    assert group["text"] == "Test Extension"
    assert texts(group["submenu"]) == ["One", "-", "Two"]


def test_children_go_in_their_parent_submenu(menus: ChromeMenus, model: TabModel) -> None:
    create({"id": "parent", "title": "Parent", "contexts": ["link"]})
    create({"id": "child", "title": "Child", "parentId": "parent"})
    [parent] = menus.entriesFor(normal_tab(model), LINK)
    assert texts(parent["submenu"]) == ["Child"]
    assert menus.entriesFor(normal_tab(model), PAGE) == []


def test_title_shows_the_selected_text(menus: ChromeMenus, model: TabModel) -> None:
    create({"id": "find", "title": "Look up “%s”", "contexts": ["selection"]})
    assert texts(menus.entriesFor(normal_tab(model), SELECTION)) == ["Look up “kondor”"]


def test_document_patterns_limit_the_pages(menus: ChromeMenus, model: TabModel) -> None:
    create({"id": "kde", "title": "KDE only", "documentUrlPatterns": ["https://kde.org/*"]})
    tab = normal_tab(model)
    assert menus.entriesFor(tab, PAGE) == []
    assert texts(menus.entriesFor(tab, {"pageUrl": "https://kde.org/news"})) == ["KDE only"]


def test_private_tabs_get_no_extension_items(menus: ChromeMenus, model: TabModel) -> None:
    create({"id": "page", "title": "On the page"})
    private = next(tab for tab in model.all_tabs() if tab.isPrivate)
    assert menus.entriesFor(private, PAGE) == []


def test_click_tells_the_extension_what_was_clicked(menus: ChromeMenus, model: TabModel) -> None:
    create({"id": "copy", "title": "Copy value", "contexts": ["selection"]})
    clicks: list[tuple[str, list[Any]]] = []
    menus.clicked.connect(lambda extension, args: clicks.append((extension, args)))
    tab = normal_tab(model)
    [entry] = menus.entriesFor(tab, SELECTION)
    menus.click(tab, entry["data"])
    [(extension, (info, clicked_tab))] = clicks
    assert extension == EXTENSION
    assert info == SELECTION | {"menuItemId": "copy", "editable": False, "frameId": 0}
    assert clicked_tab["id"] == TAB_IDS.id_of(tab)


def test_click_flips_a_checkbox(menus: ChromeMenus, model: TabModel) -> None:
    create({"id": "on", "title": "Enabled", "type": "checkbox"})
    infos: list[dict[str, Any]] = []
    menus.clicked.connect(lambda extension, args: infos.append(args[0]))
    tab = normal_tab(model)
    menus.click(tab, menus.entriesFor(tab, PAGE)[0]["data"])
    assert (infos[0]["wasChecked"], infos[0]["checked"]) == (False, True)
    assert menus.entriesFor(tab, PAGE)[0]["checked"] is True


def test_same_id_twice_is_an_error(menus: ChromeMenus) -> None:
    create({"id": "one", "title": "One"})
    with pytest.raises(ChromeError, match="duplicate id one"):
        create({"id": "one", "title": "Again"})


def test_update_changes_an_item(menus: ChromeMenus, model: TabModel) -> None:
    create({"id": "one", "title": "One"})
    HANDLERS["contextMenus.update"]([EXTENSION, "one", {"title": "Renamed", "enabled": False}])
    [entry] = menus.entriesFor(normal_tab(model), PAGE)
    assert (entry["text"], entry["enabled"]) == ("Renamed", False)


def test_removing_a_parent_removes_its_children(menus: ChromeMenus, model: TabModel) -> None:
    create({"id": "parent", "title": "Parent"})
    create({"id": "child", "title": "Child", "parentId": "parent"})
    create({"id": "other", "title": "Other"})
    HANDLERS["contextMenus.remove"]([EXTENSION, "parent"])
    assert texts(menus.entriesFor(normal_tab(model), PAGE)) == ["Other"]
    HANDLERS["contextMenus.removeAll"]([EXTENSION])
    assert menus.entriesFor(normal_tab(model), PAGE) == []


def test_another_extension_cannot_remove_the_item(menus: ChromeMenus) -> None:
    create({"id": "one", "title": "One"})
    with pytest.raises(ChromeError):
        HANDLERS["contextMenus.remove"](["another extension", "one"])


def test_items_come_back_once_their_extension_runs_again(
    menus: ChromeMenus, model: TabModel
) -> None:
    create({"id": "page", "title": "On the page", "type": "checkbox"})
    menus.click(normal_tab(model), menus.entriesFor(normal_tab(model), PAGE)[0]["data"])
    restarted = ChromeMenus()
    assert restarted.entriesFor(normal_tab(model), PAGE) == []
    restarted.note_running(EXTENSION)
    [entry] = restarted.entriesFor(normal_tab(model), PAGE)
    assert (entry["text"], entry["checked"]) == ("On the page", True)


def test_installing_again_starts_without_items(menus: ChromeMenus, model: TabModel) -> None:
    create({"id": "page", "title": "On the page"})
    HANDLERS["kondor.installDetails"]([EXTENSION, "2.0"])
    assert menus.entriesFor(normal_tab(model), PAGE) == []
    assert ChromeMenus().menu_of(EXTENSION).items == {}
