// #242 Side bar collapsed, redesign: current strip next to the proposed one.
// Proposed: one 36 px cell grid, current tab with a tinted background, hover with a highlight outline, pinned tabs in a well, the group color as a bracket
// on the outer edge, emblems inside the icon, search and expand at the bottom.
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import org.kde.kirigami as Kirigami

Rectangle {
    id: root
    width: 760
    height: 600
    Kirigami.Theme.colorSet: Kirigami.Theme.Window
    Kirigami.Theme.inherit: false
    color: Kirigami.Theme.backgroundColor

    readonly property real cell: Kirigami.Units.gridUnit * 2
    readonly property real proposedWidth: cell + Kirigami.Units.smallSpacing * 2

    readonly property var pinned: [
        { title: "Mail", icon: "internet-mail" },
        { title: "KDE Community", icon: "kde" }
    ]
    readonly property var tabs: [
        { title: "Plasma 6", icon: "plasma", group: "#3daee9", groupStart: true },
        { title: "Kirigami documentation", icon: "text-html", group: "#3daee9", current: true },
        { title: "Breeze icons", icon: "preferences-desktop-icons", group: "#3daee9", groupEnd: true },
        { title: "Music", icon: "elisa", sound: true },
        { title: "Dolphin file manager", icon: "system-file-manager", hovered: true },
        { title: "Konsole", icon: "utilities-terminal", loading: true },
        { title: "Kate text editor", icon: "kate", sleeping: true },
        { title: "Okular", icon: "okular" }
    ]

    component Caption: Label {
        font.bold: true
        Layout.alignment: Qt.AlignHCenter
    }

    component Page: Rectangle {
        Kirigami.Theme.colorSet: Kirigami.Theme.View
        Kirigami.Theme.inherit: false
        color: Kirigami.Theme.backgroundColor
        Layout.fillWidth: true
        Layout.fillHeight: true
        Column {
            x: Kirigami.Units.largeSpacing * 2
            y: Kirigami.Units.largeSpacing * 2
            spacing: Kirigami.Units.largeSpacing
            Kirigami.Heading { text: "Kirigami"; level: 2 }
            Repeater {
                model: 6
                Rectangle {
                    width: 180 - (index % 3) * 30
                    height: 8
                    radius: 4
                    color: Kirigami.Theme.disabledTextColor
                    opacity: 0.3
                }
            }
        }
    }

    // ---------- Current ----------
    component CurrentStrip: Rectangle {
        implicitWidth: Kirigami.Units.gridUnit * 2 + Kirigami.Units.smallSpacing * 4
        color: Kirigami.Theme.backgroundColor
        ColumnLayout {
            anchors.fill: parent
            spacing: 0
            Flow {
                Layout.fillWidth: true
                Layout.margins: Kirigami.Units.smallSpacing
                spacing: 2
                Repeater {
                    model: root.pinned
                    ToolButton { icon.name: modelData.icon; icon.width: 16; icon.height: 16; display: AbstractButton.IconOnly }
                }
            }
            Kirigami.Separator { Layout.fillWidth: true }
            Column {
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.margins: Kirigami.Units.smallSpacing
                spacing: 2
                Repeater {
                    model: root.tabs
                    Item {
                        width: parent.width
                        height: tb.height
                        Rectangle {
                            visible: !!modelData.group
                            x: 0; width: 3; radius: 1.5
                            anchors { top: parent.top; bottom: parent.bottom; margins: Kirigami.Units.smallSpacing }
                            color: modelData.group || "transparent"
                        }
                        ToolButton {
                            id: tb
                            anchors.horizontalCenter: parent.horizontalCenter
                            checkable: true
                            checked: !!modelData.current
                            icon.name: modelData.loading ? "" : modelData.icon
                            icon.width: 16; icon.height: 16
                            display: AbstractButton.IconOnly
                            opacity: modelData.sleeping ? 0.5 : 1
                            BusyIndicator { anchors.centerIn: parent; width: 16; height: 16; running: !!modelData.loading; visible: running }
                            Kirigami.Icon {
                                visible: !!modelData.sound
                                width: 10; height: 10
                                x: parent.width / 2 + 5; y: parent.height / 2 + 5
                                source: "audio-volume-high-symbolic"
                            }
                        }
                    }
                }
                ItemDelegate {
                    width: parent.width
                    display: AbstractButton.IconOnly
                    icon.name: "tab-new"
                }
            }
            Kirigami.Separator { Layout.fillWidth: true }
            ColumnLayout {
                Layout.margins: Kirigami.Units.smallSpacing
                Layout.alignment: Qt.AlignHCenter
                spacing: 0
                ToolButton { icon.name: "sidebar-expand-left"; display: AbstractButton.IconOnly }
                ToolButton { icon.name: "go-down-search"; icon.width: 16; icon.height: 16; display: AbstractButton.IconOnly }
            }
        }
    }

    // ---------- Proposed ----------
    component Cell: Item {
        id: c
        property string iconName
        property bool isCurrent: false
        property bool isHovered: false
        property bool isLoading: false
        property bool isSleeping: false
        property bool hasSound: false
        property bool symbolic: false

        width: root.cell
        height: root.cell

        Rectangle {
            anchors.fill: parent
            radius: Kirigami.Units.cornerRadius
            color: c.isCurrent
                ? Qt.alpha(Kirigami.Theme.highlightColor, 0.22)
                : c.isHovered ? Qt.alpha(Kirigami.Theme.highlightColor, 0.10) : "transparent"
            border.width: c.isHovered ? 1 : 0
            border.color: Kirigami.Theme.highlightColor
        }


        Kirigami.Icon {
            anchors.centerIn: parent
            width: 16; height: 16
            visible: !c.isLoading
            source: c.iconName
            opacity: c.isSleeping ? 0.45 : 1
        }

        Item {
            anchors.centerIn: parent
            width: 22; height: 22
            visible: c.isLoading
            Kirigami.Icon { anchors.centerIn: parent; width: 16; height: 16; source: c.iconName; opacity: 0.6 }
            Canvas {
                anchors.fill: parent
                onPaint: {
                    const ctx = getContext("2d")
                    ctx.lineWidth = 2
                    ctx.strokeStyle = Kirigami.Theme.highlightColor
                    ctx.beginPath()
                    ctx.arc(11, 11, 10, -Math.PI / 2, Math.PI * 0.7)
                    ctx.stroke()
                }
            }
        }

        Rectangle {
            visible: c.hasSound
            x: parent.width / 2 + 2
            y: parent.height / 2 + 2
            width: 12; height: 12; radius: 6
            color: Kirigami.Theme.backgroundColor
            border.width: 1
            border.color: Kirigami.Theme.disabledTextColor
            Kirigami.Icon { anchors.centerIn: parent; width: 8; height: 8; source: "audio-volume-high-symbolic" }
        }
    }

    component ProposedStrip: Rectangle {
        implicitWidth: root.proposedWidth
        color: Kirigami.Theme.backgroundColor
        readonly property real pad: Kirigami.Units.smallSpacing

        ColumnLayout {
            anchors.fill: parent
            anchors.topMargin: parent.pad
            spacing: Kirigami.Units.smallSpacing

            Rectangle {
                Layout.alignment: Qt.AlignHCenter
                implicitWidth: root.cell
                implicitHeight: pinnedCol.height + 4
                radius: Kirigami.Units.cornerRadius
                color: Qt.alpha(Kirigami.Theme.textColor, 0.07)
                Column {
                    id: pinnedCol
                    anchors.centerIn: parent
                    spacing: 0
                    Repeater {
                        model: root.pinned
                        Cell { iconName: modelData.icon }
                    }
                }
            }

            Column {
                Layout.fillWidth: true
                Layout.fillHeight: true
                spacing: 0
                Repeater {
                    model: root.tabs
                    Item {
                        width: parent.width
                        height: root.cell + 2
                        Rectangle {
                            visible: !!modelData.group
                            x: 1
                            width: 3
                            y: modelData.groupStart ? 4 : 0
                            height: parent.height - (modelData.groupStart ? 4 : 0) - (modelData.groupEnd ? 6 : 0)
                            radius: 1.5
                            color: modelData.group || "transparent"
                        }
                        Cell {
                            y: 1
                            anchors.horizontalCenter: parent.horizontalCenter
                            iconName: modelData.icon
                            isCurrent: !!modelData.current
                            isHovered: !!modelData.hovered
                            isLoading: !!modelData.loading
                            isSleeping: !!modelData.sleeping
                            hasSound: !!modelData.sound
                        }
                    }
                }
                Cell { anchors.horizontalCenter: parent.horizontalCenter; iconName: "list-add" }
            }

            Kirigami.Separator { Layout.fillWidth: true }
            Cell { Layout.alignment: Qt.AlignHCenter; iconName: "search" }
            Cell { Layout.alignment: Qt.AlignHCenter; Layout.bottomMargin: Kirigami.Units.smallSpacing; iconName: "sidebar-expand-left" }
        }

        ToolTip {
            popupType: Popup.Item
            visible: true
            x: parent.width + 2
            y: parent.pad + root.cell * 2 + 4 + Kirigami.Units.smallSpacing + 4 * (root.cell + 2) + 1
            text: "Dolphin file manager\nkde.org/dolphin"
        }
    }

    RowLayout {
        anchors.fill: parent
        anchors.margins: Kirigami.Units.largeSpacing
        spacing: Kirigami.Units.largeSpacing * 2

        ColumnLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            Caption { text: "Atual" }
            Rectangle {
                Layout.fillWidth: true
                Layout.fillHeight: true
                color: "transparent"
                border.color: Kirigami.Theme.disabledTextColor
                RowLayout {
                    anchors.fill: parent
                    anchors.margins: 1
                    spacing: 0
                    CurrentStrip { Layout.fillHeight: true }
                    Page {}
                }
            }
        }

        ColumnLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            Caption { text: "Proposta" }
            Rectangle {
                Layout.fillWidth: true
                Layout.fillHeight: true
                color: "transparent"
                border.color: Kirigami.Theme.disabledTextColor
                RowLayout {
                    anchors.fill: parent
                    anchors.margins: 1
                    spacing: 0
                    ProposedStrip { Layout.fillHeight: true; z: 1 }
                    Kirigami.Separator { Layout.fillHeight: true }
                    Page {}
                }
            }
        }
    }
}
