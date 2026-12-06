import QtQuick
import QtQuick.Controls
import org.kde.kirigami as Kirigami
import Kondor

ToolButton {
    id: root

    required property TabModel tabs
    required property var windowLayout

    readonly property color frameColor: checked ? Kirigami.Theme.highlightColor : Kirigami.Theme.textColor

    display: AbstractButton.IconOnly
    checkable: true
    checked: windowLayout.isTabsOverviewShown
    onToggled: {
        windowLayout.toggleTabsOverview()
        checked = Qt.binding(() => windowLayout.isTabsOverviewShown)
    }
    ToolTip.visible: hovered
    ToolTip.text: qsTr("%n tab(s)", "", tabs.count)
    ToolTip.delay: 600
    Accessible.name: ToolTip.text

    contentItem: Item {
        implicitWidth: Kirigami.Units.iconSizes.smallMedium
        implicitHeight: Kirigami.Units.iconSizes.smallMedium

        Rectangle {
            anchors.centerIn: parent
            width: Kirigami.Units.iconSizes.small + 2
            height: width
            radius: 3
            color: "transparent"
            border.width: 2
            border.color: root.frameColor

            Label {
                anchors.fill: parent
                anchors.margins: 2
                horizontalAlignment: Text.AlignHCenter
                verticalAlignment: Text.AlignVCenter
                fontSizeMode: Text.Fit
                minimumPointSize: 4
                text: root.tabs.count
                color: root.frameColor
                font.bold: true
                font.pointSize: Kirigami.Theme.smallFont.pointSize
            }
        }
    }
}
