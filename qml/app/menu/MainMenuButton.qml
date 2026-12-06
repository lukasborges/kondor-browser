import QtQuick
import QtQuick.Controls
import Kondor

ToolButton {
    id: root

    required property var browserWindow
    property bool opensUpward: false
    property bool showsHome: false

    display: AbstractButton.IconOnly
    icon.name: "application-menu"
    ToolTip.visible: hovered
    Accessible.name: ToolTip.text
    ToolTip.text: qsTr("Menu")
    ToolTip.delay: 600
    onClicked: mainMenu.open()
    onVisibleChanged: if (!visible) mainMenu.close()

    MainMenu {
        id: mainMenu
        browserWindow: root.browserWindow
        showsHome: root.showsHome
        y: root.opensUpward ? -height : 0
    }
}
