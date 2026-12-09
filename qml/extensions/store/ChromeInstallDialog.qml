import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import Kondor

Dialog {
    id: root

    readonly property string flow: StoreInstall.state
    readonly property var check: StoreInstall.check
    readonly property bool downloading: flow === "downloading"
    readonly property bool confirming: flow === "confirming"
    readonly property bool unsupported: check.verdict === "unsupported"

    function follow() {
        if (flow === "idle")
            return close()
        const host = parent ? parent.Window.window : null
        if (!opened && host && host.active)
            open()
    }

    function progressText() {
        if (StoreInstall.total <= 0)
            return qsTr("Downloading to check what it needs…")
        //: %1 and %2 are data sizes, such as "41 KB"
        return qsTr("Downloading to check what it needs: %1 of %2")
            .arg(Qt.locale().formattedDataSize(StoreInstall.received))
            .arg(Qt.locale().formattedDataSize(StoreInstall.total))
    }

    function titleText() {
        if (downloading)
            return qsTr("Checking Chrome Extension")
        return flow === "failed" ? qsTr("Cannot Add Chrome Extension") : qsTr("Add Chrome Extension")
    }

    function headingText() {
        if (!confirming)
            return StoreInstall.name || qsTr("Chrome extension")
        //: %1 is the extension name, %2 its version
        return qsTr("Add “%1” %2?").arg(StoreInstall.name).arg(check.version || "")
    }

    objectName: "chromeInstallDialog"
    parent: Overlay.overlay
    anchors.centerIn: parent
    width: Kirigami.Units.gridUnit * 30
    modal: true
    closePolicy: Popup.NoAutoClose
    title: titleText()
    onRejected: StoreInstall.cancel()
    onAccepted: StoreInstall.confirm(details.asksForRemoteControl && details.remoteControlChosen)

    Connections {
        target: StoreInstall
        function onChanged() { root.follow() }
    }

    footer: DialogButtonBox {
        Button {
            objectName: "addExtensionButton"
            visible: root.confirming
            text: root.unsupported ? qsTr("Add Anyway") : qsTr("Add Extension")
            icon.name: "list-add"
            highlighted: !root.unsupported
            DialogButtonBox.buttonRole: DialogButtonBox.AcceptRole
        }
        Button {
            text: root.unsupported || root.flow === "failed" ? qsTr("Close") : qsTr("Cancel")
            icon.name: root.unsupported || root.flow === "failed" ? "dialog-close" : "dialog-cancel"
            highlighted: root.unsupported
            DialogButtonBox.buttonRole: DialogButtonBox.RejectRole
        }
    }

    contentItem: ColumnLayout {
        spacing: Kirigami.Units.largeSpacing

        RowLayout {
            spacing: Kirigami.Units.largeSpacing
            Layout.fillWidth: true

            Kirigami.Icon {
                source: root.check.icon || "plugins"
                Layout.preferredWidth: Kirigami.Units.iconSizes.large
                Layout.preferredHeight: Kirigami.Units.iconSizes.large
            }

            ColumnLayout {
                spacing: 0
                Layout.fillWidth: true

                Label {
                    Layout.fillWidth: true
                    wrapMode: Text.WordWrap
                    text: root.headingText()
                    font.bold: true
                }

                Label {
                    Layout.fillWidth: true
                    text: qsTr("From the Chrome Web Store")
                    opacity: 0.7
                    font: Kirigami.Theme.smallFont
                }
            }
        }

        ColumnLayout {
            visible: root.downloading
            spacing: Kirigami.Units.smallSpacing
            Layout.fillWidth: true

            Label { text: root.progressText() }

            ProgressBar {
                Layout.fillWidth: true
                indeterminate: StoreInstall.total <= 0
                value: StoreInstall.total > 0 ? StoreInstall.received / StoreInstall.total : 0
            }
        }

        Kirigami.InlineMessage {
            Layout.fillWidth: true
            visible: root.flow === "failed"
            type: Kirigami.MessageType.Error
            text: StoreInstall.error
        }

        ChromeInstallDetails {
            id: details
            visible: root.confirming
            check: root.check
            Layout.fillWidth: true
        }
    }
}
