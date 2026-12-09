import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import Kondor

ItemDelegate {
    id: row

    required property var modelData
    property string filterText: ""

    readonly property var statusIcons: ({ error: "dialog-error", warning: "dialog-warning" })

    signal optionsRequested(string url)
    signal removeRequested(string id, string name)

    function matchesFilter() {
        const text = filterText.trim().toLowerCase()
        const words = (modelData.name + " " + modelData.description).toLowerCase()
        return text === "" || words.includes(text)
    }

    objectName: "chromeExtensionRow"
    visible: matchesFilter()
    height: visible ? implicitHeight : 0
    hoverEnabled: false
    down: false

    contentItem: RowLayout {
        spacing: Kirigami.Units.largeSpacing

        ExtensionIcon {
            source: row.modelData.iconSource || "plugins"
            size: Kirigami.Units.iconSizes.medium
        }

        ColumnLayout {
            Layout.fillWidth: true
            spacing: 0

            RowLayout {
                Label { text: row.modelData.name; font.bold: true }
                Label { text: row.modelData.version; opacity: 0.7; font: Kirigami.Theme.smallFont }
            }
            Label {
                Layout.fillWidth: true
                text: row.modelData.description
                elide: Text.ElideRight
            }
            Label {
                Layout.fillWidth: true
                visible: text !== ""
                text: row.modelData.access || ""
                opacity: 0.7
                font: Kirigami.Theme.smallFont
                elide: Text.ElideRight
            }
            ExtensionStatusLine {
                visible: row.modelData.status !== ""
                iconName: row.statusIcons[row.modelData.statusLevel] || "dialog-information"
                text: row.modelData.status
            }
        }

        Switch {
            checked: row.modelData.enabled
            onToggled: ChromeExtensions.setEnabled(row.modelData.id, checked)
            ToolTip.visible: hovered
            ToolTip.text: row.modelData.enabled ? qsTr("Turn off") : qsTr("Turn on")
            ToolTip.delay: 600
        }
        ToolButton {
            enabled: row.modelData.optionsUrl !== ""
            icon.name: "configure"
            text: qsTr("Options")
            display: AbstractButton.IconOnly
            ToolTip.visible: hovered
            Accessible.name: ToolTip.text
            ToolTip.text: text
            ToolTip.delay: 600
            onClicked: row.optionsRequested(row.modelData.optionsUrl)
        }
        ToolButton {
            enabled: row.modelData.removable
            icon.name: "edit-delete"
            text: qsTr("Remove")
            display: AbstractButton.IconOnly
            ToolTip.visible: hovered
            Accessible.name: ToolTip.text
            ToolTip.text: text
            ToolTip.delay: 600
            onClicked: row.removeRequested(row.modelData.id, row.modelData.name)
        }
    }
}
