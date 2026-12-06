import QtQuick
import QtQuick.Controls
import Kondor

ToolButton {
    id: root

    required property TabModel tabs

    display: AbstractButton.IconOnly
    icon.name: "go-previous"
    enabled: tabs.currentTab ? tabs.currentTab.canGoBack : false
    ToolTip.visible: hovered
    Accessible.name: ToolTip.text
    ToolTip.text: qsTr("Back")
    ToolTip.delay: 600
    onClicked: tabs.currentTab.goBack()
}
