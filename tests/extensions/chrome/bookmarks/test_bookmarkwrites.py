import pytest
from PySide6.QtCore import QUrl

from kondor.extensions.chrome.chromeobjects import ChromeError
from tests.extensions.chrome.bookmarks.bookmarkworld import EXTENSION, World, world

pytestmark = pytest.mark.no_qt_log
__all__ = ["world"]


def row_of(chrome_id: str) -> int:
    return int(chrome_id) - 3


def test_created_folder_and_link_show_in_kondor(world: World) -> None:
    folder = world.call("create", {"parentId": "1", "title": "Reading"})
    link = world.call(
        "create", {"parentId": folder["id"], "title": "KDE", "url": "https://kde.org/"}
    )
    contents = world.manager.folderContents(row_of(folder["id"]))
    assert [(entry["title"], entry["url"]) for entry in contents] == [("KDE", "https://kde.org/")]
    assert (link["parentId"], link["index"]) == (folder["id"], 0)
    assert [args[0] for args in world.heard("onCreated")] == [folder["id"], link["id"]]


def test_events_reach_only_extensions_with_the_permission(world: World) -> None:
    world.call("create", {"parentId": "1", "title": "Reading"})
    assert {extension_id for extension_id, _, _ in world.events} == {EXTENSION}


def test_link_without_parent_goes_to_the_bar(world: World) -> None:
    link = world.call("create", {"title": "KDE", "url": "https://kde.org/"})
    assert (link["parentId"], link["index"]) == ("1", len(world.bar_ids()) - 1)


def test_folder_in_other_bookmarks_is_a_kondor_root_folder(world: World) -> None:
    folder = world.call("create", {"parentId": "2", "title": "Loose"})
    assert folder["parentId"] == "2"
    assert "Loose" in [entry["title"] for entry in world.manager.folder_list()]


def test_create_at_an_index(world: World) -> None:
    link = world.call(
        "create", {"parentId": "1", "index": 1, "title": "KDE", "url": "https://kde.org/"}
    )
    assert world.bar_ids()[1] == link["id"]
    with pytest.raises(ChromeError, match="Index out of bounds."):
        world.call("create", {"parentId": "1", "index": 999, "title": "X"})


def test_create_refuses_root_and_unsupported_urls(world: World) -> None:
    with pytest.raises(ChromeError, match="Can't modify the root bookmark folders."):
        world.call("create", {"parentId": "0", "title": "X"})
    with pytest.raises(ChromeError, match="Invalid URL."):
        world.call("create", {"title": "X", "url": "javascript:alert(1)"})


def test_update_changes_title_and_url(world: World) -> None:
    link = world.call("create", {"title": "KDE", "url": "https://kde.org/"})
    updated = world.call("update", link["id"], {"title": "Plasma", "url": "https://kde.org/plasma"})
    assert (updated["title"], updated["url"]) == ("Plasma", "https://kde.org/plasma")
    assert world.heard("onChanged") == [[link["id"], {"title": "Plasma", "url": updated["url"]}]]


def test_update_refuses_folder_urls_and_permanent_folders(world: World) -> None:
    folder = world.call("create", {"title": "F"})
    with pytest.raises(ChromeError, match="Can't set URL of a bookmark folder."):
        world.call("update", folder["id"], {"url": "https://kde.org/"})
    with pytest.raises(ChromeError, match="Can't modify the root bookmark folders."):
        world.call("update", "1", {"title": "Mine"})


def test_move_within_a_folder_counts_the_index_before_removal(world: World) -> None:
    first, second, third = world.bar_ids()[:3]
    moved = world.call("move", first, {"index": 2})
    assert world.bar_ids()[:3] == [second, first, third]
    assert moved["index"] == 1
    assert world.heard("onMoved") == [
        [first, {"parentId": "1", "index": 1, "oldParentId": "1", "oldIndex": 0}]
    ]


def test_move_to_another_folder(world: World) -> None:
    folder = world.call("create", {"parentId": "1", "title": "Target"})
    link = world.call("create", {"title": "KDE", "url": "https://kde.org/"})
    moved = world.call("move", link["id"], {"parentId": folder["id"]})
    assert (moved["parentId"], moved["index"]) == (folder["id"], 0)
    assert world.heard("onMoved")[0][1]["oldParentId"] == "1"


def test_move_refuses_permanent_folders_and_cycles(world: World) -> None:
    outer = world.call("create", {"parentId": "1", "title": "Outer"})
    inner = world.call("create", {"parentId": outer["id"], "title": "Inner"})
    with pytest.raises(ChromeError, match="Can't modify the root bookmark folders."):
        world.call("move", "2", {"parentId": "1"})
    with pytest.raises(ChromeError, match="descendant"):
        world.call("move", outer["id"], {"parentId": inner["id"]})


def test_remove_refuses_a_folder_with_children(world: World) -> None:
    folder = world.call("create", {"parentId": "1", "title": "Outer"})
    world.call("create", {"parentId": folder["id"], "title": "In", "url": "https://kde.org/"})
    with pytest.raises(ChromeError, match="Can't remove non-empty folder"):
        world.call("remove", folder["id"])


def test_remove_tree_reports_the_removed_node_with_children(world: World) -> None:
    folder = world.call("create", {"parentId": "1", "title": "Outer"})
    world.call("create", {"parentId": folder["id"], "title": "In", "url": "https://kde.org/"})
    world.call("removeTree", folder["id"])
    [[removed_id, info]] = world.heard("onRemoved")
    assert (removed_id, info["parentId"]) == (folder["id"], "1")
    assert [kid["title"] for kid in info["node"]["children"]] == ["In"]
    assert folder["id"] not in world.bar_ids()


def test_kondor_additions_fire_created(world: World) -> None:
    row_id = world.manager.addBookmark(QUrl("https://kde.org/"), "KDE", 0)
    [[created_id, node]] = world.heard("onCreated")
    assert (created_id, node["title"], node["parentId"]) == (str(row_id + 3), "KDE", "1")


def test_kondor_swap_reports_only_the_dragged_item(world: World) -> None:
    first, second = world.bar_ids()[:2]
    world.manager.move(row_of(second), world.manager.toolbarFolderId(), 0)
    assert [args[0] for args in world.heard("onMoved")] == [second]
