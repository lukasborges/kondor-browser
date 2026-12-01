import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import Kondor

GridLayout {
    id: root

    required property TabModel tabModel
    property bool collapsed: false

    readonly property alias searchButton: searchButton

    signal tabSearchRequested
    signal collapseToggleRequested

    columns: collapsed ? 1 : 4
    rowSpacing: 0
    columnSpacing: 0

    SideBarToggleButton {
        collapsed: root.collapsed
        Layout.row: root.collapsed ? 1 : 0
        Layout.column: 0
        Layout.alignment: Qt.AlignHCenter
        onClicked: root.collapseToggleRequested()
    }

    Item {
        visible: !root.collapsed
        Layout.fillWidth: true
        Layout.row: 0
        Layout.column: 1
    }

    Label {
        visible: !root.collapsed
        text: qsTr("%n tab(s)", "", root.tabModel.count)
        color: Kirigami.Theme.disabledTextColor
        font: Kirigami.Theme.smallFont
        Layout.row: 0
        Layout.column: 2
    }

    TabSearchButton {
        id: searchButton
        icon.name: "search"
        Layout.row: 0
        Layout.column: root.collapsed ? 0 : 3
        Layout.alignment: Qt.AlignHCenter
        onClicked: root.tabSearchRequested()
    }
}
