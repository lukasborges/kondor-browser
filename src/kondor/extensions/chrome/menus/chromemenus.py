from typing import Any, ClassVar

from PySide6.QtCore import QObject, Signal, Slot

from kondor.browser.tabs.tab import Tab
from kondor.extensions.chrome.chromeinfo import tab_info
from kondor.extensions.chrome.chromeobjects import ChromeError, place_of
from kondor.extensions.chrome.menus.menuentries import (
    KEY_SEPARATOR,
    TOGGLE_TYPES,
    ExtensionMenu,
    Item,
    click_info,
    entries_of,
    item_key,
)
from kondor.extensions.chrome.menus.menustore import load_menus, save_menus


class ChromeMenus(QObject):
    clicked = Signal(str, list)
    _instance: ClassVar["ChromeMenus | None"] = None

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._menus: dict[str, ExtensionMenu] = load_menus()
        self._running: set[str] = set()
        self._shown: Item = {}

    @classmethod
    def instance(cls) -> "ChromeMenus":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def note_running(self, extension_id: str) -> None:
        self._running.add(extension_id)

    def running_menus(self) -> list[ExtensionMenu]:
        return [menu for key, menu in self._menus.items() if key in self._running]

    def menu_of(self, extension_id: str) -> ExtensionMenu:
        self.note_running(extension_id)
        return self._menus.setdefault(extension_id, ExtensionMenu(extension_id))

    def item_of(self, extension_id: str, item_id: Any) -> Item:
        item = self.menu_of(extension_id).items.get(item_key(item_id))
        if item is None:
            raise ChromeError(f"Cannot find menu item with id {item_id}")
        return item

    def create(self, extension_id: str, item: Item, name: str) -> None:
        menu = self.menu_of(extension_id)
        if item_key(item["id"]) in menu.items:
            raise ChromeError(f"Cannot create item with duplicate id {item['id']}")
        menu.name = name or menu.name
        menu.items[item_key(item["id"])] = dict(item)
        save_menus(self._menus)

    def update(self, extension_id: str, item_id: Any, changes: Item) -> None:
        self.item_of(extension_id, item_id).update(changes)
        save_menus(self._menus)

    def remove(self, extension_id: str, item_id: Any) -> None:
        self.item_of(extension_id, item_id)
        items = self.menu_of(extension_id).items
        doomed = [item_key(item_id), *self.descendants(extension_id, item_id)]
        for key in doomed:
            items.pop(key, None)
        save_menus(self._menus)

    def descendants(self, extension_id: str, item_id: Any) -> list[str]:
        items = self.menu_of(extension_id).items
        children = [key for key, item in items.items() if item.get("parentId") == item_id]
        nested = [
            key for child in children for key in self.descendants(extension_id, items[child]["id"])
        ]
        return children + nested

    def remove_all(self, extension_id: str) -> None:
        self.menu_of(extension_id).items.clear()
        save_menus(self._menus)

    @Slot(QObject, "QVariantMap", result="QVariantList")
    def entriesFor(self, tab: QObject, shown: Item) -> list[Item]:
        if not isinstance(tab, Tab) or tab.isPrivate:
            return []
        self._shown = dict(shown)
        return [entry for menu in self.running_menus() for entry in entries_of(menu, self._shown)]

    @Slot(QObject, str)
    def click(self, tab: QObject, key: str) -> None:
        extension_id, _, item_id = key.partition(KEY_SEPARATOR)
        item = self.menu_of(extension_id).items.get(item_id)
        if item is None or not isinstance(tab, Tab) or tab.isPrivate:
            return
        info = click_info(item, self._shown)
        if item.get("type") in TOGGLE_TYPES:
            item["checked"] = info["checked"]
            save_menus(self._menus)
        self.clicked.emit(extension_id, [info, tab_info(place_of(tab))])
