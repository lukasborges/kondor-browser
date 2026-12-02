// #242 Side bar collapsed: tab emblems and cell spacing, current next to two proposals.
// Current: the 12 px emblem covers a third of the favicon, and New Tab touches the tab above.
// A: 10 px emblem with a ring in the cell color, a 2 px gap between every cell.
// B: the agent emblem becomes an 8 px dot, sound keeps its glyph; same gap.
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import org.kde.kirigami as Kirigami

Rectangle {
    id: root
    width: 820
    height: 800
    Kirigami.Theme.colorSet: Kirigami.Theme.Window
    Kirigami.Theme.inherit: false
    color: Kirigami.Theme.backgroundColor

    readonly property real cell: Kirigami.Units.gridUnit * 2
    readonly property real stripWidth: cell + Kirigami.Units.smallSpacing * 2
    readonly property int zoom: 3

    readonly property var tabs: [
        { icon: "internet-mail", agent: true, current: true },
        { icon: "elisa", sound: true },
        { icon: "kde", muted: true },
        { icon: "okular" }
    ]

    // variant: "current" | "ring" | "dot"
    component Cell: Item {
        id: c
        property string variant: "current"
        property string iconName
        property bool isCurrent: false
        property bool isHovered: false
        property bool isAgent: false
        property bool hasSound: false
        property bool isMuted: false

        readonly property color cellColor: isCurrent
            ? Qt.tint(Kirigami.Theme.backgroundColor, Qt.alpha(Kirigami.Theme.highlightColor, 0.22))
            : isHovered ? Qt.tint(Kirigami.Theme.backgroundColor, Qt.alpha(Kirigami.Theme.highlightColor, 0.10))
                        : Kirigami.Theme.backgroundColor
        readonly property bool proposed: variant !== "current"
        readonly property real emblemSize: !proposed ? 12 : (variant === "dot" && isAgent) ? 8 : 10
        readonly property real ring: proposed ? 1.5 : 0

        width: root.cell
        height: root.cell

        Rectangle {
            anchors.fill: parent
            radius: Kirigami.Units.cornerRadius
            color: c.cellColor
            border.width: c.isHovered ? 1 : 0
            border.color: Kirigami.Theme.highlightColor
        }

        Item {
            id: icon
            anchors.centerIn: parent
            width: 16; height: 16

            Kirigami.Icon { anchors.fill: parent; source: c.iconName }

            // ring in the cell color separates the emblem from the favicon
            Rectangle {
                visible: c.isAgent || c.hasSound || c.isMuted
                width: c.emblemSize + c.ring * 2
                height: width
                radius: width / 2
                color: c.cellColor
                anchors {
                    right: parent.right; bottom: parent.bottom
                    rightMargin: c.proposed ? -c.ring - 1 : -2
                    bottomMargin: c.proposed ? -c.ring - 1 : -2
                }

                Rectangle {
                    anchors.centerIn: parent
                    width: c.emblemSize; height: width; radius: width / 2
                    color: c.isAgent ? Kirigami.Theme.neutralTextColor : Kirigami.Theme.backgroundColor
                    border.width: c.isAgent ? 0 : 1
                    border.color: Kirigami.Theme.disabledTextColor

                    Kirigami.Icon {
                        anchors.centerIn: parent
                        visible: !(c.variant === "dot" && c.isAgent)
                        width: c.proposed ? 7 : 8
                        height: width
                        source: c.isAgent ? "automated-tasks"
                              : c.isMuted ? "audio-volume-muted-symbolic" : "audio-volume-high-symbolic"
                        color: c.isAgent ? "white" : Kirigami.Theme.textColor
                        isMask: c.isAgent
                    }
                }
            }
        }
    }

    component Strip: Rectangle {
        id: s
        property string variant: "current"
        readonly property real gap: variant === "current" ? 0 : 2
        implicitWidth: root.stripWidth
        implicitHeight: col.implicitHeight + Kirigami.Units.smallSpacing * 2
        color: Kirigami.Theme.backgroundColor

        Column {
            id: col
            anchors.horizontalCenter: parent.horizontalCenter
            y: Kirigami.Units.smallSpacing
            spacing: s.gap
            Repeater {
                model: root.tabs
                Cell {
                    variant: s.variant
                    iconName: modelData.icon
                    isCurrent: !!modelData.current
                    isAgent: !!modelData.agent
                    hasSound: !!modelData.sound
                    isMuted: !!modelData.muted
                }
            }
            Cell { variant: s.variant; iconName: "list-add"; isHovered: true }
        }
    }

    component Column3: ColumnLayout {
        id: c3
        property string title
        property string note
        property string variant
        spacing: Kirigami.Units.largeSpacing
        Layout.fillWidth: true
        Layout.alignment: Qt.AlignTop

        Label { text: c3.title; font.bold: true; Layout.alignment: Qt.AlignHCenter }

        RowLayout {
            Layout.alignment: Qt.AlignHCenter
            spacing: Kirigami.Units.largeSpacing * 2

            // zoomed, pixelated like a screenshot under a magnifier
            Item {
                implicitWidth: zoomed.implicitWidth * root.zoom
                implicitHeight: zoomed.implicitHeight * root.zoom
                Layout.alignment: Qt.AlignTop
                Strip {
                    id: zoomed
                    variant: c3.variant
                    transformOrigin: Item.TopLeft
                    scale: root.zoom
                    layer.enabled: true
                    layer.smooth: false
                }
            }

            ColumnLayout {
                Layout.alignment: Qt.AlignTop
                Label { text: "1×"; opacity: 0.6; Layout.alignment: Qt.AlignHCenter }
                Strip { variant: c3.variant }
            }
        }

        Label {
            text: c3.note
            wrapMode: Text.WordWrap
            opacity: 0.75
            Layout.fillWidth: true
            Layout.preferredWidth: 220
            horizontalAlignment: Text.AlignHCenter
        }
    }

    RowLayout {
        anchors.fill: parent
        anchors.margins: Kirigami.Units.largeSpacing * 2
        spacing: Kirigami.Units.largeSpacing * 2

        Column3 {
            title: "Atual"
            variant: "current"
            note: "Emblema de 12 px cobre um terço do favicon; o ícone do agente vira um borrão. Nova aba encosta na aba de cima."
        }
        Kirigami.Separator { Layout.fillHeight: true }
        Column3 {
            title: "Proposta A"
            variant: "ring"
            note: "Emblema de 10 px com anel na cor da célula, que o separa do favicon. 2 px entre as células."
        }
        Kirigami.Separator { Layout.fillHeight: true }
        Column3 {
            title: "Proposta B"
            variant: "dot"
            note: "Agente vira um ponto laranja de 8 px, sem glifo; som mantém o ícone. Mesmo espaçamento."
        }
    }
}
