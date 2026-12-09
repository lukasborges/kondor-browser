import QtQuick
import QtWebEngine
import Kondor

QtObject {
    id: root

    required property Tab tab
    required property WebEngineView webView

    function publishTargetId() {
        root.tab.devTools.setTargetId(root.webView.devToolsId)
    }

    Component.onCompleted: publishTargetId()

    property Connections loading: Connections {
        target: root.webView
        function onLoadingChanged() { root.publishTargetId() }
    }
}
