import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Kondor

RowLayout {
    id: root

    required property TabModel tabs
    required property var browserWindow
    property bool showsPinned: true

    readonly property bool isPrivate: tabs.currentTab ? tabs.currentTab.isPrivate : false

    spacing: 0
    readonly property var chromeActions: chromeActionsFor(tabs.currentTab, ChromeActions.revision)

    visible: tabs.currentTab !== null
             && (hasActionExtensions(ExtensionManager.revision) || chromeActions.length > 0)

    property var chromeActionIds: []
    property Tab shownTab: null

    function chromeActionsFor(tab, revision) {
        return tab ? ChromeActions.actionsFor(tab) : []
    }

    function actionOf(extensionId, actions) {
        return actions.find(action => action.id === extensionId) || ({})
    }

    function keepButtonsUnlessTheyChange() {
        const ids = chromeActions.map(action => action.id)
        if (shownTab !== tabs.currentTab || ids.join("\n") !== chromeActionIds.join("\n"))
            chromeActionIds = ids
        shownTab = tabs.currentTab
    }

    onChromeActionsChanged: keepButtonsUnlessTheyChange()
    Component.onCompleted: keepButtonsUnlessTheyChange()

    function hasActionExtensions(revision) {
        return ExtensionManager.hasActionExtensions(isPrivate)
    }

    function pinnedExtensions(revision, pins) {
        return showsPinned ? ExtensionManager.pinnedActionExtensions(isPrivate) : []
    }

    Repeater {
        model: root.chromeActionIds

        ChromeActionButton {
            actionState: root.actionOf(modelData, root.chromeActions)
            tab: root.tabs.currentTab
            tabs: root.tabs
        }
    }

    Repeater {
        model: root.pinnedExtensions(ExtensionManager.revision, Settings.pinnedExtensions)

        PinnedExtensionButton {
            isPrivate: root.isPrivate
            focusTarget: extensionsButton
            onClicked: panel.openAt(modelData.id)
        }
    }

    ToolButton {
        id: extensionsButton
        objectName: "extensionsButton"
        visible: root.hasActionExtensions(ExtensionManager.revision)
        display: AbstractButton.IconOnly
        icon.name: "kondor-extensions-symbolic"
        checked: panel.opened
        focusPolicy: Qt.TabFocus
        ToolTip.visible: hovered
        Accessible.name: ToolTip.text
        ToolTip.text: qsTr("Extensions")
        ToolTip.delay: 600
        onClicked: panel.opened ? panel.close() : panel.open()

        ExtensionsPanel {
            id: panel
            objectName: "extensionsPanel"
            tab: root.tabs.currentTab
            onManageRequested: root.browserWindow.openSettingsPage("extensions")
            onSettingsRequested: function(extensionId) { settingsDialog.openFor(extensionId) }
        }
    }

    ExtensionSettingsDialog {
        id: settingsDialog
        parent: Overlay.overlay
    }
}
