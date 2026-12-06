import QtQuick
import QtQuick.Controls
import Kondor

TabSideBar {
    id: root

    required property var windowLayout

    visible: windowLayout.isTabsOverviewShown
    showsBottomButtons: false
    onTabChosen: windowLayout.hideTabsOverview()
    onNewTabRequested: windowLayout.hideTabsOverview()

    Shortcut {
        sequence: "Esc"
        enabled: root.visible
        onActivated: root.windowLayout.hideTabsOverview()
    }
}
