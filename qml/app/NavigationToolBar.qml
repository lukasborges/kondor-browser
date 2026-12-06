import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import Kondor

ToolBar {
    id: root

    required property TabModel tabs
    required property var browserWindow

    readonly property alias downloadsPopup: downloadsList
    readonly property alias bookmarkEditor: addressBar.bookmarkEditor
    readonly property bool isLoading: tabs.currentTab ? tabs.currentTab.loading : false

    function toggleBookmarksPanel() {
        bookmarksButton.togglePanel()
    }

    function focusAddressBar() {
        browserWindow.revealToolbars()
        addressBar.focusAndSelectAll()
    }

    function clearAddressBar() {
        addressBar.text = ""
    }

    function reloadOrStop(bypassCache) {
        if (!tabs.currentTab)
            return
        if (isLoading)
            tabs.currentTab.stop()
        else if (bypassCache)
            tabs.currentTab.reloadBypassingCache()
        else
            tabs.currentTab.reload()
    }

    readonly property bool isNarrow: root.browserWindow.windowLayout.isNarrow
    readonly property bool isFirstBarUnderTitleBar: isNarrow
        || root.browserWindow.tabsBelowAddressBar || root.browserWindow.tabsInSideBar

    Kirigami.Theme.colorSet: isFirstBarUnderTitleBar ? Kirigami.Theme.Header : Kirigami.Theme.Window
    Kirigami.Theme.colorGroup: Window.active ? Kirigami.Theme.Active : Kirigami.Theme.Inactive
    Kirigami.Theme.inherit: false

    RowLayout {
        anchors.fill: parent
        anchors.leftMargin: 5
        anchors.rightMargin: 5
        spacing: 2

        Loader {
            active: !!root.browserWindow.privateWindow && !!root.browserWindow.tabsInSideBar
            visible: active
            Layout.preferredWidth: 22
            Layout.preferredHeight: 22
            Layout.rightMargin: Kirigami.Units.smallSpacing
            sourceComponent: Kirigami.Icon {
                source: "view-private"
            }
        }

        BackButton {
            visible: !root.isNarrow
            tabs: root.tabs
        }

        ForwardButton {
            visible: !root.isNarrow
            tabs: root.tabs
        }

        ToolButton {
            display: AbstractButton.IconOnly
            icon.name: root.isLoading ? "process-stop" : "view-refresh"
            enabled: root.tabs.currentTab ? !root.tabs.currentTab.newTabPage : false
            ToolTip.visible: hovered
            Accessible.name: ToolTip.text
            ToolTip.text: root.isLoading ? qsTr("Stop") : qsTr("Reload")
            ToolTip.delay: 600
            onClicked: root.reloadOrStop(shiftWatcher.isShiftHeld)

            MouseArea {
                id: shiftWatcher
                property bool isShiftHeld: false
                anchors.fill: parent
                onPressed: mouse => {
                    isShiftHeld = (mouse.modifiers & Qt.ShiftModifier) !== 0
                    mouse.accepted = false
                }
            }
        }

        ToolButton {
            visible: !root.isNarrow
            display: AbstractButton.IconOnly
            action: root.browserWindow.actions.homeAction
            ToolTip.visible: hovered
            Accessible.name: ToolTip.text
            ToolTip.text: text
            ToolTip.delay: 600
        }

        AddressBar {
            id: addressBar
            tabs: root.tabs
            browserWindow: root.browserWindow
        }

        ToolButton {
            id: downloadsButton
            visible: DownloadManager.model.count > 0
            display: AbstractButton.IconOnly
            focusPolicy: Qt.TabFocus
            icon.name: "download"
            ToolTip.visible: hovered
            Accessible.name: ToolTip.text
            ToolTip.text: qsTr("Downloads")
            ToolTip.delay: 600
            onClicked: downloadsList.opened ? downloadsList.close() : downloadsList.open()

            ProgressBar {
                anchors {
                    left: parent.left
                    right: parent.right
                    bottom: parent.bottom
                    margins: 4
                }
                height: 2
                visible: DownloadManager.hasActiveDownloads
                value: DownloadManager.activeProgress >= 0 ? DownloadManager.activeProgress : 0
                indeterminate: DownloadManager.activeProgress < 0
            }

            DownloadsPopup {
                id: downloadsList
                x: downloadsButton.width - width
                y: downloadsButton.height
            }
        }

        ExtensionsToolButtons {
            showsPinned: !root.isNarrow
            tabs: root.tabs
            browserWindow: root.browserWindow
        }

        BookmarksToolButton {
            id: bookmarksButton
            visible: !root.isNarrow
            tabs: root.tabs
            browserWindow: root.browserWindow
        }

        RemoteControlButton {
            browserWindow: root.browserWindow
        }

        ProfileButton {
            hasRoom: !root.isNarrow
            browserWindow: root.browserWindow
        }

        MainMenuButton {
            visible: !root.isNarrow
            browserWindow: root.browserWindow
        }
    }
}
