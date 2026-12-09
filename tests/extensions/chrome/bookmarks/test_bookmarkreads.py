import pytest
from PySide6.QtCore import QUrl

from kondor.extensions.chrome.bookmarks.bookmarkcalls import BOOKMARK_HANDLERS
from kondor.extensions.chrome.chromeobjects import ChromeError
from tests.extensions.chrome.bookmarks.bookmarkworld import STRANGER, World, world

pytestmark = pytest.mark.no_qt_log
__all__ = ["world"]


def test_tree_starts_at_root_with_the_bar_and_other_bookmarks(world: World) -> None:
    root = world.call("getTree")[0]
    bar, other = root["children"]
    assert (root["id"], root["title"], root["syncing"]) == ("0", "", False)
    assert "parentId" not in root
    assert (bar["id"], bar["parentId"], bar["index"], bar["folderType"]) == (
        "1",
        "0",
        0,
        "bookmarks-bar",
    )
    assert (other["id"], other["index"], other["folderType"], other["children"]) == (
        "2",
        1,
        "other",
        [],
    )


def test_bar_holds_what_kondor_keeps_in_its_toolbar(world: World) -> None:
    toolbar = world.manager.toolbarFolderId()
    kondor_titles = [entry["title"] for entry in world.manager.folderContents(toolbar)]
    assert [node["title"] for node in world.call("getChildren", "1")] == kondor_titles


def test_ids_follow_kondor_row_ids(world: World) -> None:
    row_id = world.manager.addBookmark(QUrl("https://kde.org/"), "KDE", 0)
    node = world.call("get", str(row_id + 3))[0]
    assert (node["title"], node["url"], node["parentId"]) == ("KDE", "https://kde.org/", "1")


def test_folders_have_no_url_and_links_no_group_date(world: World) -> None:
    folder = world.call("create", {"title": "F"})
    link = world.call("create", {"title": "L", "url": "https://kde.org/"})
    assert "url" not in folder and folder["dateGroupModified"] >= folder["dateAdded"]
    assert "dateGroupModified" not in link and "children" not in link


def test_get_takes_one_id_or_a_list_and_refuses_unknown_ids(world: World) -> None:
    assert [node["id"] for node in world.call("get", ["1", "2"])] == ["1", "2"]
    with pytest.raises(ChromeError, match="Can't find bookmark for id."):
        world.call("get", "999999")


def test_sub_tree_includes_nested_children(world: World) -> None:
    folder = world.call("create", {"parentId": "1", "title": "Outer"})
    world.call("create", {"parentId": folder["id"], "title": "Inner", "url": "https://a.example/"})
    sub_tree = world.call("getSubTree", folder["id"])
    assert [kid["title"] for kid in sub_tree[0]["children"]] == ["Inner"]


def test_search_matches_every_word_in_title_or_url(world: World) -> None:
    world.call("create", {"title": "Plasma desktop", "url": "https://kde.org/plasma"})
    world.call("create", {"title": "Other", "url": "https://gnome.org/"})
    assert [node["title"] for node in world.call("search", "PLASMA kde")] == ["Plasma desktop"]
    assert world.call("search", "") == []


def test_search_by_exact_url_and_title(world: World) -> None:
    world.call("create", {"title": "Plasma", "url": "https://kde.org/plasma"})
    world.call("create", {"title": "Plasma 2", "url": "https://kde.org/plasma"})
    by_url = world.call("search", {"url": "https://kde.org/plasma"})
    by_title = world.call("search", {"title": "Plasma"})
    assert [node["title"] for node in by_url] == ["Plasma", "Plasma 2"]
    assert [node["title"] for node in by_title] == ["Plasma"]


def test_recent_lists_newest_links_first(world: World) -> None:
    first = world.call("create", {"title": "First", "url": "https://a.example/"})
    second = world.call("create", {"title": "Second", "url": "https://b.example/"})
    assert [node["id"] for node in world.call("getRecent", 2)] == [second["id"], first["id"]]
    with pytest.raises(ChromeError):
        world.call("getRecent", 0)


def test_extension_without_the_permission_is_refused(world: World) -> None:
    with pytest.raises(ChromeError, match="'bookmarks' permission"):
        BOOKMARK_HANDLERS["bookmarks.getTree"]([STRANGER])
