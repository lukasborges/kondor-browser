import QtQuick
import QtQuick.Controls
import QtWebEngine
import Kondor

Menu {
    id: menu

    MenuKeyNavigation { menu: menu }

    property var request: null
    property WebEngineView webView: null
    property Tab tab: null
    property TabModel tabModel: null
    property var browserActions: null
    property bool endsWithSeparator: true

    popupType: Popup.Item
    focus: true

    onOpened: forceActiveFocus()
    onClosed: webView.forceActiveFocus()

    function popupAt(point) {
        rebuild()
        popup(webView, point.x, point.y)
    }

    function rebuild() {
        clear()
        endsWithSeparator = true
        entries.blocksFor(request).forEach(addBlock)
    }

    function clear() {
        while (count > 0)
            removeFirst()
    }

    function removeFirst() {
        const first = itemAt(0)
        if (first.subMenu)
            removeMenu(first.subMenu)
        else
            removeItem(first)
    }

    function addBlock(block) {
        addSeparatorOnce()
        block.forEach(addBlockEntry)
    }

    function addBlockEntry(entry) {
        if (entry === null) {
            addSeparatorOnce()
            return
        }
        addEntry(entry)
        endsWithSeparator = false
    }

    function addSeparatorOnce() {
        if (endsWithSeparator)
            return
        addItem(separatorComponent.createObject(null))
        endsWithSeparator = true
    }

    function addEntry(entry) {
        if (entry.spellCheckLanguages === true)
            addMenu(spellCheckLanguagesComponent.createObject(null))
        else if (entry.submenu)
            addMenu(newSubmenu(entry))
        else
            addItem(newItem(entry))
    }

    function newItem(entry) {
        const item = itemComponent.createObject(null, itemProperties(entry))
        if (entry.bold === true)
            item.font.bold = true
        return item
    }

    function newSubmenu(entry) {
        const submenu = submenuComponent.createObject(null, { "title": entry.text, "enabled": entry.enabled !== false })
        entry.submenu.forEach(child => addSubmenuEntry(submenu, child))
        return submenu
    }

    function addSubmenuEntry(submenu, entry) {
        if (entry.separator === true)
            submenu.addItem(separatorComponent.createObject(null))
        else if (entry.submenu)
            submenu.addMenu(newSubmenu(entry))
        else
            submenu.addItem(newItem(entry))
    }

    function itemProperties(entry) {
        return {
            "text": entry.text,
            "iconName": entry.icon ?? "",
            "actionId": entry.action,
            "actionData": entry.data ?? "",
            "enabled": entry.enabled !== false,
            "checkable": entry.checkable === true,
            "checked": entry.checked === true
        }
    }

    PageMenuEntries {
        id: entries
        webView: menu.webView
        tab: menu.tab
        browserActions: menu.browserActions
    }

    PageMenuActions {
        id: actions
        request: menu.request
        webView: menu.webView
        tab: menu.tab
        tabModel: menu.tabModel
        browserActions: menu.browserActions
    }

    Component {
        id: itemComponent

        MenuItem {
            property string actionId
            property string actionData
            property string iconName

            icon.name: iconName
            onTriggered: actions.perform(actionId, actionData)
        }
    }

    Component {
        id: spellCheckLanguagesComponent

        SpellCheckLanguagesMenu {}
    }

    Component {
        id: submenuComponent

        Menu { popupType: Popup.Item }
    }

    Component {
        id: separatorComponent

        MenuSeparator {}
    }
}
