from pathlib import Path
from typing import ClassVar

from PySide6.QtCore import Property, QObject, Signal, Slot

from kondor.browser.tabs.tab import Tab
from kondor.extensions.chrome.action.actionstate import (
    Change,
    ExtensionAction,
    Values,
    declared_action,
    default_values,
    shown,
)
from kondor.extensions.chrome.chromeinfo import tab_info
from kondor.extensions.chrome.chromeobjects import TAB_IDS, ChromeError, place_of


class ChromeActions(QObject):
    revisionChanged = Signal()
    clicked = Signal(str, list)
    _instance: ClassVar["ChromeActions | None"] = None

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._actions: dict[str, ExtensionAction] = {}
        self._revision = 0

    revision = Property(int, lambda self: self._revision, notify=revisionChanged)

    @classmethod
    def instance(cls) -> "ChromeActions":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def bump(self) -> None:
        self._revision += 1
        self.revisionChanged.emit()

    def register(self, extension_id: str, folder: Path, name: str) -> None:
        found = declared_action(folder)
        if found is None:
            return
        defaults = default_values(found, folder, name)
        self._actions[extension_id] = ExtensionAction(extension_id, folder, defaults)
        self.bump()

    def forget(self, extension_id: str) -> None:
        if self._actions.pop(extension_id, None) is not None:
            self.bump()

    def action_of(self, extension_id: str) -> ExtensionAction:
        action = self._actions.get(extension_id)
        if action is None:
            raise ChromeError("This extension declares no action in its manifest.")
        return action

    def change(self, extension_id: str, change: Change) -> None:
        self.action_of(extension_id).apply(change)
        self.bump()

    @Slot(QObject, result="QVariantList")
    def actionsFor(self, tab: QObject) -> list[Values]:
        if not isinstance(tab, Tab) or tab.isPrivate:
            return []
        tab_id = TAB_IDS.id_of(tab)
        return [shown(action, tab_id) for action in self._actions.values()]

    @Slot(QObject, str)
    def click(self, tab: QObject, extension_id: str) -> None:
        if isinstance(tab, Tab) and not tab.isPrivate and extension_id in self._actions:
            self.clicked.emit(extension_id, [tab_info(place_of(tab))])
