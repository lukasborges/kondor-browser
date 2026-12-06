import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import Kondor

ListView {
    id: list

    required property TabModel tabModel
    required property var targetWindow
    property bool collapsed: false

    property bool isFocusedByPointer: false
    readonly property bool isFocusRingVisible: activeFocus && !isFocusedByPointer

    readonly property alias stripModel: stripModel
    readonly property alias groupDrag: groupDrag

    signal newTabRequested()
    signal tabChosen()

    model: stripModel
    cacheBuffer: 100000
    clip: true
    spacing: 2
    interactive: false
    activeFocusOnTab: true
    highlight: null

    function focusWithPointer() {
        forceActiveFocus()
        isFocusedByPointer = true
    }

    function scrollBy(delta) {
        const lowest = originY
        const highest = Math.max(lowest, originY + contentHeight - height)
        contentY = Math.max(lowest, Math.min(highest, contentY + delta))
    }

    function useKeyboard() {
        isFocusedByPointer = false
    }

    function moveFocus(delta) {
        useKeyboard()
        currentIndex = nextNavigableRow(currentIndex, delta)
    }

    function isNavigableRow(row) {
        if (row < tabModel.pinnedCount || row >= stripModel.count)
            return false
        return !stripModel.isLabel(row) && !stripModel.isHidden(row)
    }

    function nextNavigableRow(from, delta) {
        let target = from + delta
        while (target >= 0 && target < stripModel.count && !isNavigableRow(target))
            target += delta
        return isNavigableRow(target) ? target : from
    }

    function currentRow() {
        return stripModel.rowOfTabIndex(tabModel.currentIndex)
    }

    function showCurrentTab() {
        currentIndex = currentRow()
        positionViewAtIndex(currentIndex, ListView.Contain)
    }

    function activateKeyboardRow() {
        useKeyboard()
        tabModel.setCurrentIndex(stripModel.tabIndexAt(currentIndex))
        tabChosen()
    }

    function isOtherTabAbove(row, group, top) {
        const item = itemAtIndex(row)
        if (!item || stripModel.isLabel(row) || stripModel.groupAt(row) === group)
            return false
        return item.y + item.height / 2 < top
    }

    function otherTabsAbove(group, top) {
        let count = 0
        for (let row = 0; row < stripModel.count; ++row)
            count += isOtherTabAbove(row, group, top) ? 1 : 0
        return count
    }

    function moveGroupBy(group, shift) {
        const header = itemAtIndex(stripModel.rowOfLabel(group))
        tabModel.moveGroup(group, otherTabsAbove(group, header.y + shift))
    }

    function isBelowRows(y) {
        return y > contentHeight - contentY
    }

    onActiveFocusChanged: isFocusedByPointer = false
    Keys.onUpPressed: moveFocus(-1)
    Keys.onDownPressed: moveFocus(1)
    Keys.onReturnPressed: activateKeyboardRow()
    Keys.onEnterPressed: activateKeyboardRow()
    Keys.onDeletePressed: { useKeyboard(); targetWindow.closeTabAt(stripModel.tabIndexAt(currentIndex)) }
    Component.onCompleted: Qt.callLater(showCurrentTab)
    onHeightChanged: Qt.callLater(showCurrentTab)
    onCountChanged: Qt.callLater(showCurrentTab)

    Connections {
        target: list.tabModel
        function onCurrentIndexChanged() { Qt.callLater(list.showCurrentTab) }
    }

    TabStripModel { id: stripModel; source: list.tabModel }
    TabGroupDragState { id: groupDrag }

    delegate: collapsed ? collapsedRows : expandedRows

    SideBarDelegateChooser { id: expandedRows; list: list }
    SideBarDelegateChooser { id: collapsedRows; list: list; isIconOnly: true }

    footer: ItemDelegate {
        id: newTabButton
        width: ListView.view.width
        implicitHeight: Kirigami.Units.gridUnit * 2 + list.spacing
        leftPadding: list.collapsed ? 0 : Kirigami.Units.smallSpacing * 2 + Kirigami.Units.largeSpacing
        rightPadding: 0
        topPadding: list.spacing
        bottomPadding: 0
        leftInset: 0
        rightInset: 0
        topInset: list.spacing
        bottomInset: 0
        text: qsTr("New Tab")
        focusPolicy: Qt.NoFocus
        ToolTip.visible: list.collapsed && hovered
        ToolTip.text: text
        ToolTip.delay: Kirigami.Units.toolTipDelay
        Accessible.name: text
        onClicked: list.newTabRequested()

        background: Item {
            SideBarRowBackground {
                anchors.fill: parent
                anchors.leftMargin: Kirigami.Units.smallSpacing
                anchors.rightMargin: Kirigami.Units.smallSpacing
                isHovered: newTabButton.hovered
            }
        }

        contentItem: RowLayout {
            spacing: Kirigami.Units.largeSpacing

            Item { visible: list.collapsed; Layout.fillWidth: true }

            Kirigami.Icon {
                source: "list-add"
                color: Kirigami.Theme.disabledTextColor
                isMask: true
                Layout.preferredWidth: 16
                Layout.preferredHeight: 16
            }

            Label {
                visible: !list.collapsed
                text: newTabButton.text
                color: Kirigami.Theme.disabledTextColor
                elide: Text.ElideRight
                Layout.fillWidth: true
            }

            Item { visible: list.collapsed; Layout.fillWidth: true }
        }
    }

    ScrollBar.vertical: ScrollBar { policy: list.collapsed ? ScrollBar.AlwaysOff : ScrollBar.AsNeeded }

    WheelHandler {
        onWheel: event => list.scrollBy(-event.angleDelta.y / 2)
    }

    TapHandler {
        acceptedButtons: Qt.LeftButton
        onDoubleTapped: eventPoint => {
            if (list.isBelowRows(eventPoint.position.y))
                list.newTabRequested()
        }
    }
}
