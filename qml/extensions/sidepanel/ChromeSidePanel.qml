import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtWebEngine
import org.kde.kirigami as Kirigami
import Kondor

Pane {
    id: root

    required property Tab tab
    required property TabModel tabs

    readonly property int revision: ChromeSidePanels.revision
    readonly property var panel: revision >= 0 && tab !== null ? ChromeSidePanels.panelFor(tab) : ({})
    readonly property bool hasPanel: panel.url !== undefined

    objectName: "chromeSidePanel"
    visible: hasPanel
    padding: 0
    Layout.preferredWidth: Kirigami.Units.gridUnit * 20
    Layout.fillHeight: true

    contentItem: RowLayout {
        spacing: 0

        Kirigami.Separator { Layout.fillHeight: true }

        ColumnLayout {
            spacing: 0

            RowLayout {
                Layout.margins: Kirigami.Units.smallSpacing

                Label {
                    objectName: "chromeSidePanelTitle"
                    text: root.hasPanel ? root.panel.title : ""
                    elide: Text.ElideRight
                    font.bold: true
                    Layout.fillWidth: true
                }

                ToolButton {
                    objectName: "chromeSidePanelClose"
                    //: Button that closes the side panel of a Chrome extension
                    text: qsTr("Close Side Panel")
                    display: AbstractButton.IconOnly
                    icon.name: "window-close"
                    ToolTip.visible: hovered
                    ToolTip.text: text
                    ToolTip.delay: 600
                    onClicked: ChromeSidePanels.close(root.tab)
                }
            }

            Kirigami.Separator { Layout.fillWidth: true }

            Loader {
                active: root.hasPanel
                Layout.fillWidth: true
                Layout.fillHeight: true
                sourceComponent: WebEngineView {
                    profile: root.tab.profile
                    url: root.panel.url
                    onWindowCloseRequested: ChromeSidePanels.close(root.tab)
                    onNewWindowRequested: function(request) {
                        root.tabs.addTabForRequest(root.tab.profile, request, false)
                    }
                }
            }
        }
    }
}
