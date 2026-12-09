import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import Kondor

ColumnLayout {
    id: root

    required property var check
    readonly property bool asksForRemoteControl: check.verdict === "partial"
                                                 && !Settings.remoteControlEnabled
    property alias remoteControlChosen: remoteControlBox.checked

    spacing: Kirigami.Units.largeSpacing

    Kirigami.InlineMessage {
        Layout.fillWidth: true
        visible: root.check.message !== undefined && root.check.message !== ""
        type: root.check.verdict === "unsupported" ? Kirigami.MessageType.Error
                                                   : Kirigami.MessageType.Warning
        text: root.check.message || ""
    }

    Label {
        visible: (root.check.capabilities || []).length > 0
        text: qsTr("It will be able to:")
    }

    ColumnLayout {
        spacing: Kirigami.Units.smallSpacing
        Layout.fillWidth: true
        Layout.leftMargin: Kirigami.Units.smallSpacing

        Repeater {
            model: root.check.capabilities || []
            ChromeCapabilityRow {}
        }
    }

    Kirigami.Separator {
        visible: root.asksForRemoteControl
        Layout.fillWidth: true
    }

    CheckBox {
        id: remoteControlBox
        objectName: "remoteControlBox"
        visible: root.asksForRemoteControl
        checked: true
        text: qsTr("Turn on Remote Control")
        Layout.fillWidth: true
    }

    Label {
        visible: root.asksForRemoteControl
        Layout.fillWidth: true
        Layout.leftMargin: Kirigami.Units.gridUnit * 1.5
        wrapMode: Text.WordWrap
        opacity: 0.7
        font: Kirigami.Theme.smallFont
        text: qsTr("Takes effect after a restart. Private browsing is unavailable while Remote Control is on.")
    }
}
