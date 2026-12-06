import QtQuick
import QtQuick.Controls
import Kondor

ToolButton {
    id: root

    required property TabModel tabs

    display: AbstractButton.IconOnly
    icon.name: "go-next"
    enabled: tabs.currentTab ? tabs.currentTab.canGoForward : false
    ToolTip.visible: hovered
    Accessible.name: ToolTip.text
    ToolTip.text: qsTr("Forward")
    ToolTip.delay: 600
    onClicked: tabs.currentTab.goForward()
}
