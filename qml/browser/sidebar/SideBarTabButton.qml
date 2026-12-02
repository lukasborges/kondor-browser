import QtQuick
import QtQuick.Controls
import org.kde.kirigami as Kirigami
import Kondor

ToolButton {
    id: button

    required property Tab tab
    required property int index
    required property TabModel tabModel
    required property var targetWindow
    required property color backdropColor

    readonly property bool isCurrent: index === tabModel.currentIndex

    implicitWidth: Kirigami.Units.gridUnit * 2
    implicitHeight: Kirigami.Units.gridUnit * 2
    padding: 0
    checkable: true
    checked: isCurrent
    focusPolicy: Qt.NoFocus
    Accessible.name: info.iconOnlyName
    Accessible.description: info.stateDescription
    ToolTip.visible: hovered
    ToolTip.text: info.isAgentTab ? info.title + "\n" + info.agentDescription : info.title
    ToolTip.delay: Kirigami.Units.toolTipDelay
    onClicked: tabModel.setCurrentIndex(index)
    onToggled: checked = Qt.binding(() => isCurrent)

    TabInfo {
        id: info
        tab: button.tab
    }

    background: SideBarRowBackground {
        isCurrent: button.isCurrent
        isHovered: button.hovered
    }

    contentItem: Item {
        TabIcon {
            anchors.centerIn: parent
            tab: button.tab
            showsEmblem: true
            emblemBackdrop: Qt.tint(button.backdropColor, button.background.color)
        }
    }

    TapHandler {
        acceptedButtons: Qt.MiddleButton
        onTapped: button.targetWindow.closeTabFor(button.tab)
    }

    TapHandler {
        acceptedButtons: Qt.RightButton
        onTapped: eventPoint => button.targetWindow.openTabContextMenu(button.tab, eventPoint.scenePosition)
    }
}
