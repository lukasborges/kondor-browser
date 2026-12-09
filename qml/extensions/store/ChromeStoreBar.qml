import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import Kondor

InlineBar {
    id: root

    property Tab tab: null
    property var dismissedIds: []

    readonly property string pageUrl: tab ? tab.url.toString() : ""
    readonly property string extensionId: StoreInstall.storePageId(pageUrl)
    readonly property string extensionName: tab ? tab.title.replace(/\s+-\s+Chrome Web Store$/, "") : ""

    objectName: "chromeStoreBar"
    visible: tab !== null && !tab.isPrivate && extensionId !== ""
             && !isInstalled(ChromeExtensions.revision) && dismissedIds.indexOf(extensionId) < 0

    function isInstalled(revision) {
        return ChromeExtensions.isInstalled(extensionId)
    }

    color: Kirigami.ColorUtils.tintWithAlpha(Kirigami.Theme.backgroundColor,
                                             Kirigami.Theme.highlightColor, 0.25)
    implicitHeight: addButton.implicitHeight + 2 * Kirigami.Units.largeSpacing
    spacing: Kirigami.Units.largeSpacing

    Kirigami.Icon {
        source: "plugins"
        Layout.preferredWidth: Kirigami.Units.iconSizes.smallMedium
        Layout.preferredHeight: Kirigami.Units.iconSizes.smallMedium
    }

    Label {
        Layout.fillWidth: true
        elide: Text.ElideRight
        textFormat: Text.StyledText
        //: %1 is the extension name, already in bold
        text: qsTr("%1 is a Chrome extension. Kondor can add it.")
              .arg("<b>" + (root.extensionName || qsTr("This page")) + "</b>")
    }

    Button {
        id: addButton
        objectName: "addToKondorButton"
        highlighted: true
        text: qsTr("Add to Kondor…")
        icon.name: "list-add"
        enabled: StoreInstall.state === "idle"
        onClicked: StoreInstall.startFromStore(root.extensionId, root.extensionName)
    }

    ToolButton {
        display: AbstractButton.IconOnly
        icon.name: "window-close"
        text: qsTr("Close")
        Accessible.name: text
        ToolTip.visible: hovered
        ToolTip.text: text
        ToolTip.delay: 600
        onClicked: root.dismissedIds = root.dismissedIds.concat([root.extensionId])
    }
}
