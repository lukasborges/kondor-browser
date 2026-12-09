import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import org.kde.kirigami as Kirigami

RowLayout {
    id: root

    required property var modelData

    spacing: Kirigami.Units.smallSpacing
    Layout.fillWidth: true

    Kirigami.Icon {
        source: root.modelData.icon
        Layout.preferredWidth: Kirigami.Units.iconSizes.small
        Layout.preferredHeight: Kirigami.Units.iconSizes.small
        Layout.alignment: Qt.AlignTop
    }

    ColumnLayout {
        spacing: 0
        Layout.fillWidth: true

        Label {
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
            text: root.modelData.text
        }

        Label {
            Layout.fillWidth: true
            visible: root.modelData.detail !== ""
            wrapMode: Text.WordWrap
            text: root.modelData.detail
            opacity: 0.7
            font: Kirigami.Theme.smallFont
        }
    }
}
