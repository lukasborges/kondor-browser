from pathlib import Path
from typing import Any, ClassVar

from PySide6.QtCore import Property, QObject, Signal, Slot

from kondor.browser.tabs.tab import Tab
from kondor.extensions.chrome.chromeobjects import (
    TAB_IDS,
    WINDOW_IDS,
    ChromeError,
    find_tab,
    find_window,
    focused_window,
    place_of,
)
from kondor.extensions.chrome.sidepanel.panelstate import (
    PanelState,
    load_opening_on_action,
    panel_state,
    save_opening_on_action,
)

NOT_DECLARED = "This extension declares no side panel."
NOTHING_TO_SHOW = "No active side panel for this window."


def window_id_of(tab: QObject) -> int | None:
    if not isinstance(tab, Tab) or tab.isPrivate:
        return None
    try:
        return WINDOW_IDS.id_of(place_of(tab).window)
    except ChromeError:
        return None


def target_window(target: dict[str, Any]) -> QObject:
    if target.get("tabId") is not None:
        return find_tab(int(target["tabId"])).window
    if target.get("windowId") is not None:
        return find_window(int(target["windowId"]))
    window = focused_window()
    if window is None:
        raise ChromeError(NOTHING_TO_SHOW)
    return window


class ChromeSidePanels(QObject):
    revisionChanged = Signal()
    _instance: ClassVar["ChromeSidePanels | None"] = None

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._panels: dict[str, PanelState] = {}
        self._open: dict[int, str] = {}
        self._opening_on_action = load_opening_on_action()
        self._revision = 0

    revision = Property(int, lambda self: self._revision, notify=revisionChanged)

    @classmethod
    def instance(cls) -> "ChromeSidePanels":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def bump(self) -> None:
        self._revision += 1
        self.revisionChanged.emit()

    def register(self, extension_id: str, folder: Path, name: str) -> None:
        self._panels[extension_id] = panel_state(folder, name)
        self.bump()

    def panel_of(self, extension_id: str) -> PanelState:
        panel = self._panels.get(extension_id)
        if panel is None:
            raise ChromeError(NOT_DECLARED)
        return panel

    def set_options(self, extension_id: str, wanted: dict[str, Any]) -> None:
        self.panel_of(extension_id).change(wanted)
        self.bump()

    def options(self, extension_id: str, tab_id: int | None) -> dict[str, Any]:
        options = self.panel_of(extension_id).options_for(tab_id)
        return options if tab_id is None else options | {"tabId": tab_id}

    def opens_on_action(self, extension_id: str) -> bool:
        return extension_id in self._opening_on_action

    def set_opens_on_action(self, extension_id: str, opens: bool) -> None:
        change = self._opening_on_action.add if opens else self._opening_on_action.discard
        change(extension_id)
        save_opening_on_action(self._opening_on_action)

    def open(self, extension_id: str, target: dict[str, Any]) -> None:
        self.panel_of(extension_id)
        self._open[WINDOW_IDS.id_of(target_window(target))] = extension_id
        self.bump()

    def close_in(self, extension_id: str, target: dict[str, Any]) -> None:
        window_id = WINDOW_IDS.id_of(target_window(target))
        if self._open.get(window_id) == extension_id:
            del self._open[window_id]
            self.bump()

    @Slot(QObject, result="QVariantMap")
    def panelFor(self, tab: QObject) -> dict[str, str]:
        extension_id = self._open.get(window_id_of(tab) or -1, "")
        if extension_id not in self._panels or not isinstance(tab, Tab):
            return {}
        options = self._panels[extension_id].options_for(TAB_IDS.id_of(tab))
        if not options["enabled"] or not options["path"]:
            return {}
        url = f"chrome-extension://{extension_id}/{str(options['path']).lstrip('/')}"
        return {"extensionId": extension_id, "title": self._panels[extension_id].name, "url": url}

    @Slot(QObject)
    def close(self, tab: QObject) -> None:
        if self._open.pop(window_id_of(tab) or -1, None) is not None:
            self.bump()

    @Slot(QObject, str, result=bool)
    def toggleFromAction(self, tab: QObject, extension_id: str) -> bool:
        window_id = window_id_of(tab)
        if window_id is None or not self.opens_on_action(extension_id):
            return False
        if self._open.get(window_id) == extension_id:
            del self._open[window_id]
        else:
            self._open[window_id] = extension_id
        self.bump()
        return True
