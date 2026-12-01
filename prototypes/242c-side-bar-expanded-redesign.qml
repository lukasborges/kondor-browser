// #212 Side bar expanded, redesign: current list next to the proposed one, same visual language as
// 242b. Current tab with a tinted background (the favicon stays legible), all
// favicons on one column, the group color as a bracket on the outer edge, pinned tabs as tiles in
// a well, New Tab aligned with the tabs, search and collapse in the footer.
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import org.kde.kirigami as Kirigami

Rectangle {
    id: root
    width: 860
    height: 600
    Kirigami.Theme.colorSet: Kirigami.Theme.Window
    Kirigami.Theme.inherit: false
    color: Kirigami.Theme.backgroundColor

    readonly property real sideWidth: Kirigami.Units.gridUnit * 14
    readonly property real rowHeight: Kirigami.Units.gridUnit * 2
    readonly property real gutter: Kirigami.Units.smallSpacing * 2
    readonly property string blue: "#3daee9"
    readonly property string green: "#27ae60"

    readonly property var pinned: [
        { title: "Mail", icon: "internet-mail" },
        { title: "KDE Community", icon: "kde" },
        { title: "Calendar", icon: "view-calendar" }
    ]
    readonly property var rows: [
        { header: true, title: "Work", group: root.blue },
        { title: "Plasma 6: the KDE community desktop", icon: "plasma", group: root.blue },
        { title: "Kirigami documentation", icon: "internet-web-browser", group: root.blue, current: true },
        { title: "Breeze icons", icon: "preferences-desktop-icons", group: root.blue, last: true },
        { header: true, title: "Reading", group: root.green, collapsed: true, count: 3 },
        { title: "Music", icon: "elisa", sound: true },
        { title: "Dolphin file manager", icon: "system-file-manager", hovered: true },
        { title: "Konsole", icon: "utilities-terminal", loading: true },
        { title: "Kate text editor", icon: "text-x-generic", sleeping: true },
        { title: "Okular document viewer", icon: "okular" }
    ]

    component Caption: Label { font.bold: true; Layout.alignment: Qt.AlignHCenter }

    component Page: Rectangle {
        Kirigami.Theme.colorSet: Kirigami.Theme.View
        Kirigami.Theme.inherit: false
        color: Kirigami.Theme.backgroundColor
        Layout.fillWidth: true
        Layout.fillHeight: true
        Column {
            x: Kirigami.Units.largeSpacing * 2; y: Kirigami.Units.largeSpacing * 2
            spacing: Kirigami.Units.largeSpacing
            Repeater {
                model: 6
                Rectangle { width: 80 - (index % 3) * 15; height: 8; radius: 4; color: Kirigami.Theme.disabledTextColor; opacity: 0.3 }
            }
        }
    }

    component Framed: Rectangle {
        default property alias content: inner.data
        Layout.fillWidth: true
        Layout.fillHeight: true
        color: "transparent"
        border.color: Kirigami.Theme.disabledTextColor
        RowLayout { id: inner; anchors.fill: parent; anchors.margins: 1; spacing: 0 }
    }

    // ---------- Current (mirrors SideBarTabRow / SideBarPinnedTabs / SideBarGroupHeader) ----------
    component CurrentList: Rectangle {
        implicitWidth: root.sideWidth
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
                    model: root.rows
                    Loader {
                        width: parent.width
                        sourceComponent: modelData.header ? oldHeader : oldTab
                        property var d: modelData
                    }
                }
                ItemDelegate {
                    width: parent.width
                    icon.name: "tab-new"
                    text: "New Tab"
                }
            }
            Kirigami.Separator { Layout.fillWidth: true }
            RowLayout {
                Layout.margins: Kirigami.Units.smallSpacing
                spacing: 0
                ToolButton { icon.name: "sidebar-collapse-left"; display: AbstractButton.IconOnly }
                ToolButton { icon.name: "go-down-search"; icon.width: 16; icon.height: 16; display: AbstractButton.IconOnly }
            }
        }
    }

    Component {
        id: oldHeader
        Item {
            height: Kirigami.Units.gridUnit * 1.8
            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: Kirigami.Units.smallSpacing
                anchors.rightMargin: Kirigami.Units.smallSpacing
                Rectangle { width: 10; height: 10; radius: 5; color: d.group }
                Label { text: d.title; font.bold: true; Layout.fillWidth: true }
                Label { visible: !!d.collapsed; text: d.count || ""; color: Kirigami.Theme.disabledTextColor }
                Kirigami.Icon { source: d.collapsed ? "arrow-right" : "arrow-down"; implicitWidth: 16; implicitHeight: 16 }
            }
        }
    }

    Component {
        id: oldTab
        ItemDelegate {
            id: r
            highlighted: !!d.current
            leftPadding: horizontalPadding + (d.group ? Kirigami.Units.largeSpacing : 0)
            readonly property color tc: d.current ? Kirigami.Theme.highlightedTextColor : Kirigami.Theme.textColor
            Rectangle {
                visible: !!d.group
                width: 3; radius: 1.5
                anchors { left: parent.left; top: parent.top; bottom: parent.bottom; margins: Kirigami.Units.smallSpacing }
                color: d.group || "transparent"
            }
            contentItem: RowLayout {
                spacing: Kirigami.Units.smallSpacing
                Item {
                    implicitWidth: 16; implicitHeight: 16
                    Kirigami.Icon { anchors.fill: parent; source: d.icon; visible: !d.loading }
                    BusyIndicator { anchors.fill: parent; running: !!d.loading; visible: running }
                }
                Kirigami.Icon { visible: !!d.sound; source: "audio-volume-high-symbolic"; implicitWidth: 16; implicitHeight: 16; color: r.tc }
                Label {
                    Layout.fillWidth: true
                    text: d.title
                    elide: Text.ElideRight
                    color: d.sleeping ? Kirigami.Theme.disabledTextColor : r.tc
                }
                Kirigami.Icon {
                    visible: !!d.current || !!d.hovered
                    source: "window-close-symbolic"; implicitWidth: 14; implicitHeight: 14; color: r.tc
                }
            }
            background: Rectangle {
                radius: Kirigami.Units.cornerRadius
                color: d.current ? Kirigami.Theme.highlightColor : d.hovered ? Qt.alpha(Kirigami.Theme.highlightColor, 0.3) : "transparent"
            }
        }
    }

    // ---------- Proposed ----------
    component Row: Item {
        id: pr
        property string iconName
        property string title
        property string group: ""
        property bool groupLast: false
        property bool isCurrent: false
        property bool isHovered: false
        property bool isLoading: false
        property bool isSleeping: false
        property bool hasSound: false
        property bool isAction: false

        implicitHeight: root.rowHeight

        Rectangle {
            visible: pr.group !== ""
            x: 1; width: 3; radius: 1.5
            y: 0
            height: parent.height + (pr.groupLast ? -4 : 2)
            color: pr.group || "transparent"
        }

        Rectangle {
            id: bg
            anchors.fill: parent
            anchors.leftMargin: root.gutter
            anchors.rightMargin: root.gutter
            radius: Kirigami.Units.cornerRadius
            color: pr.isCurrent ? Qt.alpha(Kirigami.Theme.highlightColor, 0.22)
                 : pr.isHovered ? Qt.alpha(Kirigami.Theme.highlightColor, 0.10) : "transparent"
            border.width: pr.isHovered ? 1 : 0
            border.color: Kirigami.Theme.highlightColor
        }


        RowLayout {
            anchors.fill: bg
            anchors.leftMargin: Kirigami.Units.largeSpacing
            anchors.rightMargin: Kirigami.Units.smallSpacing
            spacing: Kirigami.Units.largeSpacing

            Item {
                implicitWidth: 16; implicitHeight: 16
                Kirigami.Icon {
                    anchors.fill: parent; source: pr.iconName
                    opacity: pr.isLoading ? 0.6 : pr.isSleeping ? 0.45 : 1
                    color: pr.isAction ? Kirigami.Theme.disabledTextColor : "transparent"
                    isMask: pr.isAction
                }
                Canvas {
                    visible: pr.isLoading
                    anchors.centerIn: parent; width: 22; height: 22
                    onPaint: {
                        const ctx = getContext("2d")
                        ctx.lineWidth = 2
                        ctx.strokeStyle = Kirigami.Theme.highlightColor
                        ctx.beginPath(); ctx.arc(11, 11, 10, -Math.PI / 2, Math.PI * 0.7); ctx.stroke()
                    }
                }
            }
            Label {
                Layout.fillWidth: true
                text: pr.title
                elide: Text.ElideRight
                font.weight: pr.isCurrent ? Font.DemiBold : Font.Normal
                color: pr.isSleeping || pr.isAction ? Kirigami.Theme.disabledTextColor : Kirigami.Theme.textColor
            }
            ToolButton {
                visible: pr.hasSound
                flat: true
                implicitWidth: 24; implicitHeight: 24
                icon.name: "audio-volume-high-symbolic"; icon.width: 16; icon.height: 16
                display: AbstractButton.IconOnly
            }
            ToolButton {
                visible: pr.isCurrent || pr.isHovered
                flat: true
                implicitWidth: 24; implicitHeight: 24
                icon.name: "window-close-symbolic"; icon.width: 16; icon.height: 16
                display: AbstractButton.IconOnly
            }
        }
    }

    component GroupHeader: Item {
        id: gh
        property string title
        property string group
        property bool collapsed: false
        property int count: 0
        implicitHeight: Kirigami.Units.gridUnit * 1.6

        RowLayout {
            anchors.fill: parent
            anchors.leftMargin: root.gutter + Kirigami.Units.largeSpacing + 3
            anchors.rightMargin: root.gutter + Kirigami.Units.smallSpacing
            spacing: Kirigami.Units.largeSpacing + 3
            Rectangle { width: 10; height: 10; radius: 5; color: gh.group }
            Label {
                Layout.fillWidth: true
                text: gh.title
                font.weight: Font.DemiBold
                font.pointSize: Kirigami.Theme.smallFont.pointSize
                color: Kirigami.Theme.disabledTextColor
            }
            Rectangle {
                visible: gh.collapsed
                implicitWidth: countLabel.implicitWidth + 10
                implicitHeight: countLabel.implicitHeight + 2
                radius: height / 2
                color: Qt.alpha(gh.group, 0.25)
                Label { id: countLabel; anchors.centerIn: parent; text: gh.count; font: Kirigami.Theme.smallFont }
            }
            Kirigami.Icon {
                source: gh.collapsed ? "arrow-right" : "arrow-down"
                implicitWidth: 16; implicitHeight: 16
                color: Kirigami.Theme.disabledTextColor
                isMask: true
            }
        }
        Rectangle {
            visible: !gh.collapsed
            x: 1; width: 3; radius: 1.5
            y: parent.height / 2 - 1
            height: parent.height / 2 + 1
            color: gh.group
        }
    }

    component ProposedList: Rectangle {
        implicitWidth: root.sideWidth
        color: Kirigami.Theme.backgroundColor

        ColumnLayout {
            anchors.fill: parent
            anchors.topMargin: Kirigami.Units.smallSpacing * 2
            spacing: Kirigami.Units.smallSpacing

            Rectangle {
                Layout.fillWidth: true
                Layout.leftMargin: root.gutter
                Layout.rightMargin: root.gutter
                implicitHeight: tiles.implicitHeight + Kirigami.Units.smallSpacing * 2
                radius: Kirigami.Units.cornerRadius
                color: Qt.alpha(Kirigami.Theme.textColor, 0.07)
                RowLayout {
                    id: tiles
                    anchors.fill: parent
                    anchors.margins: Kirigami.Units.smallSpacing
                    spacing: Kirigami.Units.smallSpacing
                    Repeater {
                        model: root.pinned
                        Rectangle {
                            Layout.fillWidth: true
                            implicitHeight: root.rowHeight
                            radius: Kirigami.Units.cornerRadius
                            color: Qt.alpha(Kirigami.Theme.backgroundColor, 0.6)
                            border.width: 1
                            border.color: Qt.alpha(Kirigami.Theme.textColor, 0.10)
                            Kirigami.Icon { anchors.centerIn: parent; width: 16; height: 16; source: modelData.icon }
                        }
                    }
                }
            }

            Column {
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.topMargin: Kirigami.Units.smallSpacing
                spacing: 2
                Repeater {
                    model: root.rows
                    Loader {
                        width: parent.width
                        property var d: modelData
                        sourceComponent: modelData.header ? newHeader : newTab
                    }
                }
                Row {
                    width: parent.width
                    iconName: "list-add"
                    title: "New Tab"
                    isAction: true
                }
            }

            Kirigami.Separator { Layout.fillWidth: true }
            RowLayout {
                Layout.fillWidth: true
                Layout.leftMargin: root.gutter
                Layout.rightMargin: root.gutter
                Layout.bottomMargin: Kirigami.Units.smallSpacing
                spacing: 0
                ToolButton { icon.name: "sidebar-collapse-left"; display: AbstractButton.IconOnly }
                Item { Layout.fillWidth: true }
                Label { text: "12 tabs"; color: Kirigami.Theme.disabledTextColor; font: Kirigami.Theme.smallFont }
                ToolButton { icon.name: "search"; display: AbstractButton.IconOnly }
            }
        }
    }

    Component {
        id: newHeader
        GroupHeader { title: d.title; group: d.group; collapsed: !!d.collapsed; count: d.count || 0 }
    }
    Component {
        id: newTab
        Row {
            iconName: d.icon; title: d.title
            group: d.group || ""; groupLast: !!d.last
            isCurrent: !!d.current; isHovered: !!d.hovered
            isLoading: !!d.loading; isSleeping: !!d.sleeping; hasSound: !!d.sound
        }
    }

    RowLayout {
        anchors.fill: parent
        anchors.margins: Kirigami.Units.largeSpacing
        spacing: Kirigami.Units.largeSpacing * 2

        ColumnLayout {
            Layout.fillWidth: true; Layout.fillHeight: true
            Caption { text: "Atual" }
            Framed { CurrentList { Layout.fillHeight: true } Page {} }
        }
        ColumnLayout {
            Layout.fillWidth: true; Layout.fillHeight: true
            Caption { text: "Proposta" }
            Framed {
                ProposedList { Layout.fillHeight: true }
                Kirigami.Separator { Layout.fillHeight: true }
                Page {}
            }
        }
    }
}
