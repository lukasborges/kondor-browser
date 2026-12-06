import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import Kondor

Rectangle {
    id: root

    required property TabModel tabModel
    required property var targetWindow
    property bool collapsed: false

    signal tabChosen()

    readonly property int maximumColumns: 4
    readonly property color tileBackdrop: Qt.tint(Kirigami.Theme.backgroundColor, color)

    visible: tabModel.pinnedCount > 0
    implicitWidth: tiles.implicitWidth + Kirigami.Units.smallSpacing * 2
    implicitHeight: tiles.implicitHeight + Kirigami.Units.smallSpacing * 2
    radius: Kirigami.Units.cornerRadius
    color: Qt.alpha(Kirigami.Theme.textColor, 0.07)

    GridLayout {
        id: tiles
        anchors.fill: parent
        anchors.margins: Kirigami.Units.smallSpacing
        columns: root.collapsed ? 1 : Math.max(1, Math.min(root.tabModel.pinnedCount, root.maximumColumns))
        rowSpacing: Kirigami.Units.smallSpacing
        columnSpacing: Kirigami.Units.smallSpacing

        Repeater {
            model: root.tabModel

            delegate: SideBarTabButton {
                visible: tab.pinned
                tabModel: root.tabModel
                targetWindow: root.targetWindow
                backdropColor: root.tileBackdrop
                Layout.fillWidth: !root.collapsed
                Layout.alignment: Qt.AlignHCenter
                onClicked: root.tabChosen()
            }
        }
    }
}
