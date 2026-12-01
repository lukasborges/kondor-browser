import QtQuick
import org.kde.kirigami as Kirigami
import Kondor

TabGroupBar {
    required property ListView list
    required property int index
    required property Tab tab

    readonly property bool isLastOfGroup: list.stripModel.revision >= 0 && tab.group !== null
        && list.stripModel.groupAt(index + 1) !== tab.group

    isVertical: true
    radius: 0
    group: tab.group
    anchors.leftMargin: 0
    anchors.topMargin: 0
    anchors.bottomMargin: isLastOfGroup ? Kirigami.Units.smallSpacing : -list.spacing
}
