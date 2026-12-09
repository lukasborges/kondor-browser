import QtQuick

Column {
    id: root

    property var extensions: []
    property string filterText: ""

    signal optionsRequested(string url)
    signal removeRequested(string id, string name)

    Repeater {
        model: root.extensions

        ChromeExtensionRow {
            width: root.width
            filterText: root.filterText
            onOptionsRequested: function(url) { root.optionsRequested(url) }
            onRemoveRequested: function(id, name) { root.removeRequested(id, name) }
        }
    }
}
