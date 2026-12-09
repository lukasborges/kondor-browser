from typing import Any

from PySide6.QtCore import QUrl

from kondor.extensions.chrome.bookmarks.bookmarknodes import (
    PERMANENT_IDS,
    ROOT_ID,
    Node,
    Tree,
)
from kondor.extensions.chrome.chromeobjects import ChromeError

NOT_FOUND = "Can't find bookmark for id."
TOO_FEW_ITEMS = "Parameter 'numberOfItems' must be at least 1."


def found(tree: Tree, node_id: Any) -> Node:
    node = tree.find(node_id)
    if node is None:
        raise ChromeError(NOT_FOUND)
    return node


def get(tree: Tree, ids: Any) -> list[dict[str, Any]]:
    wanted = ids if isinstance(ids, list) else [ids]
    return [tree.plain(found(tree, node_id).id) for node_id in wanted]


def get_children(tree: Tree, node_id: Any) -> list[dict[str, Any]]:
    return [tree.plain(kid.id) for kid in tree.children(found(tree, node_id).id)]


def get_sub_tree(tree: Tree, node_id: Any) -> list[dict[str, Any]]:
    return [tree.full(found(tree, node_id).id)]


def get_tree(tree: Tree) -> list[dict[str, Any]]:
    return [tree.full(ROOT_ID)]


def user_nodes(tree: Tree) -> list[Node]:
    return [node for key, node in tree.nodes.items() if key not in PERMANENT_IDS]


def get_recent(tree: Tree, count: Any) -> list[dict[str, Any]]:
    if not isinstance(count, int) or count < 1:
        raise ChromeError(TOO_FEW_ITEMS)
    links = [node for node in user_nodes(tree) if not node.is_folder]
    newest = sorted(links, key=lambda node: (-node.date_added, -int(node.id)))
    return [tree.plain(node.id) for node in newest[:count]]


def normalized_url(url: str) -> str:
    return str(QUrl(url).toString())


def has_words(node: Node, words: list[str]) -> bool:
    text = f"{node.title}\n{node.url}".casefold()
    return all(word in text for word in words)


def matches(node: Node, query: dict[str, Any]) -> bool:
    words = str(query.get("query") or "").casefold().split()
    if words and not has_words(node, words):
        return False
    url, title = query.get("url"), query.get("title")
    if url is not None and (node.is_folder or node.url != normalized_url(str(url))):
        return False
    return title is None or node.title == str(title)


def search(tree: Tree, query: Any) -> list[dict[str, Any]]:
    wanted = query if isinstance(query, dict) else {"query": str(query or "")}
    if not wanted.get("query") and wanted.get("url") is None and wanted.get("title") is None:
        return []
    hits = [node for node in user_nodes(tree) if matches(node, wanted)]
    return [tree.plain(node.id) for node in hits]
