import QtQuick
import QtQuick.Controls
import org.kde.kirigami as Kirigami
import Kondor

ToolButton {
    id: root

    required property var browserWindow

    readonly property int connectionCount: RemoteControl.connections.count

    visible: connectionCount > 0
    display: AbstractButton.IconOnly
    focusPolicy: Qt.TabFocus
    icon.name: "automated-tasks"
    icon.color: Kirigami.Theme.neutralTextColor
    checked: popup.opened
    ToolTip.visible: hovered
    ToolTip.text: qsTr("An automation tool is controlling Kondor")
    ToolTip.delay: 600
    Accessible.name: ToolTip.text
    onClicked: popup.opened ? popup.close() : popup.open()
    onVisibleChanged: if (!visible) popup.close()

    RemoteControlPopup {
        id: popup
        browserWindow: root.browserWindow
        x: root.width - width
        y: root.height
    }
}
