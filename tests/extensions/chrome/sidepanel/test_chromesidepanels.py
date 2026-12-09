import json
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest
from PySide6.QtCore import QObject, QUrl

from kondor.browser.tabs.tab import Tab
from kondor.browser.tabs.tabmodel import TabModel
from kondor.extensions.chrome import chromeobjects
from kondor.extensions.chrome.chromeobjects import TAB_IDS, WINDOW_IDS, ChromeError
from kondor.extensions.chrome.sidepanel import chromesidepanels, panelstate
from kondor.extensions.chrome.sidepanel.chromesidepanels import ChromeSidePanels
from kondor.extensions.chrome.sidepanel.sidepanelcalls import SIDE_PANEL_HANDLERS

pytestmark = pytest.mark.no_qt_log

EXTENSION = "abcdefghijklmnopabcdefghijklmnop"
PANEL_URL = f"chrome-extension://{EXTENSION}/panel.html"


@dataclass
class Browser:
    panels: ChromeSidePanels
    window: QObject
    tab: Tab
    other_tab: Tab
    private_tab: Tab

    def shown(self, tab: Tab | None = None) -> dict[str, str]:
        return self.panels.panelFor(tab or self.tab)


def folder_with(root: Path, manifest: dict[str, Any]) -> Path:
    (root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return root


@pytest.fixture
def browser(
    isolated_profile: object, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Iterator[Browser]:
    monkeypatch.setattr(panelstate, "store_path", lambda: tmp_path / "panels.json")
    window = QObject()
    model = TabModel(window)
    for is_private in (False, False, True):
        model.addTab(is_private, QUrl("https://a.example"))
    monkeypatch.setattr(chromeobjects, "normal_windows", lambda: [window])
    monkeypatch.setattr(chromesidepanels, "focused_window", lambda: window)
    panels = ChromeSidePanels()
    panels.register(
        EXTENSION, folder_with(tmp_path, {"side_panel": {"default_path": "panel.html"}}), "Notes"
    )
    monkeypatch.setattr(ChromeSidePanels, "_instance", panels)
    yield Browser(panels, window, *model.all_tabs())
    window.deleteLater()


def call(method: str, details: dict[str, Any] | None = None) -> Any:
    return SIDE_PANEL_HANDLERS[f"sidePanel.{method}"]([EXTENSION, details or {}])


def test_panel_is_closed_until_something_opens_it(browser: Browser) -> None:
    assert browser.shown() == {}
    assert call("getOptions") == {"path": "panel.html", "enabled": True}


def test_extension_opens_its_panel_in_a_window(browser: Browser) -> None:
    call("open", {"windowId": WINDOW_IDS.id_of(browser.window)})
    assert browser.shown() == {"extensionId": EXTENSION, "title": "Notes", "url": PANEL_URL}
    assert browser.shown(browser.other_tab)["url"] == PANEL_URL


def test_panel_opened_for_a_tab_shows_in_that_tabs_window(browser: Browser) -> None:
    call("open", {"tabId": TAB_IDS.id_of(browser.tab)})
    assert browser.shown()["url"] == PANEL_URL


def test_private_tabs_never_show_a_panel(browser: Browser) -> None:
    call("open")
    assert browser.shown(browser.private_tab) == {}


def test_one_tab_can_have_its_own_page_or_no_panel(browser: Browser) -> None:
    call("open")
    call("setOptions", {"tabId": TAB_IDS.id_of(browser.tab), "path": "/tab.html"})
    call("setOptions", {"tabId": TAB_IDS.id_of(browser.other_tab), "enabled": False})
    assert browser.shown()["url"] == f"chrome-extension://{EXTENSION}/tab.html"
    assert browser.shown(browser.other_tab) == {}
    tab_options = call("getOptions", {"tabId": TAB_IDS.id_of(browser.other_tab)})
    assert (tab_options["enabled"], tab_options["path"]) == (False, "panel.html")


def test_closing_from_the_window_or_from_the_extension_hides_it(browser: Browser) -> None:
    call("open")
    browser.panels.close(browser.tab)
    assert browser.shown() == {}
    call("open")
    call("close")
    assert browser.shown() == {}


def test_action_click_toggles_the_panel_only_when_the_extension_asked(browser: Browser) -> None:
    assert browser.panels.toggleFromAction(browser.tab, EXTENSION) is False
    call("setPanelBehavior", {"openPanelOnActionClick": True})
    assert call("getPanelBehavior") == {"openPanelOnActionClick": True}
    assert browser.panels.toggleFromAction(browser.tab, EXTENSION) is True
    assert browser.shown()["url"] == PANEL_URL
    assert browser.panels.toggleFromAction(browser.tab, EXTENSION) is True
    assert browser.shown() == {}


def test_opening_on_action_click_is_remembered_at_the_next_start(browser: Browser) -> None:
    call("setPanelBehavior", {"openPanelOnActionClick": True})
    assert ChromeSidePanels().opens_on_action(EXTENSION) is True


def test_panel_without_a_page_shows_nothing(browser: Browser, tmp_path: Path) -> None:
    bare = tmp_path / "bare"
    bare.mkdir()
    browser.panels.register(EXTENSION, folder_with(bare, {}), "Notes")
    call("open")
    assert browser.shown() == {}
    call("setOptions", {"path": "late.html"})
    assert browser.shown()["url"] == f"chrome-extension://{EXTENSION}/late.html"


def test_extension_kondor_did_not_load_has_no_panel(browser: Browser) -> None:
    with pytest.raises(ChromeError, match="declares no side panel"):
        SIDE_PANEL_HANDLERS["sidePanel.open"](["unknown", {}])
