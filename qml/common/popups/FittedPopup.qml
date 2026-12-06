import QtQuick
import QtQuick.Controls
import org.kde.kirigami as Kirigami

Popup {
    id: root

    property real preferredWidth: implicitWidth

    readonly property real windowWidth: parent && parent.Window.width > 0 ? parent.Window.width : Infinity

    width: Math.min(preferredWidth, windowWidth - margins * 2)
    margins: Kirigami.Units.smallSpacing
}
