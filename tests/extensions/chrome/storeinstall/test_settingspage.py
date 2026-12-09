from collections.abc import Iterator
from pathlib import Path

import pytest
from PySide6.QtCore import QCoreApplication, QEvent, QMetaObject, QObject, Qt
from PySide6.QtQml import QQmlEngine
from PySide6.QtTest import QTest
from pytestqt.qtbot import QtBot

from kondor.extensions.chrome.installed import installstore
from kondor.extensions.chrome.installed.chromeextensions import ChromeExtensions
from kondor.extensions.chrome.installed.extensionid import id_of_folder
from kondor.extensions.chrome.storeinstall.storeinstall import StoreInstall
from tests.extensions.chrome.installed.extensionfolders import NAME, write_extension
from tests.extensions.extensionsharness import install_sample
from tests.qmlsupport import error_text, load_component

pytestmark = pytest.mark.no_qt_log
PAGE_QML = """import QtQuick
import QtQuick.Controls
import Kondor
ApplicationWindow {
    visible: true
    width: 900; height: 500
    ExtensionsPage { anchors.fill: parent }
}
"""


@pytest.fixture
def installed(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> str:
    monkeypatch.setattr(installstore, "store_root", lambda: tmp_path / "chrome-extensions")
    unpacked = write_extension(tmp_path / "unpacked", permissions=["debugger"])
    extension_id = id_of_folder(unpacked)
    installstore.place_folder(unpacked, extension_id)
    installstore.remember(extension_id, installstore.new_record("store", "1.0"))
    ChromeExtensions.instance().bump()
    return extension_id


@pytest.fixture
def window(qtbot: QtBot, work: str, kondor_engine: QQmlEngine) -> Iterator[QObject]:
    component = load_component(kondor_engine, PAGE_QML)
    created = component.create()
    assert created is not None, error_text(component)
    QQmlEngine.setObjectOwnership(created, QQmlEngine.ObjectOwnership.CppOwnership)
    assert QTest.qWaitForWindowExposed(created)
    yield created
    StoreInstall.instance().cancel()
    created.close()
    created.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)


def chrome_rows(window: QObject) -> list[dict[str, object]]:
    header = window.findChild(QObject, "extensionList").property("headerItem")
    shown = header.property("extensions") if header is not None else []
    return shown.toVariant() if hasattr(shown, "toVariant") else list(shown)


def test_installed_chrome_extension_has_a_row_with_its_status(
    installed: str, window: QObject, qtbot: QtBot
) -> None:
    qtbot.waitUntil(lambda: len(chrome_rows(window)) == 1)
    shown = chrome_rows(window)[0]
    assert shown["name"] == NAME
    assert shown["statusLevel"] == "warning"


def test_kondor_extensions_bring_the_migration_message(
    window: QObject, work: str, qtbot: QtBot
) -> None:
    assert install_sample(work)
    message = window.findChild(QObject, "migrationMessage")
    qtbot.waitUntil(lambda: bool(message.property("visible")))
    assert "1 Kondor extension" in message.property("text")


def test_a_bad_link_is_refused_in_the_dialog(window: QObject, qtbot: QtBot) -> None:
    dialog = window.findChild(QObject, "addFromLinkDialog")
    dialog.open()
    qtbot.waitUntil(lambda: bool(dialog.property("opened")))
    dialog.findChild(QObject, "linkField").setProperty("text", "not a link")
    QMetaObject.invokeMethod(dialog, "submit", Qt.ConnectionType.DirectConnection)
    assert dialog.property("refused") is True
    assert StoreInstall.instance().state == "idle"
