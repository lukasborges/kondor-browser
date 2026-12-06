import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import Kondor

ItemDelegate {
    id: row

    required property Tab tab
    required property int index
    required property int tabIndex
    required property TabModel tabModel
    required property var targetWindow
    required property ListView list

    readonly property bool isPinned: tab?.pinned ?? false
    readonly property bool isCurrent: tabIndex === tabModel.currentIndex
    readonly property real controlSize: Kirigami.Units.gridUnit + Kirigami.Units.smallSpacing * 2
    readonly property bool hasKeyboardFocus: list.isFocusRingVisible && index === list.currentIndex

    required property bool isHidden
    readonly property real groupShift: list.groupDrag.shiftOf(tab.group)

    visible: height > 0
    width: ListView.view.width
    height: isPinned || isHidden ? 0 : implicitHeight
    implicitHeight: Kirigami.Units.gridUnit * 2
    leftPadding: Kirigami.Units.smallSpacing * 2 + Kirigami.Units.largeSpacing
    rightPadding: Kirigami.Units.smallSpacing * 2
    topPadding: 0
    bottomPadding: 0
    leftInset: 0
    rightInset: 0
    topInset: 0
    bottomInset: 0
    z: drag.active ? 10 : 0
    down: false
    focusPolicy: Qt.NoFocus
    Accessible.name: info.title
    Accessible.description: info.stateDescription
    transform: Translate { y: drag.shift + row.groupShift }
    onClicked: {
        tabModel.setCurrentIndex(tabIndex)
        list.focusWithPointer()
        list.tabChosen()
    }

    SideBarGroupBracket {
        list: row.list
        index: row.index
        tab: row.tab
    }

    TabInfo {
        id: info
        tab: row.tab
    }

    ToolTip.visible: hovered && info.isAgentTab
    ToolTip.text: info.agentDescription
    ToolTip.delay: Kirigami.Units.toolTipDelay

    contentItem: RowLayout {
        spacing: Kirigami.Units.largeSpacing

        TabIcon {
            tab: row.tab
            Layout.preferredWidth: 16
            Layout.preferredHeight: 16
            Layout.alignment: Qt.AlignHCenter
        }

        AgentTabIcon {
            visible: info.isAgentTab
        }

        Label {
            Layout.fillWidth: true
            text: info.title
            enabled: !info.isSleeping
            color: enabled ? Kirigami.Theme.textColor : Kirigami.Theme.disabledTextColor
            font.weight: row.isCurrent ? Font.DemiBold : Font.Normal
            elide: Text.ElideRight
        }

        TabSoundButton {
            visible: info.hasSoundState
            tab: row.tab
            Layout.preferredWidth: row.controlSize
            Layout.preferredHeight: row.controlSize
        }

        ToolButton {
            enabled: row.isCurrent || row.hovered
            opacity: enabled ? 1 : 0
            Layout.preferredWidth: row.controlSize
            Layout.preferredHeight: row.controlSize
            flat: true
            display: AbstractButton.IconOnly
            icon.name: "window-close-symbolic"
            icon.width: 16
            icon.height: 16
            ToolTip.visible: hovered
            ToolTip.text: qsTr("Close Tab")
            ToolTip.delay: Kirigami.Units.toolTipDelay
            Accessible.name: ToolTip.text
            onClicked: row.targetWindow.closeTabFor(row.tab)
        }
    }

    background: Item {
        SideBarRowBackground {
            anchors.fill: parent
            anchors.leftMargin: Kirigami.Units.smallSpacing
            anchors.rightMargin: Kirigami.Units.smallSpacing
            isCurrent: row.isCurrent
            isHovered: row.hovered
        }
    }

    SideBarFocusRing {
        anchors.fill: row.background
        anchors.leftMargin: Kirigami.Units.smallSpacing
        anchors.rightMargin: Kirigami.Units.smallSpacing
        visible: row.hasKeyboardFocus
        radius: Kirigami.Units.cornerRadius
    }

    TapHandler {
        acceptedButtons: Qt.MiddleButton
        onTapped: row.targetWindow.closeTabFor(row.tab)
    }

    TapHandler {
        acceptedButtons: Qt.RightButton
        onTapped: eventPoint => row.targetWindow.openTabContextMenu(row.tab, eventPoint.scenePosition)
    }

    SideBarRowDrag {
        id: drag
        row: row
        tabModel: row.tabModel
    }
}
