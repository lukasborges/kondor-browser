import QtQuick
import QtQuick.Layouts
import Kondor

Item {
    id: root

    required property TabModel tabModel
    required property var browserWindow
    required property var toolbarVisibility
    required property bool isPageFullScreen

    readonly property alias sideBar: sideBarPane
    readonly property alias pageArea: pageContent
    readonly property var windowLayout: browserWindow.windowLayout

    signal newTabRequested
    signal tabSearchRequested

    RowLayout {
        anchors.fill: parent
        spacing: 0
        LayoutMirroring.enabled: Qt.application.layoutDirection === Qt.RightToLeft
        LayoutMirroring.childrenInherit: true

        WindowSideBar {
            id: sideBarPane
            visible: root.browserWindow.tabsInSideBar && !root.isPageFullScreen && !root.windowLayout.isNarrow
            tabModel: root.tabModel
            targetWindow: root.browserWindow
            areToolbarsHidden: root.toolbarVisibility.areHidden
            isRevealed: root.toolbarVisibility.isRevealed
            onNewTabRequested: root.newTabRequested()
            onTabSearchRequested: root.tabSearchRequested()
        }

        PageArea {
            id: pageContent
            tabs: root.tabModel
            browserWindow: root.browserWindow
            Layout.fillWidth: true
            Layout.fillHeight: true
        }
    }

    TabsOverview {
        anchors.fill: parent
        tabModel: root.tabModel
        targetWindow: root.browserWindow
        windowLayout: root.windowLayout
        onNewTabRequested: root.newTabRequested()
    }
}
