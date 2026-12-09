import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import Kondor

FittedPopup {
    id: root

    property string extensionId: ""
    property string extensionName: ""
    property string iconSource: ""
    property string optionsUrl: ""
    property bool needsRestart: false

    signal optionsRequested(string url)

    function showFor(extensionId, name, needsRestart) {
        const found = ChromeExtensions.extensions().find(extension => extension.id === extensionId)
        root.extensionId = extensionId
        extensionName = name || (found ? found.name : "")
        iconSource = found ? found.iconSource : ""
        optionsUrl = found ? found.optionsUrl : ""
        root.needsRestart = needsRestart
        open()
    }

    objectName: "chromeAddedPopup"
    x: parent ? parent.width - width : 0
    y: parent ? parent.height : 0
    preferredWidth: Kirigami.Units.gridUnit * 20
    padding: Kirigami.Units.largeSpacing
    closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside

    contentItem: ColumnLayout {
        spacing: Kirigami.Units.largeSpacing

        RowLayout {
            spacing: Kirigami.Units.largeSpacing

            Kirigami.Icon {
                source: root.iconSource || "plugins"
                Layout.preferredWidth: Kirigami.Units.iconSizes.medium
                Layout.preferredHeight: Kirigami.Units.iconSizes.medium
            }

            Label {
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                //: %1 is the extension name
                text: qsTr("“%1” was added").arg(root.extensionName)
                font.bold: true
            }
        }

        Label {
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
            text: qsTr("Its button is in the Extensions panel.")
        }

        Kirigami.InlineMessage {
            Layout.fillWidth: true
            visible: root.needsRestart
            type: Kirigami.MessageType.Information
            text: qsTr("Remote Control turns on after a restart.")
            actions: Kirigami.Action {
                text: qsTr("Restart Now")
                icon.name: "view-refresh"
                onTriggered: restartGuard.restartNow()
            }
        }

        RowLayout {
            Layout.alignment: Qt.AlignRight

            Button {
                objectName: "pinAddedButton"
                text: qsTr("Pin to Toolbar")
                icon.name: "window-pin"
                onClicked: {
                    ExtensionManager.setPinned(root.extensionId, true)
                    root.close()
                }
            }

            Button {
                visible: root.optionsUrl !== ""
                text: qsTr("Options")
                icon.name: "configure"
                onClicked: {
                    root.close()
                    root.optionsRequested(root.optionsUrl)
                }
            }
        }
    }

    RestartGuard {
        id: restartGuard
    }
}
