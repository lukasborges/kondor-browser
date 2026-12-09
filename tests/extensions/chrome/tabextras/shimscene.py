import json
from collections.abc import Iterator
from pathlib import Path

from PySide6.QtCore import Q_ARG, QMetaObject, QObject, Qt, QUrl
from PySide6.QtQml import QQmlComponent, QQmlEngine
from PySide6.QtQuick import QQuickWindow
from pytestqt.qtbot import QtBot

from kondor.browser.profile.profilemanager import ProfileManager
from tests.qmlsupport import error_text, load_component, release

CHROME_FOLDER = Path(__file__).parents[4] / "src/kondor/extensions/chrome"
PAGE = "data:text/html,<title>ready</title>"
SCENE_QML = """
import QtQuick
import QtWebEngine

Item {
    id: scene
    width: 400; height: 300
    property var results: []
    function run(source) {
        view.runJavaScript(source, function(result) {
            scene.results = scene.results.concat([result])
        })
    }
    WebEngineView {
        id: view
        objectName: "view"
        anchors.fill: parent
        profile: testProfile
    }
}
"""


class Scene:
    def __init__(self, engine: QQmlEngine, qtbot: QtBot) -> None:
        engine.rootContext().setContextProperty(
            "testProfile", ProfileManager.instance().defaultProfile()
        )
        self.component: QQmlComponent = load_component(engine, SCENE_QML)
        self.root = self.component.create()
        assert self.root is not None, error_text(self.component)
        self.window = QQuickWindow()
        self.root.setParentItem(self.window.contentItem())
        self.qtbot = qtbot

    def results(self) -> list[object]:
        return list(self.root.property("results").toVariant())

    def run(self, source: str) -> object:
        count = len(self.results())
        QMetaObject.invokeMethod(
            self.root, "run", Qt.ConnectionType.DirectConnection, Q_ARG("QVariant", source)
        )
        self.qtbot.waitUntil(lambda: len(self.results()) > count, timeout=15000)
        return self.results()[-1]

    def sent(self, call: str) -> object:
        self.run(f"window.calls = []; {call}; 0")
        return json.loads(str(self.run("JSON.stringify(window.calls)")))

    def release(self) -> None:
        self.window.close()
        release(self.root)
        release(self.window, self.component)


def opened_scene(engine: QQmlEngine, qtbot: QtBot, source: str) -> Iterator[Scene]:
    created = Scene(engine, qtbot)
    view = created.root.findChild(QObject, "view")
    assert view is not None
    view.setProperty("url", QUrl(PAGE))
    qtbot.waitUntil(lambda: view.property("title") == "ready", timeout=30000)
    created.run(source)
    yield created
    created.release()
