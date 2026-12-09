import json
from collections.abc import Iterator
from pathlib import Path

import pytest
from PySide6.QtCore import Qt
from PySide6.QtGui import QAccessible, QImage
from PySide6.QtQml import QQmlEngine
from PySide6.QtQuick import QQuickItem
from pytestqt.qtbot import QtBot

from kondor.extensions.chrome.action.chromeactions import ChromeActions
from kondor.extensions.extensionmanager import ExtensionManager
from tests.extensions.panel.panelitems import click_center_of
from tests.extensions.panel.toolbarharness import ToolBar, icon_size_of

pytestmark = pytest.mark.no_qt_log
CHROME_ID = "abcdefghijklmnopabcdefghijklmnop"
CHROME_NAME = "Chrome Sample"
EXTENSION_ICON = 16
BIG_ICON = 128
BUTTON = "chromeActionButton"


@pytest.fixture(scope="module", autouse=True)
def accessibility() -> None:
    QAccessible.setActive(True)


def chrome_extension(folder: Path) -> Path:
    folder.mkdir()
    image = QImage(BIG_ICON, BIG_ICON, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.red)
    image.save(str(folder / "icon.png"))
    action = {"default_title": CHROME_NAME, "default_icon": {"128": "icon.png"}}
    manifest = {"manifest_version": 3, "name": CHROME_NAME, "version": "1", "action": action}
    (folder / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return folder


@pytest.fixture
def toolbar(qtbot: QtBot, work: str, kondor_engine: QQmlEngine) -> Iterator[ToolBar]:
    folder = chrome_extension(Path(work) / "chrome-sample")
    ChromeActions.instance().register(CHROME_ID, folder, CHROME_NAME)
    tool_bar = ToolBar(qtbot, kondor_engine, work)
    tool_bar.show()
    yield tool_bar
    tool_bar.close()
    ExtensionManager.instance().setPinned(CHROME_ID, False)
    ChromeActions.instance().forget(CHROME_ID)


def visible_items(root: QQuickItem) -> list[QQuickItem]:
    children = root.childItems()
    for child in children:
        QQmlEngine.setObjectOwnership(child, QQmlEngine.ObjectOwnership.CppOwnership)
    children = [child for child in children if child.isVisible()]
    return children + [found for child in children for found in visible_items(child)]


def chrome_button(toolbar: ToolBar) -> QQuickItem | None:
    named = [item for item in visible_items(toolbar.content) if item.objectName() == BUTTON]
    return named[0] if named else None


def test_unpinned_chrome_extension_has_no_toolbar_button(toolbar: ToolBar) -> None:
    assert toolbar.named("extensionsButton").isVisible()
    assert chrome_button(toolbar) is None


def test_a_pinned_extension_icon_is_smaller_than_the_toolbar_icons(toolbar: ToolBar) -> None:
    ExtensionManager.instance().setPinned(CHROME_ID, True)
    toolbar.qtbot.waitUntil(lambda: chrome_button(toolbar) is not None)
    button = chrome_button(toolbar)
    toolbar.qtbot.waitUntil(lambda: not icon_size_of(button).isEmpty())
    size = icon_size_of(button)
    assert (size.width(), size.height()) == (EXTENSION_ICON, EXTENSION_ICON)


def test_unpinning_removes_the_chrome_button(toolbar: ToolBar) -> None:
    ExtensionManager.instance().setPinned(CHROME_ID, True)
    toolbar.qtbot.waitUntil(lambda: chrome_button(toolbar) is not None)
    ExtensionManager.instance().setPinned(CHROME_ID, False)
    toolbar.qtbot.waitUntil(lambda: chrome_button(toolbar) is None)


def test_panel_lists_the_chrome_extension(toolbar: ToolBar) -> None:
    click_center_of(toolbar.named("extensionsButton"))
    rows = toolbar.named("panelExtensionList")
    toolbar.qtbot.waitUntil(lambda: rows.property("count") >= 1 + 1)
    names = [entry["name"] for entry in rows.property("model")]
    assert CHROME_NAME in names
