import QtQuick
import QtQuick.Controls
import QtWebEngine
import Kondor

Popup {
    id: root

    required property Tab tab
    required property TabModel tabs
    property url pageUrl: ""
    readonly property int smallestSide: 25
    readonly property int widestPage: 800
    readonly property int tallestPage: 600

    function openWith(url) {
        pageUrl = url
        open()
    }

    function clamped(length, longest) {
        return Math.max(smallestSide, Math.min(Math.ceil(length), longest))
    }

    objectName: "chromeActionPopup"
    popupType: Popup.Item
    padding: 1
    x: parent.width - width
    focus: true
    closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside

    contentItem: Loader {
        active: root.opened
        sourceComponent: WebEngineView {
            implicitWidth: root.clamped(contentsSize.width, root.widestPage)
            implicitHeight: root.clamped(contentsSize.height, root.tallestPage)
            profile: root.tab.profile
            url: root.pageUrl
            onWindowCloseRequested: root.close()
            onNewWindowRequested: function(request) {
                root.tabs.addTabForRequest(root.tab.profile, request, false)
                root.close()
            }
        }
    }
}
