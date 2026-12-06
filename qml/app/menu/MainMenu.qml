import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQml
import org.kde.kirigami as Kirigami
import Kondor

Menu {
    id: root

    required property var browserWindow
    property bool showsHome: false

    readonly property var tab: root.browserWindow.tabModel.currentTab
    readonly property bool zoomEnabled: tab ? !tab.newTabPage && !tab.responsive.isActive : false

    function toggleFullScreen() {
        root.close()
        root.browserWindow.windowFullScreen = !root.browserWindow.windowFullScreen
    }

    function indexOfMenu(submenu) {
        for (let index = 0; index < count; ++index) {
            if (itemAt(index).subMenu === submenu)
                return index
        }
        return count
    }

    onOpened: currentIndex = -1

    MenuKeyNavigation { menu: root }

    Instantiator {
        model: root.showsHome ? [root.browserWindow.actions.homeAction] : []
        delegate: MenuItem {
            required property Action modelData
            action: modelData
        }
        onObjectAdded: function(index, object) { root.insertItem(root.indexOfMenu(bookmarksMenu), object) }
        onObjectRemoved: function(index, object) { root.removeItem(object) }
    }

    MenuItem { action: root.browserWindow.actions.newTabAction }
    MenuItem { action: root.browserWindow.actions.newPrivateTabAction }
    MenuItem { action: root.browserWindow.actions.newWindowAction }
    MenuItem { action: root.browserWindow.actions.newPrivateWindowAction }

    ProfilesMenu {
        browserWindow: root.browserWindow
    }

    MenuSeparator {}

    BookmarkMenu {
        id: bookmarksMenu
        title: qsTr("Bookmarks")
        icon.name: "bookmarks"
        showCommands: true
        windowLayout: root.browserWindow.windowLayout
        folderId: BookmarkManager.toolbarFolderId()
        onBookmarkActivated: function(url, background) {
            root.browserWindow.openUrl(url, background)
        }
        onBookmarkThisPageRequested: root.browserWindow.openBookmarkEditor()
        onManageBookmarksRequested: root.browserWindow.openBookmarks()
    }

    HistoryMenu {
        browserWindow: root.browserWindow
    }

    MenuSeparator {}

    MenuItem { action: root.browserWindow.actions.findAction }
    MenuItem { action: root.browserWindow.actions.printAction }
    MenuItem { action: root.browserWindow.actions.savePageAction }

    MenuSeparator {}

    ZoomMenuRow {
        tab: root.tab
        zoomEnabled: root.zoomEnabled
        isFullScreen: root.browserWindow.windowFullScreen
        onFullScreenToggled: root.toggleFullScreen()
    }

    MenuItem { action: root.browserWindow.actions.hideToolbarsAction }

    MenuSeparator {}

    Menu {
        id: moreToolsMenu
        title: qsTr("More Tools")
        icon.name: "tools"

        MenuKeyNavigation { menu: moreToolsMenu }

        MenuItem { action: root.browserWindow.actions.saveAsPdfAction }
        MenuItem { action: root.browserWindow.actions.screenshotAction }
        MenuItem { action: root.browserWindow.actions.sitePermissionsAction }
    }

    DevToolsMenu {
        browserWindow: root.browserWindow
    }

    MenuSeparator {}

    MenuItem { action: root.browserWindow.actions.settingsAction }

    Menu {
        id: helpMenu
        title: qsTr("Help")
        icon.name: "help-contents"

        MenuKeyNavigation { menu: helpMenu }

        MenuItem { action: root.browserWindow.actions.reportBugAction }
        MenuSeparator {}
        MenuItem { action: root.browserWindow.actions.aboutAction }
    }
}
