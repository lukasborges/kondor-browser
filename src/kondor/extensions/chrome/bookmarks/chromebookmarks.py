from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any, ClassVar

from PySide6.QtCore import QDateTime, QObject

from kondor.bookmarks.bookmarkmanager import BookmarkManager
from kondor.extensions.chrome.apievents.apievents import ChromeApiEvents
from kondor.extensions.chrome.bookmarks.bookmarkchanges import (
    Trees,
    changes_between,
    touched_folders,
)
from kondor.extensions.chrome.bookmarks.bookmarknodes import Tree, chrome_id_of, read_tree
from kondor.extensions.chrome.chromeobjects import ChromeError
from kondor.extensions.chrome.permissions.chromepermissions import ChromePermissions

PERMISSION = "bookmarks"
EVENT_PREFIX = "bookmarks."
NO_PERMISSION = "This extension does not have the 'bookmarks' permission."


class ChromeBookmarks(QObject):
    _instance: ClassVar["ChromeBookmarks | None"] = None

    def __init__(self, manager: BookmarkManager | None = None) -> None:
        super().__init__()
        self.manager = manager or BookmarkManager.instance()
        self._extensions: set[str] = set()
        self._modified: dict[str, int] = {}
        self._hints: set[str] = set()
        self._holds = 0
        self._tree = self.tree()
        self.manager.bookmarksChanged.connect(self.compare)
        self.manager.bookmarkMoved.connect(self.note_moved)

    @classmethod
    def instance(cls) -> "ChromeBookmarks":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def register(self, extension_id: str) -> None:
        self._extensions.add(extension_id)

    def tree(self) -> Tree:
        return read_tree(self._modified)

    def check(self, extension_id: str) -> None:
        if PERMISSION not in ChromePermissions.instance().held(extension_id).permissions:
            raise ChromeError(NO_PERMISSION)

    def listeners(self) -> list[str]:
        holders = ChromePermissions.instance()
        return sorted(
            key for key in self._extensions if PERMISSION in holders.held(key).permissions
        )

    def note_moved(self, row_id: int) -> None:
        self._hints.add(chrome_id_of(int(row_id)))

    @contextmanager
    def held(self) -> Iterator[None]:
        self._holds += 1
        try:
            yield
        finally:
            self._holds -= 1
            self.compare()

    def compare(self) -> None:
        if self._holds:
            return
        new = self.tree()
        changes = changes_between(Trees(self._tree, new), self._hints)
        self._hints.clear()
        self._tree = new
        self.mark_modified(touched_folders(changes))
        for event, args in changes:
            self.tell(event, args)

    def mark_modified(self, folders: set[str]) -> None:
        now = QDateTime.currentMSecsSinceEpoch()
        self._modified.update(dict.fromkeys(folders, now))

    def tell(self, event: str, args: list[Any]) -> None:
        for extension_id in self.listeners():
            ChromeApiEvents.instance().happened.emit(extension_id, EVENT_PREFIX + event, args)
