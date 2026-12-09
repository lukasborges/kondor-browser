from collections.abc import Callable, Mapping
from typing import Any

from kondor.extensions.chrome.menus.chromemenus import ChromeMenus

MENU_PREFIX = "contextMenus."


def create(args: list[Any]) -> None:
    ChromeMenus.instance().create(str(args[0]), dict(args[1]), str(args[2]))


def update(args: list[Any]) -> None:
    ChromeMenus.instance().update(str(args[0]), args[1], dict(args[2]))


def remove(args: list[Any]) -> None:
    ChromeMenus.instance().remove(str(args[0]), args[1])


def remove_all(args: list[Any]) -> None:
    ChromeMenus.instance().remove_all(str(args[0]))


MENU_HANDLERS: Mapping[str, Callable[[list[Any]], Any]] = {
    "contextMenus.create": create,
    "contextMenus.update": update,
    "contextMenus.remove": remove,
    "contextMenus.removeAll": remove_all,
}
