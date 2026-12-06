import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import Kondor

ApplicationWindow {
    id: window
    width: 1280
    height: 820
    minimumWidth: Kirigami.Units.gridUnit * 18
    minimumHeight: 480
    visible: true

    property bool privateWindow: false
    property var initialUrls: []
    property var initialTitles: []
    property var initialAgents: []
    property int initialCurrentIndex: -1
    property var initialGroups: []
    property var initialTabGroups: []
    property var initialProfile: null
    property var initialRequest: null

    readonly property alias tabModel: tabs
    readonly property bool tabsBelowAddressBar: Settings.tabStyle === "below"
    readonly property bool tabsInSideBar: Settings.tabStyle === "vertical"
    property alias windowFullScreen: fullScreenControl.windowFullScreen
    readonly property WindowLayout windowLayout: WindowLayout {
        isNarrow: window.width < Kirigami.Units.gridUnit * 30
    }
    readonly property BrowserActions actions: BrowserActions {
        tabs: window.tabModel
        tabController: tabControl
        dialogs: windowDialogs
        fileDialogs: pageFileDialogs
        pageArea: body.pageArea
        browserWindow: window
    }

    function showToolbars() {
        if (windowFullScreen)
            windowFullScreen = false
        else
            windowLayout.setToolbarsHidden(false)
        toolbarsHint.hide()
    }
    function revealToolbars() { toolbarVisibility.reveal() }
    function openUrl(url, background) { tabControl.openUrl(url, background) }
    function openUrlInNewTab(url) { tabControl.openUrlInNewTab(url) }
    function openUrlsInNewTabs(urls) { tabControl.openUrlsInNewTabs(urls) }
    function openSettingsPage(pageId) { windowDialogs.openSettingsPage(pageId) }
    function openBookmarks() { windowDialogs.openBookmarks() }
    function openNewProfile() { windowDialogs.openNewProfile() }
    function openManageProfiles() { windowDialogs.openManageProfiles() }
    function openBookmarkEditor() { headerPane.toolBar.bookmarkEditor.openEditor() }
    function toggleBookmarksPanel() { (windowLayout.isNarrow ? footer : headerPane.toolBar).toggleBookmarksPanel() }
    function closeTabAt(index) { tabControl.closeTabAt(index) }
    function closeTabFor(tab) { tabControl.closeTabFor(tab) }
    function openTabContextMenu(tab, position) { tabControl.openTabContextMenu(tab, position) }
    function openGroupEditor(group, anchor) { tabControl.openGroupEditor(group, anchor) }
    title: windowTitle.text
    onClosing: function(close) { closeGuard.handleClosing(close) }

    WindowTitle {
        id: windowTitle
        tab: tabs.currentTab
        isPrivateWindow: window.privateWindow
    }

    TabModel { id: tabs; privateTabs: window.privateWindow }

    FullScreenController {
        id: fullScreenControl
        targetWindow: window
        tabs: window.tabModel
        hint: fullScreenHint
    }

    WindowCloseGuard {
        id: closeGuard
        tabs: window.tabModel
        browserWindow: window
    }

    WindowTabController {
        id: tabControl
        tabs: window.tabModel
        browserWindow: window
        navigationBar: headerPane.toolBar
    }

    WindowDialogs {
        id: windowDialogs
        tabs: window.tabModel
        browserWindow: window
    }

    PageFileDialogs {
        id: pageFileDialogs
        tabs: window.tabModel
    }

    DownloadSaveDialog { downloadsPopup: headerPane.toolBar.downloadsPopup }

    WindowTabSearch {
        id: tabSearch
        browserWindow: window
        headerButton: headerPane.tabSearchButton
        sideBarButton: body.sideBar.tabSearchButton
        tabsInSideBar: window.tabsInSideBar
        windowLayout: window.windowLayout
    }

    BrowserShortcuts {
        tabSearch: tabSearch
        tabs: window.tabModel
        browserWindow: window
        tabController: tabControl
        dialogs: windowDialogs
        navigationBar: headerPane.toolBar
        pageArea: body.pageArea
        fullScreen: fullScreenControl
    }

    header: WindowHeader {
        id: headerPane
        tabModel: window.tabModel
        browserWindow: window
        areToolbarsHidden: toolbarVisibility.areHidden
        isRevealed: toolbarVisibility.isRevealed
        isPageFullScreen: fullScreenControl.pageFullScreen
        onNewTabRequested: tabControl.openNewTab(false)
        onTabSearchRequested: tabSearch.show()
        onManageBookmarksRequested: window.openBookmarks()
    }

    footer: NarrowToolBar {
        visible: window.windowLayout.isNarrow && !toolbarVisibility.areHidden && !fullScreenControl.pageFullScreen
        tabs: window.tabModel
        browserWindow: window
    }

    WindowBody {
        id: body
        anchors.fill: parent
        tabModel: window.tabModel
        browserWindow: window
        toolbarVisibility: toolbarVisibility
        isPageFullScreen: fullScreenControl.pageFullScreen
        onNewTabRequested: tabControl.openNewTab(false)
        onTabSearchRequested: tabSearch.show()
    }

    EdgeTrigger {
        id: topEdgeTrigger
        enabled: toolbarVisibility.areHidden && !toolbarVisibility.isRevealed
        width: parent.width
        height: 4
    }

    EdgeTrigger {
        id: leftEdgeTrigger
        enabled: toolbarVisibility.areHidden && !toolbarVisibility.isRevealed && window.tabsInSideBar
        width: 4
        height: parent.height
    }

    ToolbarVisibility {
        id: toolbarVisibility
        targetWindow: window
        panes: [headerPane, body.sideBar]
        isPointerAtEdge: topEdgeTrigger.isHovered || leftEdgeTrigger.isHovered
        isHiddenByUser: window.windowLayout.areToolbarsHidden
        isWindowFullScreen: fullScreenControl.windowFullScreen
        isPageFullScreen: fullScreenControl.pageFullScreen
        onHiddenHintRequested: toolbarsHint.show()
        onHiddenHintCancelled: toolbarsHint.hide()
    }

    FullScreenHint {
        id: fullScreenHint
        //: Shown for a few seconds when a page enters full screen
        text: qsTr("Press Esc to exit full screen")
        anchors.horizontalCenter: parent.horizontalCenter
    }

    ToolbarsHiddenHint {
        id: toolbarsHint
        isWindowFullScreen: window.windowFullScreen
        areToolbarsHidden: window.windowLayout.areToolbarsHidden
        anchors.horizontalCenter: parent.horizontalCenter
        onActionTriggered: window.showToolbars()
    }
}
