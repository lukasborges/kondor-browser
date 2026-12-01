import QtQuick
import QtQuick.Controls
import org.kde.kirigami as Kirigami
import Kondor

Item {
    id: root

    required property Tab tab

    property bool showsEmblem: false

    readonly property bool isBusy: !!tab && tab.loading && !tab.crashed
    readonly property real iconOpacity: info.isSleeping ? 0.5 : isBusy ? 0.6 : 1

    implicitWidth: 16
    implicitHeight: 16

    TabInfo {
        id: info
        tab: root.tab
    }

    Kirigami.Icon {
        anchors.fill: parent
        visible: !info.hasPageIcon
        source: info.iconSource
        opacity: root.iconOpacity
    }

    SiteIcon {
        anchors.fill: parent
        visible: info.hasPageIcon && pageIcon.status !== Image.Ready
        pageUrl: root.tab?.url ?? ""
        fallback: info.iconSource
        opacity: root.iconOpacity
    }

    Image {
        id: pageIcon
        anchors.fill: parent
        visible: info.hasPageIcon && status === Image.Ready
        source: info.pageIconSource
        cache: false
        sourceSize.width: width
        sourceSize.height: height
        fillMode: Image.PreserveAspectFit
        opacity: root.iconOpacity
    }

    Rectangle {
        visible: root.showsEmblem && info.hasSoundState && !info.isAgentTab
        width: 12
        height: 12
        radius: 6
        anchors { right: parent.right; bottom: parent.bottom; rightMargin: -2; bottomMargin: -2 }
        color: Kirigami.Theme.backgroundColor
        border.width: 1
        border.color: Kirigami.Theme.disabledTextColor
        opacity: info.isSleeping ? 0.5 : 1

        Kirigami.Icon {
            anchors.centerIn: parent
            width: 8
            height: 8
            source: info.isMuted ? "audio-volume-muted-symbolic" : "audio-volume-high-symbolic"
        }
    }

    Rectangle {
        visible: root.showsEmblem && info.isAgentTab
        width: 12
        height: 12
        radius: 6
        anchors { right: parent.right; bottom: parent.bottom; rightMargin: -2; bottomMargin: -2 }
        color: Kirigami.Theme.neutralTextColor

        Kirigami.Icon {
            anchors.centerIn: parent
            width: 8
            height: 8
            source: "automated-tasks"
            color: "white"
            isMask: true
        }
    }

    TabLoadingRing {
        anchors.centerIn: parent
        visible: root.isBusy
    }
}
