import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import "groupcolors.js" as GroupColors
import Kondor

Item {
    id: header

    required property QtObject group
    required property TabModel tabModel
    required property var targetWindow
    property bool isIconOnly: false

    readonly property string displayName: group.name.length > 0 ? group.name : qsTr("Unnamed group")
    readonly property int tabCount: tabModel.groupRevision >= 0 ? tabModel.tabCountOf(group) : 0
    property real dragShift: 0
    readonly property bool isDragging: dragHandler.active
    readonly property color groupColor: GroupColors.of(group.color, Kirigami.Theme)

    signal dragStarted()
    signal dragShifted(real shift)
    signal dropped(real shift)

    transform: Translate { y: header.dragShift }

    function followDrag(shift) {
        if (!dragHandler.active)
            return
        dragShift = shift
        dragShifted(shift)
    }

    function endDrag() {
        const shift = dragShift
        dragShift = 0
        dropped(shift)
    }

    Accessible.role: Accessible.Button
    Accessible.name: displayName
    Accessible.description: group.collapsed ? qsTr("Collapsed") : ""

    Rectangle {
        anchors.fill: parent
        anchors.leftMargin: header.isIconOnly ? 0 : Kirigami.Units.smallSpacing
        anchors.rightMargin: header.isIconOnly ? 0 : Kirigami.Units.smallSpacing
        radius: Kirigami.Units.cornerRadius
        color: Qt.alpha(header.groupColor, 0.2)
        visible: hover.hovered
    }

    Rectangle {
        visible: !header.isIconOnly && !header.group.collapsed
        width: 3
        radius: 1.5
        y: parent.height / 2
        height: parent.height / 2 + Kirigami.Units.smallSpacing
        color: header.groupColor
    }

    RowLayout {
        anchors.fill: parent
        anchors.leftMargin: header.isIconOnly ? 0 : Kirigami.Units.smallSpacing * 2 + Kirigami.Units.largeSpacing + 3
        anchors.rightMargin: header.isIconOnly ? 0 : Kirigami.Units.smallSpacing * 2
        spacing: Kirigami.Units.largeSpacing + 3

        Item { visible: header.isIconOnly; Layout.fillWidth: true }

        Rectangle {
            Layout.preferredWidth: 10
            Layout.preferredHeight: 10
            radius: 5
            color: header.groupColor
        }

        Label {
            visible: !header.isIconOnly
            Layout.fillWidth: true
            text: header.group.name
            font.weight: Font.DemiBold
            font.pointSize: Kirigami.Theme.smallFont.pointSize
            color: Kirigami.Theme.disabledTextColor
            elide: Text.ElideRight
        }

        Rectangle {
            visible: !header.isIconOnly && header.group.collapsed
            implicitWidth: Math.max(implicitHeight, countLabel.implicitWidth + Kirigami.Units.smallSpacing * 2)
            implicitHeight: countLabel.implicitHeight + 2
            radius: height / 2
            color: Qt.alpha(header.groupColor, 0.25)

            Label {
                id: countLabel
                anchors.centerIn: parent
                text: header.tabCount
                font: Kirigami.Theme.smallFont
            }
        }

        Kirigami.Icon {
            visible: !header.isIconOnly
            source: header.group.collapsed ? "arrow-right" : "arrow-down"
            color: Kirigami.Theme.disabledTextColor
            isMask: true
            Layout.preferredWidth: 16
            Layout.preferredHeight: 16
        }

        Item { visible: header.isIconOnly; Layout.fillWidth: true }
    }

    HoverHandler { id: hover }

    TapHandler {
        acceptedButtons: Qt.LeftButton
        onTapped: header.tabModel.setGroupCollapsed(header.group, !header.group.collapsed)
    }

    TapHandler {
        acceptedButtons: Qt.RightButton
        onTapped: header.targetWindow.openGroupEditor(header.group, header)
    }

    DragHandler {
        id: dragHandler
        target: null
        xAxis.enabled: false
        grabPermissions: PointerHandler.CanTakeOverFromAnything
        onTranslationChanged: header.followDrag(translation.y)
        onActiveChanged: dragHandler.active ? header.dragStarted() : header.endDrag()
    }

    ToolTip.visible: hover.hovered
    ToolTip.text: displayName
    ToolTip.delay: Kirigami.Units.toolTipDelay
}
