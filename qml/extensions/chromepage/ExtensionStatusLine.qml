import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import org.kde.kirigami as Kirigami

RowLayout {
    id: root

    property string iconName: ""
    property string text: ""

    spacing: Kirigami.Units.smallSpacing
    Layout.fillWidth: true

    Kirigami.Icon {
        source: root.iconName
        Layout.preferredWidth: Kirigami.Units.iconSizes.small
        Layout.preferredHeight: Kirigami.Units.iconSizes.small
    }

    Label {
        Layout.fillWidth: true
        text: root.text
        font: Kirigami.Theme.smallFont
        elide: Text.ElideRight
    }
}
