import QtQuick
import org.kde.kirigami as Kirigami

Rectangle {
    property bool isCurrent: false
    property bool isHovered: false

    radius: Kirigami.Units.cornerRadius
    color: isCurrent ? Qt.alpha(Kirigami.Theme.highlightColor, 0.22)
         : isHovered ? Qt.alpha(Kirigami.Theme.highlightColor, 0.1)
         : "transparent"
    border.width: isHovered && !isCurrent ? 1 : 0
    border.color: Kirigami.Theme.highlightColor
}
