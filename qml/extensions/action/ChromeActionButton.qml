import QtQuick
import QtQuick.Controls
import org.kde.kirigami as Kirigami
import Kondor

ToolButton {
    id: root

    required property string modelData
    property var actionState: ({})
    property int iconSize: Kirigami.Units.iconSizes.smallMedium
    required property Tab tab
    required property TabModel tabs

    function activate() {
        if (ChromeSidePanels.toggleFromAction(tab, modelData))
            return
        if (actionState.popupUrl !== "")
            popup.openWith(actionState.popupUrl)
        else
            ChromeActions.click(tab, modelData)
    }

    objectName: "chromeActionButton"
    display: AbstractButton.IconOnly
    enabled: actionState.enabled
    icon.name: actionState.iconSource === "" ? "plugins" : ""
    icon.source: actionState.iconSource
    icon.color: "transparent"
    icon.width: iconSize
    icon.height: iconSize
    checked: popup.opened
    ToolTip.visible: hovered
    ToolTip.text: actionState.title
    ToolTip.delay: 600
    Accessible.name: actionState.title
    onClicked: popup.opened ? popup.close() : activate()

    Rectangle {
        objectName: "chromeActionBadge"
        visible: root.actionState.badgeText !== ""
        anchors { right: parent.right; bottom: parent.bottom; margins: 2 }
        width: Math.max(height, badgeLabel.implicitWidth + Kirigami.Units.smallSpacing)
        height: badgeLabel.implicitHeight
        radius: 3
        color: root.actionState.badgeColor

        Label {
            id: badgeLabel
            anchors.centerIn: parent
            text: root.actionState.badgeText
            color: root.actionState.badgeTextColor !== "" ? root.actionState.badgeTextColor : "white"
            font.pixelSize: 9
            font.bold: true
        }
    }

    Connections {
        target: ChromeCommands

        function onActionAsked(tab, extensionId) {
            if (tab === root.tab && extensionId === root.modelData && root.enabled)
                root.activate()
        }
    }

    ChromeActionPopup {
        id: popup
        y: root.height
        tab: root.tab
        tabs: root.tabs
    }
}
