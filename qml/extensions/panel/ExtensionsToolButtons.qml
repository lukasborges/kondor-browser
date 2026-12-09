import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import Kondor

RowLayout {
    id: root

    required property TabModel tabs
    required property var browserWindow
    property bool showsPinned: true

    readonly property bool isPrivate: tabs.currentTab ? tabs.currentTab.isPrivate : false

    spacing: 0
    readonly property var chromeActions: chromeActionsFor(tabs.currentTab, ChromeActions.revision)

    readonly property bool hasAnyAction: hasActionExtensions(ExtensionManager.revision)
                                         || chromeActions.length > 0
    readonly property int toolbarIconSize: extensionsButton.icon.width > 0
                                           ? extensionsButton.icon.width
                                           : Kirigami.Units.iconSizes.smallMedium
    readonly property int extensionIconSize: Math.floor(toolbarIconSize * 3 / 4)

    visible: tabs.currentTab !== null && hasAnyAction

    property var chromeActionIds: []
    property Tab shownTab: null

    function chromeActionsFor(tab, revision) {
        return tab ? ChromeActions.actionsFor(tab) : []
    }

    function actionOf(extensionId, actions) {
        return actions.find(action => action.id === extensionId) || ({})
    }

    function isChromePinned(extensionId, pins) {
        return ExtensionManager.isPinned(extensionId)
    }

    function activateChrome(extensionId) {
        const tab = tabs.currentTab
        if (ChromeSidePanels.toggleFromAction(tab, extensionId))
            return
        const action = actionOf(extensionId, chromeActions)
        if (action.popupUrl)
            unpinnedPopup.openWith(action.popupUrl)
        else
            ChromeActions.click(tab, extensionId)
    }

    function keepButtonsUnlessTheyChange() {
        const ids = chromeActions.filter(action => isChromePinned(action.id, Settings.pinnedExtensions))
                                 .map(action => action.id)
        if (shownTab !== tabs.currentTab || ids.join("\n") !== chromeActionIds.join("\n"))
            chromeActionIds = ids
        shownTab = tabs.currentTab
    }

    onChromeActionsChanged: keepButtonsUnlessTheyChange()

    Connections {
        target: Settings
        function onPinnedExtensionsChanged() { root.keepButtonsUnlessTheyChange() }
    }

    Connections {
        target: StoreInstall

        function onAdded(extensionId, name, needsRestart) {
            if (root.Window.window && root.Window.window.active)
                Qt.callLater(addedPopup.showFor, extensionId, name, needsRestart)
        }
    }

    Connections {
        target: ChromeCommands

        function onActionAsked(tab, extensionId) {
            if (tab === root.tabs.currentTab && !root.isChromePinned(extensionId, Settings.pinnedExtensions))
                root.activateChrome(extensionId)
        }
    }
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
            iconSize: root.extensionIconSize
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
        visible: root.hasAnyAction
        display: AbstractButton.IconOnly
        icon.name: "kondor-extensions-symbolic"
        checked: panel.opened
        focusPolicy: Qt.TabFocus
        ToolTip.visible: hovered
        Accessible.name: ToolTip.text
        ToolTip.text: qsTr("Extensions")
        ToolTip.delay: 600
        onClicked: panel.opened ? panel.close() : panel.open()

        ChromeAddedPopup {
            id: addedPopup
            onOptionsRequested: function(url) { root.browserWindow.openUrlInNewTab(url) }
        }

        ChromeActionPopup {
            id: unpinnedPopup
            y: extensionsButton.height
            tab: root.tabs.currentTab
            tabs: root.tabs
        }

        ExtensionsPanel {
            id: panel
            objectName: "extensionsPanel"
            tab: root.tabs.currentTab
            chromeActions: root.chromeActions
            onChromeActionRequested: function(extensionId) { root.activateChrome(extensionId) }
            onManageRequested: root.browserWindow.openSettingsPage("extensions")
            onSettingsRequested: function(extensionId) { settingsDialog.openFor(extensionId) }
        }
    }

    ExtensionSettingsDialog {
        id: settingsDialog
        parent: Overlay.overlay
    }
}
