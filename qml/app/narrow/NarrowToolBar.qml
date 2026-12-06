import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import Kondor

ToolBar {
    id: root

    required property TabModel tabs
    required property var browserWindow

    readonly property var windowLayout: browserWindow.windowLayout

    function toggleBookmarksPanel() {
        bookmarksButton.togglePanel()
    }

    position: ToolBar.Footer
    Kirigami.Theme.colorSet: Kirigami.Theme.Header
    Kirigami.Theme.colorGroup: Window.active ? Kirigami.Theme.Active : Kirigami.Theme.Inactive
    Kirigami.Theme.inherit: false

    RowLayout {
        anchors.fill: parent
        uniformCellSizes: true
        spacing: 0

        BackButton {
            tabs: root.tabs
            Layout.alignment: Qt.AlignHCenter
        }

        ForwardButton {
            tabs: root.tabs
            Layout.alignment: Qt.AlignHCenter
        }

        TabCountButton {
            tabs: root.tabs
            windowLayout: root.windowLayout
            Layout.alignment: Qt.AlignHCenter
        }

        BookmarksToolButton {
            id: bookmarksButton
            tabs: root.tabs
            browserWindow: root.browserWindow
            opensUpward: true
            Layout.alignment: Qt.AlignHCenter
        }

        MainMenuButton {
            browserWindow: root.browserWindow
            opensUpward: true
            showsHome: true
            Layout.alignment: Qt.AlignHCenter
        }
    }
}
