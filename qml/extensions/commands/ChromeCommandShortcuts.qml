import QtQuick
import QtQml.Models
import Kondor

Instantiator {
    id: root

    required property Tab tab

    model: ChromeCommands.shortcuts

    delegate: Shortcut {
        required property var modelData

        sequence: modelData.sequence
        onActivated: ChromeCommands.run(root.tab, modelData.extensionId, modelData.name)
    }
}
