import QtQuick
import QtQuick.Controls
import org.kde.kirigami as Kirigami
import Kondor

Item {
    id: root

    required property Tab tab

    property bool showsEmblem: false
    property color emblemBackdrop: Kirigami.Theme.backgroundColor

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
        readonly property real ringWidth: 1.5
        readonly property real dotSize: info.isAgentTab ? 8 : 10

        visible: root.showsEmblem && (info.isAgentTab || info.hasSoundState)
        width: dotSize + ringWidth * 2
        height: width
        radius: width / 2
        anchors { right: parent.right; bottom: parent.bottom; rightMargin: -ringWidth - 1; bottomMargin: -ringWidth - 1 }
        color: root.emblemBackdrop
        opacity: info.isSleeping ? 0.5 : 1

        Rectangle {
            anchors.centerIn: parent
            width: parent.dotSize
            height: width
            radius: width / 2
            color: info.isAgentTab ? Kirigami.Theme.neutralTextColor : Kirigami.Theme.backgroundColor
            border.width: info.isAgentTab ? 0 : 1
            border.color: Kirigami.Theme.disabledTextColor

            Kirigami.Icon {
                anchors.centerIn: parent
                visible: !info.isAgentTab
                width: 7
                height: 7
                source: info.isMuted ? "audio-volume-muted-symbolic" : "audio-volume-high-symbolic"
            }
        }
    }

    TabLoadingRing {
        anchors.centerIn: parent
        visible: root.isBusy
    }
}
