from collections.abc import Iterator
from typing import Any

import pytest
from PySide6.QtCore import QObject, QUrl

from kondor.browser.tabs.tabmodel import TabModel
from kondor.extensions.chrome import chromeobjects
from kondor.extensions.chrome.chromeinfo import tab_info
from kondor.extensions.chrome.chromeobjects import TAB_IDS, ChromeError, PlacedTab
from kondor.extensions.chrome.groups import chrometabgroups
from kondor.extensions.chrome.groups.chromegroupcalls import GROUP_HANDLERS

pytestmark = pytest.mark.no_qt_log


@pytest.fixture
def window(
    qapp: object, isolated_profile: object, monkeypatch: pytest.MonkeyPatch
) -> Iterator[QObject]:
    fake_window = QObject()
    model = TabModel(fake_window)
    for name in ("a", "b", "c"):
        model.addTab(False, QUrl(f"https://{name}.example"))
    monkeypatch.setattr(chromeobjects, "normal_windows", lambda: [fake_window])
    monkeypatch.setattr(chrometabgroups, "normal_windows", lambda: [fake_window])
    yield fake_window
    fake_window.deleteLater()


def model_of(window: QObject) -> TabModel:
    model = window.findChild(TabModel)
    assert isinstance(model, TabModel)
    return model


def tab_ids(window: QObject) -> list[int]:
    return [TAB_IDS.id_of(tab) for tab in model_of(window).all_tabs()]


def call(method: str, *args: Any) -> Any:
    return GROUP_HANDLERS[method](list(args))


def test_grouping_tabs_creates_one_group(window: QObject) -> None:
    first, second, _ = tab_ids(window)
    group_id = call("tabs.group", {"tabIds": [first, second]})
    groups = call("tabGroups.query", {})
    assert [group["id"] for group in groups] == [group_id]
    tabs = model_of(window).all_tabs()
    assert tabs[0].group is tabs[1].group is not None


def test_tab_info_reports_its_group(window: QObject) -> None:
    first = tab_ids(window)[0]
    group_id = call("tabs.group", {"tabIds": first})
    tab = model_of(window).all_tabs()[0]
    assert tab_info(PlacedTab(window, model_of(window), tab))["groupId"] == group_id


def test_adding_to_an_existing_group(window: QObject) -> None:
    first, _, third = tab_ids(window)
    group_id = call("tabs.group", {"tabIds": [first]})
    assert call("tabs.group", {"tabIds": [third], "groupId": group_id}) == group_id
    grouped = [tab for tab in model_of(window).all_tabs() if tab.group is not None]
    assert len(grouped) == len([first, third])


def test_update_sets_title_and_maps_chrome_colors(window: QObject) -> None:
    group_id = call("tabs.group", {"tabIds": [tab_ids(window)[0]]})
    info = call("tabGroups.update", group_id, {"title": "agent", "color": "grey"})
    assert (info["title"], info["color"]) == ("agent", "grey")
    assert model_of(window).all_tabs()[0].group.color == "gray"


def test_query_filters_by_title(window: QObject) -> None:
    first, second, _ = tab_ids(window)
    named = call("tabs.group", {"tabIds": [first]})
    call("tabs.group", {"tabIds": [second]})
    call("tabGroups.update", named, {"title": "agent"})
    assert [group["id"] for group in call("tabGroups.query", {"title": "agent"})] == [named]


def test_ungroup_removes_the_empty_group(window: QObject) -> None:
    first = tab_ids(window)[0]
    call("tabs.group", {"tabIds": [first]})
    call("tabs.ungroup", [first])
    assert call("tabGroups.query", {}) == []


def test_unknown_group_is_an_error(window: QObject) -> None:
    with pytest.raises(ChromeError, match="No group with id: 999."):
        call("tabGroups.get", 999)


def test_pinned_tab_cannot_start_a_group(window: QObject) -> None:
    model_of(window).setPinned(0, True)
    with pytest.raises(ChromeError, match="Pinned tabs cannot be grouped."):
        call("tabs.group", {"tabIds": [TAB_IDS.id_of(model_of(window).all_tabs()[0])]})
