import QtQuick
import org.kde.kirigami as Kirigami

Kirigami.InlineMessage {
    id: root

    property int retiredCount: 0
    property bool dismissed: false

    signal replaceRequested()

    objectName: "migrationMessage"
    visible: retiredCount > 0 && !dismissed
    type: Kirigami.MessageType.Information
    showCloseButton: true
    text: qsTr("Kondor now uses Chrome extensions. Your %n Kondor extension(s) keep working for now, but get no more updates.", "", retiredCount)
    onVisibleChanged: if (!visible && retiredCount > 0) dismissed = true
    actions: Kirigami.Action {
        text: qsTr("Find Replacements…")
        icon.name: "get-hot-new-stuff"
        onTriggered: root.replaceRequested()
    }
}
