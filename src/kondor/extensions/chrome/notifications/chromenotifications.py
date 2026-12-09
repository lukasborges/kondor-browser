import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, ClassVar

from PySide6.QtCore import QObject, Signal

from kondor.extensions.chrome.notifications.desktopnotifications import DesktopNotifications
from kondor.extensions.chrome.notifications.notificationcontent import (
    BUTTON_ACTION,
    CLICK_ACTION,
    content_of,
)

CLOSED_BY_PERSON = 2
KEY_SEPARATOR = "\n"


@dataclass
class Shown:
    options: dict[str, Any]
    desktop_id: int = 0
    cleared: bool = False


def key_of(extension_id: str, notification_id: str) -> str:
    return f"{extension_id}{KEY_SEPARATOR}{notification_id}"


class ChromeNotifications(QObject):
    happened = Signal(str, str, list)
    _instance: ClassVar["ChromeNotifications | None"] = None

    def __init__(self, desktop: DesktopNotifications | None = None) -> None:
        super().__init__()
        self._desktop = desktop or DesktopNotifications(self)
        self._folders: dict[str, Path] = {}
        self._shown: dict[str, Shown] = {}
        self._desktop.shown.connect(self.note_shown)
        self._desktop.actionInvoked.connect(self.report_action)
        self._desktop.closed.connect(self.report_closed)

    @classmethod
    def instance(cls) -> "ChromeNotifications":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def register(self, extension_id: str, folder: Path) -> None:
        self._folders[extension_id] = folder

    def show(self, extension_id: str, notification_id: str, options: dict[str, Any]) -> str:
        notification_id = notification_id or str(uuid.uuid4())
        key = key_of(extension_id, notification_id)
        replaces = self._shown[key].desktop_id if key in self._shown else 0
        self._shown[key] = Shown(options, replaces)
        self._desktop.show(key, content_of(options, self._folders.get(extension_id)), replaces)
        return notification_id

    def update(self, extension_id: str, notification_id: str, options: dict[str, Any]) -> bool:
        shown = self._shown.get(key_of(extension_id, notification_id))
        if shown is None:
            return False
        self.show(extension_id, notification_id, shown.options | options)
        return True

    def clear(self, extension_id: str, notification_id: str) -> bool:
        shown = self._shown.get(key_of(extension_id, notification_id))
        if shown is None:
            return False
        shown.cleared = True
        if shown.desktop_id:
            self._desktop.close(shown.desktop_id)
        return True

    def ids_of(self, extension_id: str) -> list[str]:
        prefix = key_of(extension_id, "")
        return [key[len(prefix) :] for key in self._shown if key.startswith(prefix)]

    def note_shown(self, key: str, desktop_id: int) -> None:
        shown = self._shown.get(key)
        if shown is None:
            return
        shown.desktop_id = desktop_id
        if shown.cleared:
            self._desktop.close(desktop_id)

    def key_shown_as(self, desktop_id: int) -> str | None:
        keys = [key for key, shown in self._shown.items() if shown.desktop_id == desktop_id]
        return keys[0] if keys else None

    def tell(self, key: str, event: str, more: list[Any]) -> None:
        extension_id, notification_id = key.split(KEY_SEPARATOR, 1)
        self.happened.emit(extension_id, event, [notification_id, *more])

    def report_action(self, desktop_id: int, action: str) -> None:
        key = self.key_shown_as(desktop_id)
        if key is None:
            return
        if action == CLICK_ACTION:
            self.tell(key, "onClicked", [])
        elif action.startswith(BUTTON_ACTION):
            self.tell(key, "onButtonClicked", [int(action[len(BUTTON_ACTION) :])])

    def report_closed(self, desktop_id: int, reason: int) -> None:
        key = self.key_shown_as(desktop_id)
        if key is not None:
            del self._shown[key]
            self.tell(key, "onClosed", [reason == CLOSED_BY_PERSON])
