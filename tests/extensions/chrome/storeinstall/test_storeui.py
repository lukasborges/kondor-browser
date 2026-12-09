import json
from collections.abc import Iterator
from pathlib import Path

import pytest
from PySide6.QtCore import QCoreApplication, QEvent, QObject, QUrl
from PySide6.QtQml import QQmlEngine
from PySide6.QtQuick import QQuickItem, QQuickWindow
from PySide6.QtTest import QTest
from pytestqt.qtbot import QtBot

from kondor.browser.tabs.tabmodel import TabModel
from kondor.extensions.chrome.storeinstall.storeinstall import StoreInstall
from tests.extensions.chrome.store.crxbuilder import crx3, zip_of
from tests.qmlsupport import error_text, load_component

pytestmark = pytest.mark.no_qt_log
STORE_PAGE = "https://chromewebstore.google.com/detail/sample/abcdefghijklmnopabcdefghijklmnop"
WINDOW_QML = """import QtQuick
import QtQuick.Controls
import Kondor
ApplicationWindow {
    visible: true
    width: 700; height: 500
    Column {
        width: parent.width
        ChromeStoreBar { tab: theTabs.currentTab; width: parent.width }
    }
    ChromeInstallDialog {}
}
"""


@pytest.fixture
def window(qtbot: QtBot, work: str, kondor_engine: QQmlEngine) -> Iterator[QQuickWindow]:
    tabs = TabModel()
    tabs.addTab(False, QUrl(STORE_PAGE))
    kondor_engine.rootContext().setContextProperty("theTabs", tabs)
    component = load_component(kondor_engine, WINDOW_QML)
    created = component.create()
    assert created is not None, error_text(component)
    QQmlEngine.setObjectOwnership(created, QQmlEngine.ObjectOwnership.CppOwnership)
    assert QTest.qWaitForWindowExposed(created)
    created.requestActivate()
    assert QTest.qWaitForWindowActive(created)
    yield created
    StoreInstall.instance().cancel()
    created.close()
    created.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)


def named(window: QQuickWindow, name: str) -> QQuickItem:
    found = window.findChild(QQuickItem, name)
    assert found is not None, name
    return found


def test_store_detail_page_shows_the_add_bar(window: QQuickWindow) -> None:
    assert named(window, "chromeStoreBar").isVisible()


def test_a_checked_extension_opens_the_add_dialog(
    window: QQuickWindow, qtbot: QtBot, tmp_path: Path
) -> None:
    manifest = {"manifest_version": 3, "name": "Sample", "version": "1"}
    path = tmp_path / "sample.crx"
    path.write_bytes(crx3([b"key bytes"], zip_of({"manifest.json": json.dumps(manifest).encode()})))
    StoreInstall.instance().startFromFile(str(path))
    dialog = window.findChild(QObject, "chromeInstallDialog")
    assert dialog is not None
    qtbot.waitUntil(lambda: bool(dialog.property("opened")))
    assert dialog.property("title") == "Add Chrome Extension"
