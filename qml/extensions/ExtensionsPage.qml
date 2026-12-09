pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Dialogs
import QtCore
import org.kde.kirigami as Kirigami
import Kondor

ColumnLayout {
    id: root

    property bool autoUpdate: true
    property TabModel tabModel: null
    readonly property var chromeExtensions: chromeListFor(ChromeExtensions.revision)
    readonly property var retired: retiredFor(ExtensionManager.revision, extensionList.count)
    signal autoUpdateToggled(bool checked)

    spacing: Kirigami.Units.largeSpacing

    function confirmRemoval(id, name) {
        removeDialog.extensionId = id
        removeDialog.extensionName = name
        removeDialog.open()
    }

    function chromeListFor(revision) {
        return ChromeExtensions.extensions()
    }

    function retiredFor(revision, count) {
        return ExtensionManager.retiredExtensions()
    }

    function openInTab(url) {
        if (tabModel)
            tabModel.addTab(false, url)
    }

    function confirmChromeRemoval(id, name) {
        removeChromeDialog.extensionId = id
        removeChromeDialog.extensionName = name
        removeChromeDialog.open()
    }

    function installFile(location) {
        if (location.toLowerCase().endsWith(".crx"))
            StoreInstall.startFromFile(location)
        else
            ExtensionManager.inspectFile(location)
    }

    RowLayout {
        Layout.fillWidth: true
        spacing: Kirigami.Units.smallSpacing

        TextField {
            id: filterField
            Layout.fillWidth: true
            placeholderText: qsTr("Filter extensions…")
        }
        Button {
            text: qsTr("Get New Extensions…")
            icon.name: "get-hot-new-stuff"
            onClicked: root.openInTab(StoreInstall.storeUrl)
        }
        Button {
            text: qsTr("Add from Link…")
            icon.name: "list-add"
            onClicked: addFromLinkDialog.open()
        }
        Button {
            text: qsTr("Install from File…")
            icon.name: "document-import"
            onClicked: installFileDialog.open()
        }
    }

    ExtensionsMigrationMessage {
        retiredCount: root.retired.length
        Layout.fillWidth: true
        onReplaceRequested: replaceDialog.open()
    }

    Frame {
        Layout.fillWidth: true
        Layout.fillHeight: true
        padding: 0
        Kirigami.Theme.colorSet: Kirigami.Theme.View
        Kirigami.Theme.inherit: false
        background: Rectangle {
            color: Kirigami.Theme.backgroundColor
            border.color: Kirigami.ColorUtils.linearInterpolation(
                              Kirigami.Theme.backgroundColor, Kirigami.Theme.textColor, 0.2)
        }

        ListView {
            id: extensionList
            objectName: "extensionList"
            anchors.fill: parent
            clip: true
            model: ExtensionManager

            header: ChromeExtensionList {
                width: extensionList.width
                extensions: root.chromeExtensions
                filterText: filterField.text
                onOptionsRequested: function(url) { root.openInTab(url) }
                onRemoveRequested: function(id, name) { root.confirmChromeRemoval(id, name) }
            }

            delegate: ExtensionDelegate {
                filterText: filterField.text
                onConfigureRequested: function(id) { configureDialog.openFor(id) }
                onRemoveRequested: function(id, name) { root.confirmRemoval(id, name) }
            }

            Kirigami.PlaceholderMessage {
                anchors.centerIn: parent
                width: parent.width - Kirigami.Units.gridUnit * 4
                visible: extensionList.count === 0 && root.chromeExtensions.length === 0
                icon.name: "preferences-plugin"
                text: qsTr("No extensions installed")
                explanation: qsTr("Extensions add features to Kondor. Get them from the Chrome Web Store.")
                helpfulAction: Kirigami.Action {
                    text: qsTr("Get New Extensions…")
                    icon.name: "get-hot-new-stuff"
                    onTriggered: root.openInTab(StoreInstall.storeUrl)
                }
            }
        }
    }

    CheckBox {
        text: qsTr("Update extensions automatically")
        checked: root.autoUpdate
        onToggled: root.autoUpdateToggled(checked)
    }

    FileDialog {
        id: installFileDialog
        title: qsTr("Install Extension")
        fileMode: FileDialog.OpenFile
        currentFolder: StandardPaths.writableLocation(StandardPaths.DownloadLocation)
        nameFilters: [qsTr("Extensions and user scripts (*.crx *.kondorext *.user.js)"),
                      qsTr("Chrome extensions (*.crx)"), qsTr("All files (*)")]
        onAccepted: root.installFile(selectedFile.toString())
    }

    ConfirmDialog {
        id: removeDialog
        property string extensionId: ""
        property string extensionName: ""
        title: qsTr("Remove Extension")
        message: qsTr("Remove the extension “%1” and its data?").arg(removeDialog.extensionName)
        acceptText: qsTr("Remove")
        acceptIcon: "edit-delete"
        onAccepted: ExtensionManager.remove(removeDialog.extensionId)
    }

    ConfirmDialog {
        id: removeChromeDialog
        property string extensionId: ""
        property string extensionName: ""
        title: qsTr("Remove Extension")
        message: qsTr("Remove the extension “%1” and its data?").arg(removeChromeDialog.extensionName)
        acceptText: qsTr("Remove")
        acceptIcon: "edit-delete"
        onAccepted: ChromeExtensions.remove(removeChromeDialog.extensionId)
    }

    AddFromLinkDialog {
        id: addFromLinkDialog
        parent: Overlay.overlay
    }

    ReplaceExtensionsDialog {
        id: replaceDialog
        parent: Overlay.overlay
        retired: root.retired
    }

    ChromeInstallDialog {}

    InstallExtensionDialog {
        id: installDialog
        parent: Overlay.overlay
    }

    ExtensionSettingsDialog {
        id: configureDialog
        parent: Overlay.overlay
    }
}
