import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import Kondor

FittedPopup {
    id: root

    required property var tab

    property var extensions: []
    property var chromeActions: []
    property string currentId: ""
    property string requestedId: ""

    readonly property bool hasWebOrigin: tab && ExtensionManager.originOf(tab.url) !== ""
    readonly property string host: hasWebOrigin ? tab.url.toString().replace(/^https?:\/\/([^/:?#]+).*$/, "$1") : ""
    readonly property var currentExtension: extensions.find(function(extension) { return extension.id === currentId })
                                            ?? ({ id: "", name: "", iconSource: "", siteToggle: false, items: [] })

    signal manageRequested()
    signal settingsRequested(string extensionId)
    signal chromeActionRequested(string extensionId)

    function openAt(extensionId) {
        requestedId = extensionId
        open()
    }

    function hasExtension(extensionId) {
        return extensions.some(function(extension) { return extension.id === extensionId })
    }

    function chromeEntry(action) {
        return { id: action.id, name: action.name || action.title, iconSource: action.iconSource,
                 siteToggle: false, items: [], isChrome: true }
    }

    function choose(extensionId) {
        const chosen = extensions.find(extension => extension.id === extensionId)
        if (!chosen || !chosen.isChrome)
            return showActions(extensionId)
        close()
        chromeActionRequested(extensionId)
    }

    function rebuild() {
        const native = tab ? ExtensionManager.actionExtensions(tab.isPrivate) : []
        extensions = native.concat(chromeActions.map(chromeEntry))
        if (extensions.length === 0)
            close()
        else if (currentId !== "" && !hasExtension(currentId))
            showList("")
    }

    function showList(focusedId) {
        currentId = ""
        list.focusExtension(focusedId)
    }

    function showActions(extensionId) {
        currentId = extensionId
        actions.focusFirstAction()
    }

    function closeAndFocusPage() {
        close()
        if (tab)
            tab.focusPage()
    }

    function closeWhenFocusLeft() {
        if (opened && !activeFocus)
            close()
    }

    function closeAndRequest(requestSignal, extensionId) {
        close()
        requestSignal(extensionId)
    }

    x: parent ? parent.width - width : 0
    y: parent ? parent.height : 0
    preferredWidth: 380
    padding: Kirigami.Units.largeSpacing
    modal: false
    focus: true
    closePolicy: Popup.CloseOnEscape
    onActiveFocusChanged: Qt.callLater(closeWhenFocusLeft)
    onTabChanged: close()
    onAboutToShow: {
        rebuild()
        currentId = hasExtension(requestedId) ? requestedId : ""
        requestedId = ""
    }
    onOpened: currentId === "" ? list.focusList() : actions.focusContainer()

    Connections {
        target: ExtensionManager
        function onRevisionChanged() { if (root.opened) root.rebuild() }
    }

    onChromeActionsChanged: if (opened) rebuild()

    Connections {
        target: Settings
        function onPinnedExtensionsChanged() { if (root.opened) root.rebuild() }
    }

    contentItem: ColumnLayout {
        spacing: Kirigami.Units.smallSpacing
        Keys.onEscapePressed: root.closeAndFocusPage()

        ExtensionList {
            id: list
            visible: root.currentId === ""
            extensions: root.extensions
            tab: root.tab
            host: root.host
            onExtensionChosen: function(extensionId) { root.choose(extensionId) }
            onManageRequested: root.closeAndRequest(root.manageRequested)
        }

        ExtensionActions {
            id: actions
            visible: root.currentId !== ""
            extension: root.currentExtension
            tab: root.tab
            host: root.host
            onBackRequested: root.showList(root.currentId)
            onSettingsRequested: function(extensionId) { root.closeAndRequest(root.settingsRequested, extensionId) }
        }
    }
}
