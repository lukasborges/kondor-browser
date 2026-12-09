from collections.abc import Collection
from dataclasses import dataclass
from typing import Any

from kondor.extensions.chrome.bookmarks.bookmarknodes import Node, Tree

Change = tuple[str, list[Any]]


@dataclass(frozen=True)
class Trees:
    old: Tree
    new: Tree


def removed(trees: Trees) -> list[Change]:
    gone = [node for key, node in trees.old.nodes.items() if key not in trees.new.nodes]
    tops = [node for node in gone if node.parent_id in trees.new.nodes]
    return [("onRemoved", [node.id, removal_of(trees.old, node)]) for node in tops]


def removal_of(tree: Tree, node: Node) -> dict[str, Any]:
    return {"parentId": node.parent_id, "index": node.index, "node": tree.full(node.id)}


def created(trees: Trees) -> list[Change]:
    fresh = [key for key in trees.new.nodes if key not in trees.old.nodes]
    return [("onCreated", [key, trees.new.plain(key)]) for key in fresh]


def edit_of(node: Node) -> dict[str, Any]:
    return {"title": node.title} if node.is_folder else {"title": node.title, "url": node.url}


def changed(trees: Trees) -> list[Change]:
    pairs = kept_pairs(trees)
    edited = [new for old, new in pairs if (old.title, old.url) != (new.title, new.url)]
    return [("onChanged", [node.id, edit_of(node)]) for node in edited]


def kept_pairs(trees: Trees) -> list[tuple[Node, Node]]:
    common = [key for key in trees.new.nodes if key in trees.old.nodes]
    return [(trees.old.nodes[key], trees.new.nodes[key]) for key in common]


def move_of(old: Node, new: Node) -> dict[str, Any]:
    place = {"parentId": new.parent_id, "index": new.index}
    return place | {"oldParentId": old.parent_id, "oldIndex": old.index}


def was_moved(pair: tuple[Node, Node], hints: Collection[str]) -> bool:
    old, new = pair
    if old.parent_id != new.parent_id:
        return True
    return new.id in hints and old.index != new.index


def moved(trees: Trees, hints: Collection[str]) -> list[Change]:
    pairs = [pair for pair in kept_pairs(trees) if was_moved(pair, hints)]
    return [("onMoved", [new.id, move_of(old, new)]) for old, new in pairs]


def changes_between(trees: Trees, hints: Collection[str]) -> list[Change]:
    return removed(trees) + created(trees) + changed(trees) + moved(trees, hints)


def touched_folders(changes: list[Change]) -> set[str]:
    folders: set[str] = set()
    for _, args in changes:
        details = args[1]
        folders |= {str(details[key]) for key in ("parentId", "oldParentId") if key in details}
    return folders
