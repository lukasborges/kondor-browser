import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import Kondor

Dialog {
    id: root

    property bool refused: false

    objectName: "addFromLinkDialog"
    anchors.centerIn: parent
    width: Kirigami.Units.gridUnit * 26
    modal: true
    title: qsTr("Add Extension from Link")
    onAboutToShow: {
        linkField.text = ""
        refused = false
        linkField.forceActiveFocus()
    }

    function submit() {
        if (StoreInstall.startFromLink(linkField.text))
            return close()
        refused = true
    }

    footer: DialogButtonBox {
        Button {
            text: qsTr("Continue")
            icon.name: "go-next"
            highlighted: true
            enabled: linkField.text.trim() !== ""
            onClicked: root.submit()
        }
        Button {
            text: qsTr("Cancel")
            icon.name: "dialog-cancel"
            DialogButtonBox.buttonRole: DialogButtonBox.RejectRole
        }
    }

    contentItem: ColumnLayout {
        spacing: Kirigami.Units.smallSpacing

        Label { text: qsTr("Chrome Web Store link or extension ID:") }

        TextField {
            id: linkField
            objectName: "linkField"
            Layout.fillWidth: true
            placeholderText: "https://chromewebstore.google.com/detail/…"
            onAccepted: root.submit()
            onTextEdited: root.refused = false
        }

        Kirigami.InlineMessage {
            Layout.fillWidth: true
            visible: root.refused
            type: Kirigami.MessageType.Error
            text: qsTr("This is not a Chrome Web Store link or extension ID.")
        }
    }
}
