from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from kondor.extensions.chrome.bookmarks import bookmarkreads, bookmarkwrites
from kondor.extensions.chrome.bookmarks.bookmarknodes import Tree
from kondor.extensions.chrome.bookmarks.chromebookmarks import PERMISSION as BOOKMARKS_PERMISSION
from kondor.extensions.chrome.bookmarks.chromebookmarks import ChromeBookmarks
from kondor.extensions.chrome.permissions.chromepermissions import declares

BOOKMARK_PREFIX = "bookmarks."

Handler = Callable[[list[Any]], Any]


def register(extension_id: str, folder: Path) -> None:
    if declares(folder, BOOKMARKS_PERMISSION):
        ChromeBookmarks.instance().register(extension_id)


def allowed(args: list[Any]) -> ChromeBookmarks:
    bookmarks = ChromeBookmarks.instance()
    bookmarks.check(str(args[0]))
    return bookmarks


def argument(args: list[Any], position: int) -> Any:
    return args[position] if len(args) > position else None


def details(args: list[Any], position: int) -> dict[str, Any]:
    value = argument(args, position)
    return value if isinstance(value, dict) else {}


def reading(read: Callable[[Tree, Any], Any]) -> Handler:
    return lambda args: read(allowed(args).tree(), argument(args, 1))


def get_tree(args: list[Any]) -> Any:
    return bookmarkreads.get_tree(allowed(args).tree())


def create(args: list[Any]) -> Any:
    return bookmarkwrites.create(allowed(args), details(args, 1))


def move(args: list[Any]) -> Any:
    return bookmarkwrites.move(allowed(args), argument(args, 1), details(args, 2))


def update(args: list[Any]) -> Any:
    return bookmarkwrites.update(allowed(args), argument(args, 1), details(args, 2))


def remove(args: list[Any]) -> None:
    bookmarkwrites.remove(allowed(args), argument(args, 1), False)


def remove_tree(args: list[Any]) -> None:
    bookmarkwrites.remove(allowed(args), argument(args, 1), True)


BOOKMARK_HANDLERS: Mapping[str, Handler] = {
    "bookmarks.get": reading(bookmarkreads.get),
    "bookmarks.getChildren": reading(bookmarkreads.get_children),
    "bookmarks.getRecent": reading(bookmarkreads.get_recent),
    "bookmarks.getSubTree": reading(bookmarkreads.get_sub_tree),
    "bookmarks.search": reading(bookmarkreads.search),
    "bookmarks.getTree": get_tree,
    "bookmarks.create": create,
    "bookmarks.move": move,
    "bookmarks.update": update,
    "bookmarks.remove": remove,
    "bookmarks.removeTree": remove_tree,
}
