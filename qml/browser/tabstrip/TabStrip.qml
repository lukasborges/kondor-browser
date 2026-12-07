import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import Kondor

Rectangle {
    id: strip

    required property TabModel tabModel
    property var targetWindow: null
    property bool privateWindow: false
    property bool tabDragActive: false
    property string tabStyle: Settings.tabStyle

    readonly property bool isStyled: tabStyle !== "classic"
    readonly property bool isBelowAddressBar: tabStyle === "below"
    readonly property real contentMargin: isStyled ? Kirigami.Units.smallSpacing : 0

    signal newTabRequested()
    signal tabSearchRequested()

    readonly property int standardTabWidth: 240
    readonly property int minimumTabWidth: 120
    readonly property int pinnedTabWidth: 36

    readonly property alias tabBar: tabBar
    readonly property alias newTabButton: newTabButton
    readonly property alias searchButton: searchButton
    readonly property alias scrollLeftButton: scrollLeftButton
    readonly property alias scrollRightButton: scrollRightButton
    readonly property alias scroller: scroller
    readonly property alias maxScroll: scroller.maxScroll
    readonly property alias scrolled: scroller.scrolled

    readonly property int pinnedCount: tabModel.pinnedCount
    readonly property int unpinnedCount: Math.max(0, tabModel.count - pinnedCount)
    readonly property int shownUnpinnedCount: Math.max(0, unpinnedCount - tabModel.collapsedTabCount)
    readonly property alias layout: stripLayout
    readonly property alias stripModel: stripModel
    readonly property alias groupDrag: groupDrag

    readonly property real baseAreaWidth: Math.max(0, strip.width - 2 * contentMargin
        - (privateIcon.visible ? privateIcon.Layout.leftMargin + privateIcon.Layout.preferredWidth
                                 + privateIcon.Layout.rightMargin : 0)
        - newTabButton.implicitWidth - newTabButton.Layout.leftMargin - searchButton.implicitWidth)
    readonly property bool overflowing:
        pinnedCount * pinnedTabWidth + shownUnpinnedCount * minimumTabWidth + layout.labelsWidth
        > baseAreaWidth
    readonly property real tabsAreaWidth: Math.max(0, overflowing
        ? baseAreaWidth - scrollLeftButton.implicitWidth - scrollRightButton.implicitWidth
        : baseAreaWidth)
    readonly property real tabWidth: freeze.frozenWidth > 0 ? freeze.frozenWidth
        : computeTabWidth(tabsAreaWidth - layout.labelsWidth, shownUnpinnedCount, pinnedCount)

    implicitHeight: tabBar.implicitHeight + 2 * contentMargin
    Kirigami.Theme.colorSet: isBelowAddressBar ? Kirigami.Theme.Window : Kirigami.Theme.Header
    Kirigami.Theme.colorGroup: Window.active ? Kirigami.Theme.Active : Kirigami.Theme.Inactive
    Kirigami.Theme.inherit: false
    color: Kirigami.Theme.backgroundColor

    function computeTabWidth(available, unpinned, pinned) {
        const share = (available - pinned * pinnedTabWidth) / Math.max(1, unpinned)
        return Math.min(standardTabWidth, Math.max(minimumTabWidth, Math.floor(share)))
    }

    function closeWithMouse(tab) { freeze.closeWithMouse(tab) }
    function scrollTo(x) { scroller.scrollTo(x) }
    function scrollBy(delta) { scroller.scrollBy(delta) }
    function shiftOfGroup(group) { return groupDrag.shiftOf(group) }
    function emptyAt(sceneX, sceneY) { return taps.emptyAt(sceneX, sceneY) }

    function showCurrentTabInBar() { selection.showCurrentTabInBar() }

    onTabsAreaWidthChanged: {
        freeze.unfreeze()
        scroller.scheduleEnsureVisible()
    }
    onTabWidthChanged: scroller.scheduleEnsureVisible()

    TabStripModel { id: stripModel; source: strip.tabModel }
    TabGroupDragState { id: groupDrag }
    TabStripSelection { id: selection; tabStrip: strip }
    TabStripLayout { id: stripLayout; tabStrip: strip }
    TabWidthFreeze { id: freeze; anchors.fill: parent; tabStrip: strip }
    TabStripScroller { id: scroller; tabStrip: strip }
    TabStripTaps { id: taps; anchors.fill: parent; tabStrip: strip }

    Connections {
        target: strip.tabModel
        function onCountChanged() {
            freeze.unfreezeUnlessClosingWithMouse()
            scroller.scheduleEnsureVisible()
        }
        function onCurrentIndexChanged() {
            strip.showCurrentTabInBar()
            scroller.scheduleEnsureVisible()
        }
    }

    RowLayout {
        anchors.fill: parent
        anchors.margins: strip.contentMargin
        spacing: 0

        Kirigami.Icon {
            id: privateIcon
            visible: strip.privateWindow
            source: "view-private"
            Layout.preferredWidth: 22
            Layout.preferredHeight: 22
            Layout.leftMargin: 8
            Layout.rightMargin: 4
        }

        TabBar {
            id: tabBar
            Layout.minimumWidth: 0
            Layout.maximumWidth: strip.tabsAreaWidth
            currentIndex: selection.currentRow()
            background: null

            function configureView() {
                contentItem.interactive = true
                contentItem.highlightRangeMode = ListView.NoHighlightRange
                contentItem.clip = true
                contentItem.spacing = 0
            }

            onCurrentIndexChanged: selection.selectRow(currentIndex)

            Component.onCompleted: if (contentItem) configureView()

            Repeater {
                model: strip.stripModel
                delegate: TabStripDelegateChooser { tabStrip: strip }
            }

            TabStripWheel { tabStrip: strip }
        }

        TabStripScrollButton {
            id: scrollLeftButton
            tabStrip: strip
            enabled: strip.scroller.view ? strip.scrolled > 0.5 : false
            icon.name: "go-previous-symbolic"
            ToolTip.text: qsTr("Scroll Tabs Left")
            onClicked: strip.scrollBy(-strip.minimumTabWidth)
        }

        TabStripScrollButton {
            id: scrollRightButton
            tabStrip: strip
            enabled: strip.scroller.view ? strip.scrolled < strip.maxScroll - 0.5 : false
            icon.name: "go-next-symbolic"
            ToolTip.text: qsTr("Scroll Tabs Right")
            onClicked: strip.scrollBy(strip.minimumTabWidth)
        }

        ToolButton {
            id: newTabButton
            Layout.alignment: Qt.AlignVCenter
            Layout.leftMargin: 2
            Layout.minimumWidth: implicitWidth
            display: AbstractButton.IconOnly
            icon.name: "list-add"
            icon.width: 16
            icon.height: 16
            ToolTip.visible: hovered
            Accessible.name: ToolTip.text
            ToolTip.text: qsTr("New Tab")
            ToolTip.delay: 600
            onClicked: strip.newTabRequested()
        }

        Item { Layout.fillWidth: true }

        TabSearchButton {
            id: searchButton
            Layout.alignment: Qt.AlignVCenter
            onClicked: strip.tabSearchRequested()
        }
    }
}
