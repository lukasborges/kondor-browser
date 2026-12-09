from dataclasses import dataclass
from typing import Any

from PySide6.QtCore import QUrl

from kondor.bookmarks.bookmarkrow import is_supported_bookmark_url
from kondor.bookmarks.storage.bookmarkfoldertree import sibling_ids
from kondor.extensions.chrome.bookmarks.bookmarknodes import (
    BAR_ID,
    OTHER_ID,
    PERMANENT_IDS,
    ROOT_ID,
    Node,
    Tree,
    chrome_id_of,
)
from kondor.extensions.chrome.bookmarks.bookmarkreads import found
from kondor.extensions.chrome.bookmarks.chromebookmarks import ChromeBookmarks
from kondor.extensions.chrome.chromeobjects import ChromeError

NO_PARENT = "Can't find parent bookmark for id."
NOT_A_FOLDER = "Parameter 'parentId' does not specify a folder."
BAD_INDEX = "Index out of bounds."
INVALID_URL = "Invalid URL."
MODIFY_SPECIAL = "Can't modify the root bookmark folders."
NOT_EMPTY = "Can't remove non-empty folder (use recursive to force)."
FOLDER_URL = "Can't set URL of a bookmark folder."
INTO_ITSELF = "Can't move a folder into itself or its descendant."
NOT_SAVED = "Kondor could not save the bookmark."
NEW_NODE = Node("", "", row_id=-1)


def modifiable(tree: Tree, node_id: Any) -> Node:
    node = found(tree, node_id)
    if node.id in PERMANENT_IDS:
        raise ChromeError(MODIFY_SPECIAL)
    return node


def target_parent(tree: Tree, parent_id: Any, is_link: bool) -> Node:
    parent = tree.find(parent_id)
    if parent is None:
        raise ChromeError(NO_PARENT)
    if parent.id == ROOT_ID:
        raise ChromeError(MODIFY_SPECIAL)
    if not parent.is_folder:
        raise ChromeError(NOT_A_FOLDER)
    return tree.nodes[BAR_ID] if is_link and parent.id == OTHER_ID else parent


def checked_url(url: Any) -> QUrl:
    address = QUrl(str(url))
    if not address.isValid() or not is_supported_bookmark_url(address):
        raise ChromeError(INVALID_URL)
    return address


@dataclass(frozen=True)
class Placement:
    tree: Tree
    parent: Node
    node: Node = NEW_NODE


def chrome_index(placement: Placement, index: Any) -> int:
    count = len(placement.tree.children(placement.parent.id))
    if index is None:
        return count
    if not isinstance(index, int) or isinstance(index, bool) or not 0 <= index <= count:
        raise ChromeError(BAD_INDEX)
    node = placement.node
    return index - 1 if placement.parent.id == node.parent_id and index > node.index else index


def kondor_position(placement: Placement, index: int) -> int:
    node = placement.node
    staying = [kid.row_id for kid in placement.tree.children(placement.parent.id) if kid != node]
    rows = [row for row in sibling_ids(placement.parent.row_id) if row != node.row_id]
    return rows.index(staying[index]) if index < len(staying) else len(rows)


def saved(row_id: int) -> int:
    if row_id <= 0:
        raise ChromeError(NOT_SAVED)
    return row_id


def inserted(bookmarks: ChromeBookmarks, parent: Node, details: dict[str, Any]) -> int:
    title = str(details.get("title") or "")
    if details.get("url") is None:
        return saved(bookmarks.manager.addFolder(title, parent.row_id))
    url = checked_url(details["url"])
    return saved(bookmarks.manager.addBookmark(url, title, parent.row_id))


def place_new(bookmarks: ChromeBookmarks, row_id: int, index: int) -> None:
    tree = bookmarks.tree()
    node = tree.nodes[chrome_id_of(row_id)]
    parent = tree.nodes[node.parent_id]
    position = kondor_position(Placement(tree, parent, node), index)
    bookmarks.manager.move(row_id, parent.row_id, position)


def create(bookmarks: ChromeBookmarks, details: dict[str, Any]) -> dict[str, Any]:
    tree = bookmarks.tree()
    is_link = details.get("url") is not None
    parent = target_parent(tree, details.get("parentId", OTHER_ID), is_link)
    index = chrome_index(Placement(tree, parent), details.get("index"))
    if is_link:
        checked_url(details["url"])
    with bookmarks.held():
        row_id = inserted(bookmarks, parent, details)
        place_new(bookmarks, row_id, index)
    return bookmarks.tree().plain(chrome_id_of(row_id))


def move(bookmarks: ChromeBookmarks, node_id: Any, destination: dict[str, Any]) -> dict[str, Any]:
    tree = bookmarks.tree()
    node = modifiable(tree, node_id)
    parent = target_parent(tree, destination.get("parentId", node.parent_id), not node.is_folder)
    if node.is_folder and tree.is_inside(parent.id, node.id):
        raise ChromeError(INTO_ITSELF)
    placement = Placement(tree, parent, node)
    position = kondor_position(placement, chrome_index(placement, destination.get("index")))
    with bookmarks.held():
        bookmarks.manager.move(node.row_id, parent.row_id, position)
    return bookmarks.tree().plain(node.id)


def update(bookmarks: ChromeBookmarks, node_id: Any, changes: dict[str, Any]) -> dict[str, Any]:
    node = modifiable(bookmarks.tree(), node_id)
    title, url = changes.get("title"), changes.get("url")
    if url is not None and node.is_folder:
        raise ChromeError(FOLDER_URL)
    address = checked_url(url) if url is not None else None
    with bookmarks.held():
        edit(bookmarks, node, (title, address))
    return bookmarks.tree().plain(node.id)


def edit(bookmarks: ChromeBookmarks, node: Node, title_and_url: tuple[Any, QUrl | None]) -> None:
    title, address = title_and_url
    if title is not None:
        bookmarks.manager.rename(node.row_id, str(title))
    if address is not None:
        bookmarks.manager.setUrl(node.row_id, address)


def remove(bookmarks: ChromeBookmarks, node_id: Any, recursive: bool) -> None:
    tree = bookmarks.tree()
    node = modifiable(tree, node_id)
    if not recursive and tree.children(node.id):
        raise ChromeError(NOT_EMPTY)
    with bookmarks.held():
        bookmarks.manager.remove(node.row_id)
