import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import Kondor

Dialog {
    id: root

    property var retired: []

    objectName: "replaceExtensionsDialog"
    anchors.centerIn: parent
    width: Kirigami.Units.gridUnit * 34
    modal: true
    title: qsTr("Replace Kondor Extensions")

    footer: DialogButtonBox {
        Button {
            text: qsTr("Close")
            icon.name: "dialog-close"
            DialogButtonBox.buttonRole: DialogButtonBox.RejectRole
        }
    }

    contentItem: ColumnLayout {
        spacing: Kirigami.Units.largeSpacing

        Label {
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
            text: qsTr("Each Kondor extension is removed when you add its replacement.")
        }

        Repeater {
            model: root.retired

            delegate: RowLayout {
                id: replacementRow

                required property var modelData
                readonly property var replacement: StoreInstall.replacementFor(modelData.id,
                                                                               modelData.name)

                spacing: Kirigami.Units.largeSpacing
                Layout.fillWidth: true

                ExtensionIcon {
                    source: replacementRow.modelData.iconSource
                    size: Kirigami.Units.iconSizes.medium
                }

                ColumnLayout {
                    spacing: 0
                    Layout.fillWidth: true

                    Label {
                        Layout.fillWidth: true
                        elide: Text.ElideRight
                        font.bold: true
                        text: replacementRow.replacement.chromeId
                              ? replacementRow.modelData.name + "  →  " + replacementRow.replacement.name
                              : replacementRow.modelData.name
                    }
                    Label {
                        Layout.fillWidth: true
                        wrapMode: Text.WordWrap
                        opacity: 0.7
                        font: Kirigami.Theme.smallFont
                        text: replacementRow.replacement.note
                    }
                }

                Button {
                    visible: replacementRow.replacement.chromeId !== ""
                    enabled: StoreInstall.state === "idle"
                    text: qsTr("Add…")
                    icon.name: "list-add"
                    onClicked: {
                        root.close()
                        StoreInstall.startReplacement(replacementRow.modelData.id,
                                                      replacementRow.replacement.chromeId,
                                                      replacementRow.replacement.name)
                    }
                }
            }
        }
    }
}
