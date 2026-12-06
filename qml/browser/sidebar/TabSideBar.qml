import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import Kondor

Rectangle {
    id: sideBar

    required property TabModel tabModel
    required property var targetWindow

    property bool collapsed: false
    property bool showsBottomButtons: true

    signal newTabRequested()
    signal tabSearchRequested()
    signal collapseToggleRequested()
    signal tabChosen()

    readonly property alias searchButton: bottomButtons.searchButton

    implicitWidth: collapsed
        ? Kirigami.Units.gridUnit * 2 + Kirigami.Units.smallSpacing * 4
        : Kirigami.Units.gridUnit * 14
    Kirigami.Theme.colorSet: Kirigami.Theme.Window
    Kirigami.Theme.inherit: false
    color: Kirigami.Theme.backgroundColor

    ColumnLayout {
        anchors.fill: parent
        spacing: 0

        SideBarPinnedTabs {
            tabModel: sideBar.tabModel
            targetWindow: sideBar.targetWindow
            collapsed: sideBar.collapsed
            Layout.fillWidth: true
            Layout.margins: Kirigami.Units.smallSpacing
            Layout.bottomMargin: 0
            onTabChosen: sideBar.tabChosen()
        }

        SideBarTabList {
            tabModel: sideBar.tabModel
            targetWindow: sideBar.targetWindow
            collapsed: sideBar.collapsed
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.margins: Kirigami.Units.smallSpacing
            onNewTabRequested: sideBar.newTabRequested()
            onTabChosen: sideBar.tabChosen()
        }

        Kirigami.Separator {
            visible: sideBar.showsBottomButtons
            Layout.fillWidth: true
        }

        SideBarBottomButtons {
            id: bottomButtons
            visible: sideBar.showsBottomButtons
            tabModel: sideBar.tabModel
            collapsed: sideBar.collapsed
            Layout.fillWidth: !sideBar.collapsed
            Layout.alignment: Qt.AlignHCenter
            Layout.margins: Kirigami.Units.smallSpacing
            onTabSearchRequested: sideBar.tabSearchRequested()
            onCollapseToggleRequested: sideBar.collapseToggleRequested()
        }
    }
}
