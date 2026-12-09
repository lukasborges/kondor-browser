from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from typing import Any

from PySide6.QtSql import QSqlQuery

from kondor.bookmarks.storage.bookmarkcolumns import flag_at, integer_at, text_at
from kondor.bookmarks.storage.rootfoldernames import display_title
from kondor.core.database import sql

ROOT_ID = "0"
BAR_ID = "1"
OTHER_ID = "2"
PERMANENT_IDS = (ROOT_ID, BAR_ID, OTHER_ID)
ROW_ID_OFFSET = 3
TOOLBAR = "toolbar"
KONDOR_ROOT_ROW = 0
OTHER_TITLE = "Other bookmarks"
ALL_ROWS = (
    "SELECT id, COALESCE(parent_id, 0), title, COALESCE(url, ''), is_folder, created_at,"
    " COALESCE(special, '') FROM bookmarks ORDER BY position, id"
)


@dataclass(frozen=True)
class Node:
    id: str
    title: str
    url: str = ""
    is_folder: bool = True
    date_added: int = 0
    parent_id: str = ""
    index: int = 0
    row_id: int = KONDOR_ROOT_ROW
    folder_type: str = ""


@dataclass(frozen=True)
class Row:
    node: Node
    parent_row: int
    special: str


def chrome_id_of(row_id: int) -> str:
    return str(row_id + ROW_ID_OFFSET)


def read_row(query: QSqlQuery) -> Row:
    row_id, special = integer_at(query, 0), text_at(query, 6)
    title = display_title(special, text_at(query, 2))
    node = Node(chrome_id_of(row_id), title, text_at(query, 3), flag_at(query, 4))
    node = replace(node, date_added=integer_at(query, 5), row_id=row_id)
    return Row(node, integer_at(query, 1), special)


def read_rows() -> list[Row]:
    rows: list[Row] = []
    query = sql.run(ALL_ROWS)
    while query is not None and query.next():
        rows.append(read_row(query))
    return rows


def permanent_nodes(toolbar: Node | None) -> list[Node]:
    added = toolbar.date_added if toolbar else 0
    bar_row = toolbar.row_id if toolbar else -1
    bar_title = toolbar.title if toolbar else display_title(TOOLBAR, "")
    return [
        Node(ROOT_ID, "", date_added=added),
        Node(BAR_ID, bar_title, "", True, added, ROOT_ID, 0, bar_row, "bookmarks-bar"),
        Node(OTHER_ID, OTHER_TITLE, "", True, added, ROOT_ID, 1, KONDOR_ROOT_ROW, "other"),
    ]


@dataclass
class Tree:
    nodes: dict[str, Node] = field(default_factory=dict)
    kids: dict[str, list[str]] = field(default_factory=dict)
    modified: Mapping[str, int] = field(default_factory=dict)

    def add(self, node: Node) -> None:
        index = len(self.kids.setdefault(node.parent_id, []))
        placed = replace(node, index=index) if node.parent_id != "" else node
        self.nodes[node.id] = placed
        self.kids[node.parent_id].append(node.id)

    def find(self, node_id: Any) -> Node | None:
        return self.nodes.get(str(node_id))

    def children(self, node_id: str) -> list[Node]:
        return [self.nodes[kid] for kid in self.kids.get(node_id, [])]

    def plain(self, node_id: str) -> dict[str, Any]:
        node = self.nodes[node_id]
        item: dict[str, Any] = {"id": node.id, "title": node.title, "syncing": False}
        item["dateAdded"] = node.date_added
        if node.parent_id:
            item |= {"parentId": node.parent_id, "index": node.index}
        if node.folder_type:
            item["folderType"] = node.folder_type
        if not node.is_folder:
            return item | {"url": node.url}
        return self.with_group_date(item, node)

    def with_group_date(self, item: dict[str, Any], node: Node) -> dict[str, Any]:
        if node.id == ROOT_ID:
            return item
        return item | {"dateGroupModified": self.modified.get(node.id, node.date_added)}

    def full(self, node_id: str) -> dict[str, Any]:
        item = self.plain(node_id)
        if self.nodes[node_id].is_folder:
            item["children"] = [self.full(kid) for kid in self.kids.get(node_id, [])]
        return item

    def is_inside(self, node_id: str, ancestor_id: str) -> bool:
        while node_id and node_id != ancestor_id:
            node_id = self.nodes[node_id].parent_id
        return node_id == ancestor_id


def rows_by_parent(rows: list[Row]) -> dict[int, list[Row]]:
    grouped: dict[int, list[Row]] = {}
    for row in rows:
        grouped.setdefault(row.parent_row, []).append(row)
    return grouped


def add_subtree(tree: Tree, grouped: dict[int, list[Row]], parent: Node) -> None:
    for row in grouped.get(parent.row_id, []):
        tree.add(replace(row.node, parent_id=parent.id))
        if row.node.is_folder:
            add_subtree(tree, grouped, row.node)


def read_tree(modified: Mapping[str, int]) -> Tree:
    rows = read_rows()
    toolbars = [row for row in rows if row.special == TOOLBAR and row.parent_row == 0]
    tree = Tree(modified=modified)
    for node in permanent_nodes(toolbars[0].node if toolbars else None):
        tree.add(node)
    grouped = rows_by_parent([row for row in rows if row not in toolbars])
    if toolbars:
        add_subtree(tree, grouped, tree.nodes[BAR_ID])
    add_subtree(tree, grouped, tree.nodes[OTHER_ID])
    return tree
